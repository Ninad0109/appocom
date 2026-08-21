#!/bin/bash
set -e

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$DIR"

if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

source venv/bin/activate
pip install -r requirements.txt

echo "Starting Edge Gateway on port ${GATEWAY_PORT:-8080}..."
export GATEWAY_PORT=${GATEWAY_PORT:-8080}
python gateway.py
