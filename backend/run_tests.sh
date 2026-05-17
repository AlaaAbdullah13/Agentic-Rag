#!/usr/bin/env bash
# API smoke tests — run while uvicorn is listening on port 8000.
set -euo pipefail

BASE_URL="${BASE_URL:-http://127.0.0.1:8000}"

run_test() {
  local name="$1"
  local message="$2"
  echo ""
  echo "=== $name ==="
  curl -s -X POST "$BASE_URL/consult" -F "message=$message" | python3 -m json.tool
}

echo "CardioAssist API smoke tests → $BASE_URL"

run_test "Scenario 1 — Out of scope" "What is the capital of France?"
run_test "Scenario 2 — In scope (hypertension)" "What blood pressure defines hypertension?"
run_test "Scenario 2 — In scope (heart attack)" "What are the symptoms of a heart attack?"
run_test "Scenario 3 — In scope, not in KB" "What is the best treatment for atrial fibrillation?"
run_test "Empty input guard" "   "

echo ""
echo "Done."
