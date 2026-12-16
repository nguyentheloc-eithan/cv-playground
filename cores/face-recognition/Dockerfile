# Face recognition service.  docker build -t face-ai cores/face-recognition
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /srv
RUN apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml ./
COPY face_ai ./face_ai
COPY config ./config
COPY models ./models
# editable install keeps config/ and models/ next to the package
RUN pip install opencv-python-headless -e ".[service]"
RUN useradd -r -u 10001 faceai
USER faceai
EXPOSE 8200
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8200/healthz')"
CMD ["python", "-m", "face_ai.service", "--host", "0.0.0.0"]
