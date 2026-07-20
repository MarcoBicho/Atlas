import hashlib
import hmac
import logging
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException, Query, Request, Response, status

from app.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("atlas-whatsapp")

app = FastAPI(title=settings.app_name)


@app.get("/")
def root() -> dict[str, str]:
    return {
        "status": "ok",
        "service": settings.app_name,
        "webhook": "/webhooks/whatsapp",
    }


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy", "service": settings.app_name}


@app.get("/webhooks/whatsapp")
def verify_whatsapp_webhook(
    hub_mode: str = Query(alias="hub.mode"),
    hub_verify_token: str = Query(alias="hub.verify_token"),
    hub_challenge: str = Query(alias="hub.challenge"),
) -> Response:
    if hub_mode == "subscribe" and hub_verify_token == settings.meta_verify_token:
        return Response(content=hub_challenge, media_type="text/plain")

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Invalid webhook verification token",
    )


@app.post("/webhooks/whatsapp")
async def receive_whatsapp_webhook(request: Request) -> dict[str, str]:
    raw_body = await request.body()

    if settings.meta_app_secret:
        signature = request.headers.get("x-hub-signature-256", "")
        if not _is_valid_meta_signature(raw_body, signature):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid Meta signature",
            )

    payload = await request.json()
    messages = _extract_messages(payload)
    statuses = _extract_statuses(payload)

    logger.info(
        "whatsapp webhook received messages=%s statuses=%s",
        len(messages),
        len(statuses),
    )

    if settings.n8n_webhook_url:
        await _forward_to_n8n(payload, messages, statuses)

    return {"status": "received"}


def _is_valid_meta_signature(raw_body: bytes, signature_header: str) -> bool:
    if not signature_header.startswith("sha256="):
        return False

    expected = hmac.new(
        settings.meta_app_secret.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    received = signature_header.removeprefix("sha256=")
    return hmac.compare_digest(expected, received)


def _extract_messages(payload: dict[str, Any]) -> list[dict[str, Any]]:
    messages: list[dict[str, Any]] = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            messages.extend(value.get("messages", []))
    return messages


def _extract_statuses(payload: dict[str, Any]) -> list[dict[str, Any]]:
    statuses: list[dict[str, Any]] = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            statuses.extend(value.get("statuses", []))
    return statuses


async def _forward_to_n8n(
    payload: dict[str, Any],
    messages: list[dict[str, Any]],
    statuses: list[dict[str, Any]],
) -> None:
    headers = {"X-Atlas-Source": "whatsapp"}
    if settings.n8n_webhook_secret:
        headers["X-Atlas-Secret"] = settings.n8n_webhook_secret

    body = {
        "source": "whatsapp",
        "messages": messages,
        "statuses": statuses,
        "raw": payload,
    }

    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(settings.n8n_webhook_url, json=body, headers=headers)
        response.raise_for_status()
