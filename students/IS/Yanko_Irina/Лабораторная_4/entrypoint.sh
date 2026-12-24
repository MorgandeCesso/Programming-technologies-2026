#!/bin/sh
set -eu

echo "Запуск API"
exec uvicorn main:app --host 0.0.0.0 --port 8000
