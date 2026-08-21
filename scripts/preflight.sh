#!/usr/bin/env bash
# =============================================================================
# DPDP Privacy Sentinel — Preflight Check
# Run this before any demo to validate system readiness.
# Usage: ./scripts/preflight.sh
# =============================================================================

set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'
BOLD='\033[1m'

PASS_COUNT=0
FAIL_COUNT=0
WARN_COUNT=0

pass() { echo -e "${GREEN}  ✓ PASS${NC} $1"; ((PASS_COUNT++)); }
fail() { echo -e "${RED}  ✗ FAIL${NC} $1"; ((FAIL_COUNT++)); }
warn() { echo -e "${YELLOW}  ⚠ WARN${NC} $1"; ((WARN_COUNT++)); }

BACKEND_URL="${BACKEND_URL:-http://localhost:8000}"
PI_URL="${PI_URL:-}"

echo -e "${BOLD}══════════════════════════════════════════════${NC}"
echo -e "${BOLD}  DPDP Privacy Sentinel — Preflight Check${NC}"
echo -e "${BOLD}══════════════════════════════════════════════${NC}"
echo ""
echo "Timestamp: $(date -Iseconds)"
echo "Backend:   ${BACKEND_URL}"
if [ -n "$PI_URL" ]; then
    echo "Pi:        ${PI_URL}"
fi
echo ""

# ─── 1. Docker ───────────────────────────────────────────────────────────────
echo -e "${BOLD}[1/9] Docker${NC}"
if command -v docker &>/dev/null; then
    if docker info &>/dev/null; then
        pass "Docker daemon running"
    else
        fail "Docker daemon not running"
    fi
else
    warn "Docker not installed (skip if running natively)"
fi

# ─── 2. PostgreSQL ───────────────────────────────────────────────────────────
echo -e "${BOLD}[2/9] PostgreSQL${NC}"
PG_HOST="${POSTGRES_HOST:-localhost}"
PG_PORT="${POSTGRES_PORT:-5432}"
if command -v pg_isready &>/dev/null; then
    if pg_isready -h "$PG_HOST" -p "$PG_PORT" -q 2>/dev/null; then
        pass "PostgreSQL accepting connections on ${PG_HOST}:${PG_PORT}"
    else
        fail "PostgreSQL not accepting connections on ${PG_HOST}:${PG_PORT}"
    fi
elif nc -z "$PG_HOST" "$PG_PORT" 2>/dev/null; then
    pass "PostgreSQL port ${PG_PORT} open"
else
    fail "PostgreSQL not reachable on ${PG_HOST}:${PG_PORT}"
fi

# ─── 3. Redis ────────────────────────────────────────────────────────────────
echo -e "${BOLD}[3/9] Redis${NC}"
REDIS_HOST="${REDIS_HOST:-localhost}"
REDIS_PORT="${REDIS_PORT:-6379}"
if command -v redis-cli &>/dev/null; then
    if redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" ping 2>/dev/null | grep -q PONG; then
        pass "Redis responding on ${REDIS_HOST}:${REDIS_PORT}"
    else
        fail "Redis not responding on ${REDIS_HOST}:${REDIS_PORT}"
    fi
elif nc -z "$REDIS_HOST" "$REDIS_PORT" 2>/dev/null; then
    pass "Redis port ${REDIS_PORT} open"
else
    fail "Redis not reachable on ${REDIS_HOST}:${REDIS_PORT}"
fi

# ─── 4. Backend Health ───────────────────────────────────────────────────────
echo -e "${BOLD}[4/9] Backend API${NC}"
HEALTH=$(curl -sf "${BACKEND_URL}/health" 2>/dev/null || echo "FAIL")
if echo "$HEALTH" | grep -q "healthy"; then
    pass "Backend /health returns healthy"
else
    fail "Backend not responding at ${BACKEND_URL}/health"
fi

# ─── 5. Redis Streams ────────────────────────────────────────────────────────
echo -e "${BOLD}[5/9] Redis Streams${NC}"
if command -v redis-cli &>/dev/null; then
    STREAM_LEN=$(redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" XLEN privacy_events_stream 2>/dev/null || echo "ERR")
    if [ "$STREAM_LEN" != "ERR" ]; then
        pass "Stream 'privacy_events_stream' exists (length: ${STREAM_LEN})"
    else
        warn "Stream 'privacy_events_stream' not found (will be created on first event)"
    fi
    
    GROUPS=$(redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" XINFO GROUPS privacy_events_stream 2>/dev/null || echo "")
    if echo "$GROUPS" | grep -q "compliance_workers"; then
        pass "Consumer group 'compliance_workers' exists"
    else
        warn "Consumer group 'compliance_workers' not found (created on worker start)"
    fi
else
    warn "redis-cli not available — skipping stream checks"
fi

# ─── 6. Database Tables ─────────────────────────────────────────────────────
echo -e "${BOLD}[6/9] Database Schema${NC}"
if command -v psql &>/dev/null; then
    DB_NAME="${POSTGRES_DB:-dpdp_sentinel}"
    DB_USER="${POSTGRES_USER:-sentinel_user}"
    TABLE_COUNT=$(psql -h "$PG_HOST" -p "$PG_PORT" -U "$DB_USER" -d "$DB_NAME" -tAc \
        "SELECT count(*) FROM information_schema.tables WHERE table_schema='public';" 2>/dev/null || echo "0")
    if [ "$TABLE_COUNT" -gt 5 ] 2>/dev/null; then
        pass "Database has ${TABLE_COUNT} tables"
    else
        fail "Database tables missing (found: ${TABLE_COUNT})"
    fi
else
    warn "psql not available — skipping schema check"
fi

# ─── 7. Frontend ─────────────────────────────────────────────────────────────
echo -e "${BOLD}[7/9] Frontend${NC}"
FRONTEND_URL="${FRONTEND_URL:-http://localhost:5173}"
FRONTEND_RESP=$(curl -sf -o /dev/null -w "%{http_code}" "${FRONTEND_URL}" 2>/dev/null || echo "000")
if [ "$FRONTEND_RESP" = "200" ]; then
    pass "Frontend responding at ${FRONTEND_URL}"
else
    warn "Frontend not responding at ${FRONTEND_URL} (HTTP ${FRONTEND_RESP})"
fi

# ─── 8. WebSocket ────────────────────────────────────────────────────────────
echo -e "${BOLD}[8/9] WebSocket${NC}"
if command -v websocat &>/dev/null; then
    WS_RESULT=$(echo "" | timeout 3 websocat -1 "ws://localhost:8000/ws/live" 2>/dev/null && echo "OK" || echo "FAIL")
    if [ "$WS_RESULT" = "OK" ]; then
        pass "WebSocket /ws/live accepting connections"
    else
        warn "WebSocket test inconclusive (websocat timeout)"
    fi
else
    # Try with curl websocket support
    WS_HTTP=$(curl -sf -o /dev/null -w "%{http_code}" \
        -H "Connection: Upgrade" -H "Upgrade: websocket" -H "Sec-WebSocket-Version: 13" \
        -H "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==" \
        "${BACKEND_URL}/ws/live" 2>/dev/null || echo "000")
    if [ "$WS_HTTP" = "101" ]; then
        pass "WebSocket /ws/live responds with 101 Upgrade"
    elif [ "$WS_HTTP" = "000" ]; then
        warn "WebSocket check skipped (install websocat for full test)"
    else
        warn "WebSocket returned HTTP ${WS_HTTP} (expected 101)"
    fi
fi

# ─── 9. Raspberry Pi (optional) ─────────────────────────────────────────────
echo -e "${BOLD}[9/9] Raspberry Pi Edge Gateway${NC}"
if [ -n "$PI_URL" ]; then
    PI_HEALTH=$(curl -sf "${PI_URL}/health" 2>/dev/null || echo "FAIL")
    if echo "$PI_HEALTH" | grep -q "healthy"; then
        pass "Pi edge gateway healthy at ${PI_URL}"
        
        # Check Pi queue depth
        QUEUE_DEPTH=$(echo "$PI_HEALTH" | python3 -c "import json,sys; print(json.load(sys.stdin).get('queue_depth', 'N/A'))" 2>/dev/null || echo "N/A")
        if [ "$QUEUE_DEPTH" != "N/A" ]; then
            pass "Pi queue depth: ${QUEUE_DEPTH}"
        fi
        
        # Check Pi backend connectivity
        BACKEND_CONN=$(echo "$PI_HEALTH" | python3 -c "import json,sys; print(json.load(sys.stdin).get('backend_connected', False))" 2>/dev/null || echo "False")
        if [ "$BACKEND_CONN" = "True" ]; then
            pass "Pi → Backend connection active"
        else
            warn "Pi reports backend disconnected"
        fi
    else
        fail "Pi edge gateway not responding at ${PI_URL}"
    fi
else
    warn "PI_URL not set — skipping Pi checks (set PI_URL=http://pi-ip:8080)"
fi

# ─── Summary ─────────────────────────────────────────────────────────────────
echo ""
echo -e "${BOLD}══════════════════════════════════════════════${NC}"
echo -e "  ${GREEN}PASS: ${PASS_COUNT}${NC}  ${RED}FAIL: ${FAIL_COUNT}${NC}  ${YELLOW}WARN: ${WARN_COUNT}${NC}"
echo -e "${BOLD}══════════════════════════════════════════════${NC}"

if [ $FAIL_COUNT -gt 0 ]; then
    echo -e "${RED}${BOLD}PREFLIGHT FAILED${NC} — fix the above failures before demo"
    exit 1
else
    echo -e "${GREEN}${BOLD}PREFLIGHT PASSED${NC} — system ready for demonstration"
    exit 0
fi
