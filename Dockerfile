FROM python:3.12-slim

WORKDIR /app

COPY server.py ./
COPY data ./data

ENTRYPOINT ["python3", "server.py"]
