#!/usr/bin/env bash
# Run Bolo Khata over https on this computer's Wi-Fi address, so a phone on the
# same network can use its microphone (browsers allow the mic only on https).
# Makes a self-signed certificate in runtime/certs (never committed) the first
# time, or when the address changes. The phone will warn once: Advanced -> Proceed.
set -euo pipefail
cd "$(dirname "$0")/.."
IP=$(hostname -I 2>/dev/null | awk '{print $1}')
IP=${IP:-$(ipconfig getifaddr en0 2>/dev/null || echo 127.0.0.1)}
CERTS=runtime/certs
mkdir -p "$CERTS"
if [ ! -f "$CERTS/cert.pem" ] || ! grep -q "$IP" "$CERTS/ip" 2>/dev/null; then
  openssl req -x509 -newkey rsa:2048 -nodes -days 30 -subj "/CN=Bolo Khata local" \
    -addext "subjectAltName=IP:$IP,IP:127.0.0.1,DNS:localhost" \
    -keyout "$CERTS/key.pem" -out "$CERTS/cert.pem" 2>/dev/null
  echo "$IP" > "$CERTS/ip"
fi
echo "Open on your phone:  https://$IP:8443"
exec python3 -m uvicorn khata.main:create_app --factory --host 0.0.0.0 --port 8443 \
  --ssl-keyfile "$CERTS/key.pem" --ssl-certfile "$CERTS/cert.pem"
