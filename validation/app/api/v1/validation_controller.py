# F.285.5 - GDAI-VALID REST API v1

from uuid import uuid4

from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    UploadFile,
)

from app.core.config import settings, resolve_threshold
from app.models.resnet18_model import ModelUnavailable
from app.schemas.validation_response import ValidationResponse
from app.services.image_preprocessing import decode_image
from app.services.validation_service import classifier, validate


router = APIRouter(
    prefix="/api/v1",
    tags=["validation"],
)


@router.get(
    "/health",
    summary="Check service and model availability",
)
def health():
    return {
        "status": "ok",
        "model_ready": classifier.ready,
    }


@router.get(
    "/model/info",
    summary="Get active model metadata",
)
def model_info():

    return {
        **classifier.metadata,
        "ready": classifier.ready,
        "api_version": "v1",
        "service_version": "0.2.0",
        "threshold": (
            resolve_threshold(classifier.metadata)
            if classifier.ready
            else None
        ),
    }


@router.post(
    "/validation/photo",
    response_model=ValidationResponse,
    summary="Validate a garden photograph",
    description=(
        "Classifies a photograph as garden, not_garden "
        "or unusable. Only garden photographs meeting "
        "the confidence threshold are accepted."
    ),
    responses={
        413: {"description": "Image too large"},
        415: {"description": "Unsupported image"},
        422: {"description": "Invalid image or description"},
        503: {"description": "Model unavailable"},
    },
)
def validate_photo(
    photo: UploadFile = File(
        ...,
        description="JPEG, PNG or WebP photograph",
    ),
    description: str = Form(default=""),
    request_id: str | None = Form(default=None),
):

    if len(description) > 1000:
        raise HTTPException(
            422,
            "Description exceeds 1000 characters",
        )

    if photo.content_type not in (
        "image/jpeg",
        "image/png",
        "image/webp",
    ):
        raise HTTPException(
            415,
            "Unsupported image type",
        )

    content = photo.file.read(
        settings.max_image_bytes + 1
    )

    if len(content) > settings.max_image_bytes:
        raise HTTPException(413, "Image too large")

    try:
        image = decode_image(
            content,
            photo.content_type,
        )

    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc

    try:
        return validate(
            image,
            request_id or str(uuid4()),
        )

    except ModelUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc