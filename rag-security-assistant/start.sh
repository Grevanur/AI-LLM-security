#!/bin/bash
echo "Starting Local RAG Security Assistant Backend..."
# Check for virtual environment activation
if [ -z "$VIRTUAL_ENV" ]; then
    echo "Warning: Running outside an active python venv."
fi
uvicorn app.main:app --host 0.0.0.0 --port 8000
