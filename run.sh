#!/usr/bin/env bash
set -e

if [ ! -f .env ]; then
  echo "Warning: .env file not found. Copy .env.example to .env and set GROQ_API_KEY."
fi

source .venv/bin/activate
exec python app.py
