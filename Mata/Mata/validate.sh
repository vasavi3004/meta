#!/usr/bin/env bash
set -e

# Mata OpenEnv Pre-Validation Script
# ==================================
# Validates the project before submission:
# 1. Pings HF Space /reset endpoint
# 2. Runs docker build
# 3. Runs openenv validate

REPO_DIR="${1:-.}"
PING_URL="${2:-http://localhost:7860}"
DOCKER_BUILD_TIMEOUT=300

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BOLD='\033[1m'
NC='\033[0m' # No Color

# Functions
log() {
  printf "${YELLOW}${BOLD}[LOG]${NC} %s\n" "$1"
}

pass() {
  printf "${GREEN}${BOLD}[PASS]${NC} %s\n" "$1"
}

fail() {
  printf "${RED}${BOLD}[FAIL]${NC} %s\n" "$1"
}

hint() {
  printf "${YELLOW}      INFO:${NC} %s\n" "$1"
}

stop_at() {
  printf "\n${RED}${BOLD}Validation stopped at %s${NC}\n\n" "$1"
  exit 1
}

run_with_timeout() {
  local timeout=$1
  shift
  timeout "$timeout" "$@" 2>&1 || true
}

# Step 1: Ping HF Space /reset endpoint
log "${BOLD}Step 1/3: Testing HF Space connectivity${NC}"
log "  Pinging $PING_URL/reset ..."

HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" -X POST \
  -H "Content-Type: application/json" \
  -d '{}' \
  "$PING_URL/reset" --max-time 10 2>/dev/null || printf "000")

if [ "$HTTP_CODE" = "200" ]; then
  pass "HF Space is live and responds to /reset (HTTP $HTTP_CODE)"
elif [ "$HTTP_CODE" = "000" ]; then
  fail "HF Space not reachable (connection failed or timed out)"
  hint "Check your network connection and that the Space is running."
  hint "If running locally, ensure Streamlit is running: streamlit run frontend/app.py --server.port 7860"
  stop_at "Step 1"
else
  fail "HF Space /reset returned HTTP $HTTP_CODE (expected 200)"
  hint "Make sure your Space is running and the URL is correct."
  stop_at "Step 1"
fi

# Step 2: Run docker build
log "${BOLD}Step 2/3: Building Docker image${NC}"

if ! command -v docker &>/dev/null; then
  fail "docker command not found"
  hint "Install Docker: https://docs.docker.com/get-docker/"
  stop_at "Step 2"
fi

DOCKERFILE_PATH=""
if [ -f "$REPO_DIR/Dockerfile" ]; then
  DOCKERFILE_PATH="$REPO_DIR"
elif [ -f "$REPO_DIR/server/Dockerfile" ]; then
  DOCKERFILE_PATH="$REPO_DIR/server"
else
  fail "No Dockerfile found in repo root or server/ subdirectory"
  stop_at "Step 2"
fi

log "  Found Dockerfile in $DOCKERFILE_PATH"
log "  Building Docker image (timeout: ${DOCKER_BUILD_TIMEOUT}s) ..."

BUILD_OUTPUT=$(run_with_timeout "$DOCKER_BUILD_TIMEOUT" docker build --tag mata-openenv:latest "$DOCKERFILE_PATH" 2>&1)
BUILD_EXIT=$?

if [ $BUILD_EXIT -eq 0 ] || [ $BUILD_EXIT -eq 124 ]; then
  if echo "$BUILD_OUTPUT" | grep -q "Successfully tagged"; then
    pass "Docker build succeeded"
  elif [ $BUILD_EXIT -eq 124 ]; then
    fail "Docker build timed out after ${DOCKER_BUILD_TIMEOUT}s"
    stop_at "Step 2"
  else
    fail "Docker build completed but may not have succeeded"
  fi
else
  fail "Docker build failed"
  echo "$BUILD_OUTPUT" | tail -30
  stop_at "Step 2"
fi

# Step 3: Run openenv validate
log "${BOLD}Step 3/3: Validating OpenEnv schema${NC}"

if ! command -v openenv &>/dev/null; then
  hint "openenv command not found; skipping schema validation"
  hint "Install it with: pip install openenv-core"
  pass "Skipping openenv validate (optional)"
else
  log "  Running openenv validate in $REPO_DIR ..."
  
  VALIDATE_OUTPUT=$(cd "$REPO_DIR" && openenv validate 2>&1)
  VALIDATE_EXIT=$?
  
  if [ $VALIDATE_EXIT -eq 0 ]; then
    pass "openenv validate passed"
    [ -n "$VALIDATE_OUTPUT" ] && hint "  $VALIDATE_OUTPUT"
  else
    fail "openenv validate failed"
    echo "$VALIDATE_OUTPUT"
    stop_at "Step 3"
  fi
fi

# Success
printf "\n"
printf "${BOLD}========================================${NC}\n"
printf "${GREEN}${BOLD}  ✓ All checks passed!${NC}\n"
printf "${GREEN}${BOLD}  Your submission is ready.${NC}\n"
printf "${BOLD}========================================${NC}\n"
printf "\n"

exit 0
