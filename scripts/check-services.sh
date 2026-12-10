#!/usr/bin/env bash
# Checks that every EDIK service answers through the gateway and that the worker
# consumes messages from RabbitMQ. Run after: docker compose up -d --build
set -u
cd "$(dirname "$0")/.."
[ -f .env ] && set -a && . ./.env && set +a

GATEWAY=${GATEWAY:-http://localhost:8080}
RABBIT_API=${RABBIT_API:-http://localhost:15672/api}
RABBIT_USER=${RABBITMQ_DEFAULT_USER:-edik}
RABBIT_PASS=${RABBITMQ_DEFAULT_PASS:-change_me}
failures=0

check() { # name url
  if body=$(curl -fsS --max-time 5 "$2" 2>/dev/null) && echo "$body" | grep -q '"status" *: *"UP"'; then
    printf '  %-18s UP\n' "$1"
  else
    printf '  %-18s DOWN  (%s)\n' "$1" "$2"; failures=$((failures + 1))
  fi
}

echo "Services (via the gateway):"
check gateway          "$GATEWAY/actuator/health"
check document-service "$GATEWAY/api/health/documents"
check search-service   "$GATEWAY/api/health/search"
check ai-service       "$GATEWAY/api/health/ai"

echo "Message broker -> worker:"
probe=$( (uuidgen 2>/dev/null || cat /proc/sys/kernel/random/uuid) | tr 'A-Z' 'a-z')
payload=$(printf '{"properties":{"delivery_mode":2},"routing_key":"document.uploaded","payload":"{\\"documentId\\":\\"%s\\"}","payload_encoding":"string"}' "$probe")
if curl -fsS --max-time 5 -u "$RABBIT_USER:$RABBIT_PASS" -H 'content-type: application/json' \
     -d "$payload" "$RABBIT_API/exchanges/%2F/amq.default/publish" | grep -q '"routed":true'; then
  seen=0
  for _ in $(seq 1 10); do
    if docker compose logs --since 1m worker 2>/dev/null | grep -q "$probe"; then seen=1; break; fi
    sleep 1
  done
  if [ $seen = 1 ]; then echo "  worker             consumed test message $probe"
  else echo "  worker             DID NOT log test message $probe"; failures=$((failures + 1)); fi
else
  echo "  rabbitmq           could not publish to queue document.uploaded (is the worker running?)"; failures=$((failures + 1))
fi

[ $failures = 0 ] && echo "All checks passed." || echo "$failures check(s) failed."
exit $failures
