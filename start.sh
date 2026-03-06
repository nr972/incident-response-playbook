#!/usr/bin/env bash
set -e

# Incident Response Playbook — Startup Script
# Starts the FastAPI backend and Streamlit frontend

API_PORT=8000
FRONTEND_PORT=8501
API_PID=""
FRONTEND_PID=""

cleanup() {
    echo ""
    echo "Shutting down..."
    [ -n "$FRONTEND_PID" ] && kill "$FRONTEND_PID" 2>/dev/null && echo "Stopped frontend."
    [ -n "$API_PID" ] && kill "$API_PID" 2>/dev/null && echo "Stopped API server."
    wait "$FRONTEND_PID" "$API_PID" 2>/dev/null
    echo "All services stopped."
    exit 0
}

trap cleanup SIGINT SIGTERM EXIT

# --- Check Python version ---
PYTHON=""
for cmd in python3 python; do
    if command -v "$cmd" &>/dev/null; then
        version=$("$cmd" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>/dev/null)
        major=$("$cmd" -c "import sys; print(sys.version_info.major)" 2>/dev/null)
        minor=$("$cmd" -c "import sys; print(sys.version_info.minor)" 2>/dev/null)
        if [ "$major" -ge 3 ] && [ "$minor" -ge 11 ]; then
            PYTHON="$cmd"
            echo "Found Python $version ($cmd)"
            break
        fi
    fi
done

if [ -z "$PYTHON" ]; then
    echo "Error: Python 3.11 or higher is required."
    echo "Please install Python from https://www.python.org/downloads/"
    exit 1
fi

# --- Create and activate virtual environment ---
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    "$PYTHON" -m venv .venv
fi

echo "Activating virtual environment..."
source .venv/bin/activate

# --- Install dependencies ---
echo "Installing dependencies..."
pip install -e . --quiet

# --- Load .env if present ---
if [ -f .env ]; then
    echo "Loading .env file..."
    set -a
    source .env
    set +a
fi

# --- Check ports ---
check_port() {
    if lsof -i :"$1" -sTCP:LISTEN &>/dev/null; then
        echo "Error: Port $1 is already in use."
        echo "Stop the process using port $1, or change the port in .env."
        return 1
    fi
    return 0
}

if ! check_port "$API_PORT" || ! check_port "$FRONTEND_PORT"; then
    exit 1
fi

# --- Start API server ---
echo "Starting API server on port $API_PORT..."
python -m uvicorn irp_app.main:app --host 0.0.0.0 --port "$API_PORT" &
API_PID=$!

# --- Start Streamlit frontend ---
echo "Starting frontend on port $FRONTEND_PORT..."
python -m streamlit run irp_frontend/app.py \
    --server.port "$FRONTEND_PORT" \
    --server.headless true &
FRONTEND_PID=$!

# --- Wait briefly, then open browser ---
sleep 2

FRONTEND_URL="http://localhost:$FRONTEND_PORT"
echo ""
echo "============================================"
echo "  Incident Response Playbook is running!"
echo "  Frontend: $FRONTEND_URL"
echo "  API docs: http://localhost:$API_PORT/docs"
echo "  Press Ctrl+C to stop."
echo "============================================"
echo ""

if command -v open &>/dev/null; then
    open "$FRONTEND_URL"
elif command -v xdg-open &>/dev/null; then
    xdg-open "$FRONTEND_URL"
fi

# --- Wait for background processes ---
wait
