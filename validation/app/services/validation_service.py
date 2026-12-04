# F.285.4 - Garden image validation service

import logging

from app.core.config import settings, resolve_threshold
from app.models.resnet18_model import ResNet18Classifier
from app.schemas.validation_response import (
    ModelInfo,
    ValidationResponse,
)

logger = logging.getLogger(__name__)

classifier = ResNet18Classifier(
    settings.model_path,
    settings.metadata_path,
)


def validate(image, request_id: str) -> ValidationResponse:

    predicted_class, confidence = classifier.predict(image)

    threshold = resolve_threshold(classifier.metadata)

    valid = (
        predicted_class == "garden"
        and confidence >= threshold
    )

    reason_code = None

    if not valid:
        reason_code = (
            "LOW_CONFIDENCE"
            if predicted_class == "garden"
            else "NOT_A_GARDEN"
        )

    logger.info(
        "Validation request_id=%s model=%s run_id=%s "
        "class=%s confidence=%.4f threshold=%.4f valid=%s",
        request_id,
        classifier.metadata["version"],
        classifier.metadata.get("run_id", "legacy"),
        predicted_class,
        confidence,
        threshold,
        valid,
    )

    return ValidationResponse(
        request_id=request_id,
        valid=valid,
        status="VALID" if valid else "INVALID",
        confidence=confidence,
        predicted_class=predicted_class,
        model=ModelInfo(
            name="resnet18",
            version=classifier.metadata["version"],
        ),
        reason_code=reason_code,
        message=(
            "Photo de jardin valide"
            if valid
            else "Photo non valide"
        ),
    )