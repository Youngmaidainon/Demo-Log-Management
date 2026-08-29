#!/bin/bash
# Send a mock syslog message to the Vector ingestion port (514)

HOST=${1:-localhost}
PORT=${2:-514}

echo "Sending Syslog to $HOST:$PORT..."

# Facility 4 (security/authorization), Severity 3 (error) -> PRIVAL 35
# Format: <PRIVAL>VERSION TIMESTAMP HOSTNAME APP-NAME PROCID MSGID STRUCTURED-DATA MSG
MESSAGE="<35>1 $(date -u +%Y-%m-%dT%H:%M:%SZ) firewall01 network-router - - - traffic_denied src_ip=10.0.1.10 dst_ip=8.8.8.8 action=deny"

echo "$MESSAGE" | nc -w 1 -u $HOST $PORT
echo "✅ Sent Syslog Message"
