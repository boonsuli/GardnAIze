# F.285.1 - GDAI-VALID FastAPI application

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.validation_controller import router
from app.services.validation_service import classifier

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        classifier.load()

        if classifier.ready:
            logger.info(
                "Model loaded: version=%s run_id=%s",
                classifier.metadata.get("version"),
                classifier.metadata.get("run_id", "legacy"),
            )
        else:
            logger.warning("Trained model is not installed")

    except (ValueError, RuntimeError, KeyError, OSError):
        logger.exception("Model loading failed")

    yield


app = FastAPI(
    title="GardnAIze GDAI-VALID",
    version="0.2.0",
    description=(
        "Garden image validation using a trained ResNet-18. "
        "Supported classes: garden, not_garden and unusable. "
        "Supported image formats: JPEG, PNG and WebP. "
        "Maximum image size: 5 MiB by default."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.include_router(router)