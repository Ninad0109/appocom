#!/bin/bash

# Quick test script for DPDP compliance simulator

BASE_URL=${1:-"http://localhost:8000"}

echo "Checking if backend is running at $BASE_URL..."
if ! curl -s "$BASE_URL/health" > /dev/null; then
    echo "Warning: Health check failed or /health endpoint not found."
    echo "Is the backend running at $BASE_URL?"
else
    echo "Backend is up!"
fi

echo "Running DPDP Compliance Simulator for ALL pillars..."
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"
python3 "$SCRIPT_DIR/demo_simulator.py" --pillar all --base-url "$BASE_URL" --fast

echo "Done!"
