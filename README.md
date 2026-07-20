# Atlas API - WhatsApp Assistant

API minima para conectar WhatsApp Cloud API de Meta con Atlas, usando el VPS que ya configuramos.

La API hace tres cosas:

1. Responde la verificacion inicial del webhook de Meta.
2. Recibe eventos entrantes de WhatsApp.
3. Reenvia eventos validos a n8n para que el flujo decida como responder y agendar.

## URL para Meta

En el panel de Meta/Facebook usa:

```text
URL de devolucion de llamada:
https://api.marcordgzdev.net/webhooks/whatsapp
```

```text
Token de verificacion:
el mismo valor de META_VERIFY_TOKEN en .env
```

## Desarrollo local

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

## Produccion con Docker

```bash
cp .env.example .env
nano .env
docker compose up -d --build
```

La API queda escuchando solo localmente en el VPS:

```text
127.0.0.1:8001
```

Nginx debe publicar `https://api.marcordgzdev.net` hacia ese puerto.

## Endpoints

```text
GET  /health
GET  /webhooks/whatsapp
POST /webhooks/whatsapp
```

## Flujo recomendado

Meta llama esta API. Esta API valida y reenvia a n8n. n8n contiene el flujo de agenda, decision y respuesta. Para enviar mensajes de vuelta, n8n puede llamar directamente a WhatsApp Cloud API usando el token permanente de Meta.

## Despliegue en el VPS Atlas

En el servidor:

```bash
sudo mkdir -p /opt/apps/api
sudo chown -R Marco:Marco /opt/apps/api
cd /opt/apps/api
```

Sube o clona este proyecto en esa carpeta, crea `.env` y levanta:

```bash
cp .env.example .env
nano .env
docker stop atlas-api || true
docker rm atlas-api || true
docker compose up -d --build
```

Verifica:

```bash
curl http://127.0.0.1:8001/health
curl "http://127.0.0.1:8001/webhooks/whatsapp?hub.mode=subscribe&hub.verify_token=TU_TOKEN&hub.challenge=12345"
```

Nginx ya debe apuntar `api.marcordgzdev.net` a `127.0.0.1:8001`.
