#!/bin/bash
set -e

VERIFY_TOKEN="${1:-change-this-long-random-token}"

curl -fsS http://127.0.0.1:8001/health
echo
curl -fsS "http://127.0.0.1:8001/webhooks/whatsapp?hub.mode=subscribe&hub.verify_token=${VERIFY_TOKEN}&hub.challenge=atlas-ok"
echo

