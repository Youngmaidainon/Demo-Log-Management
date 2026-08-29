#!/bin/sh
# Generate self-signed TLS certificates if not already present
# (allows users to mount real certs, falls back to self-signed)
if [ ! -f /etc/nginx/certs/server.crt ] || [ ! -f /etc/nginx/certs/server.key ]; then
    echo "⚙️  No TLS certificates found — generating self-signed pair..."
    mkdir -p /etc/nginx/certs
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
        -keyout /etc/nginx/certs/server.key \
        -out /etc/nginx/certs/server.crt \
        -subj "/C=US/ST=Demo/L=Demo/O=LogManagement/CN=localhost" \
        2>/dev/null
    echo "✅ Self-signed certificates generated"
fi

exec nginx -g "daemon off;"
