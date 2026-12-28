# F.285.2 - GDAI-VALID runtime configuration

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    model_path: str = os.getenv(
        "VALID_MODEL_PATH",
        "/models/garden_resnet18.pt",
    )

    metadata_path: str = os.getenv(
        "VALID_METADATA_PATH",
        "/models/metadata.json",
    )

    max_image_bytes: int = int(
        os.getenv(
            "VALID_MAX_IMAGE_BYTES",
            str(5 * 1024 * 1024),
        )
    )

    decision_threshold: float | None = (
        float(os.environ["VALID_THRESHOLD"])
        if "VALID_THRESHOLD" in os.environ
        else None
    )


settings = Settings()


def resolve_threshold(metadata: dict) -> float:
    threshold = (
        settings.decision_threshold
        if settings.decision_threshold is not None
        else float(metadata.get("threshold", 0.70))
    )

    if not 0.0 <= threshold <= 1.0:
        raise ValueError(
            "Validation threshold must be between 0 and 1"
        )

    return threshold