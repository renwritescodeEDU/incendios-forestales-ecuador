#!/bin/bash
cd "$(dirname "$0")/../.." # Root del proyecto
source venv/bin/activate
echo "Iniciando FastAPI en http://localhost:8000"
uvicorn src.web.api.main:app --reload --host 0.0.0.0 --port 8000
