FROM python:3.12-slim

WORKDIR /service

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VALID_MODEL_PATH=/models/weights/garden_resnet18_v3_run02.pth \
    VALID_METADATA_PATH=/models/metadata/garden_resnet18_v3_run02.json \
    VALID_MAX_IMAGE_BYTES=5242880 \
    VALID_THRESHOLD=0.70

COPY validation/requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt \
    && useradd -r -u 10001 appuser

COPY validation/app ./app

COPY models/weights/garden_resnet18_v3_run02.pth \
    /models/weights/garden_resnet18_v3_run02.pth

COPY models/metadata/garden_resnet18_v3_run02.json \
    /models/metadata/garden_resnet18_v3_run02.json

RUN python -c "import hashlib, json, os; from pathlib import Path; p = Path(os.environ['VALID_MODEL_PATH']); m = json.loads(Path(os.environ['VALID_METADATA_PATH']).read_text()); assert hashlib.sha256(p.read_bytes()).hexdigest() == m['weights_sha256'], 'Invalid model checksum'"

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
