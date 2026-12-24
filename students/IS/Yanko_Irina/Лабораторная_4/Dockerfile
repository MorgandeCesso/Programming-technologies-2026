FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements*.txt .
ARG EMBEDDER=local
RUN if [ "$EMBEDDER" = "bge" ]; then pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && pip install --no-cache-dir -r requirements-bge.txt; else pip install --no-cache-dir -r requirements.txt; fi
COPY . .
RUN sed -i 's/\r$//' /app/entrypoint.sh
EXPOSE 8000
CMD ["/bin/sh", "/app/entrypoint.sh"]
