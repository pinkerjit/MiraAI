FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg libgomp1 curl espeak-ng && rm -rf /var/lib/apt/lists/*
COPY requirements-local.txt requirements-local.txt
RUN pip install --no-cache-dir -r requirements-local.txt
COPY . .
RUN mkdir -p /app/data /app/models/whisper /app/models/piper
EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
