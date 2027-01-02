# F.285.3 - Versioned ResNet-18 classifier

"""Load a versioned checkpoint; never infer with random weights."""

import hashlib
import json

from pathlib import Path
from threading import Lock

from app.core.config import resolve_threshold


class ModelUnavailable(RuntimeError):
    pass


class ResNet18Classifier:

    def __init__(self, model_path: str, metadata_path: str):
        self.model_path = Path(model_path)
        self.metadata_path = Path(metadata_path)

        self._model = None
        self._metadata = None
        self._transform = None
        self._lock = Lock()

    @property
    def ready(self) -> bool:
        return self._model is not None

    @property
    def metadata(self) -> dict:
        return self._metadata or {
            "name": "resnet18",
            "version": "unavailable",
        }

    def load(self) -> None:

        self._model = None
        self._metadata = None
        self._transform = None

        if (
            not self.model_path.is_file()
            or not self.metadata_path.is_file()
        ):
            return

        import torch
        from torchvision import models, transforms

        metadata = json.loads(
            self.metadata_path.read_text(encoding="utf-8")
        )

        classes = metadata["classes"]

        if (
            not isinstance(classes, list)
            or len(classes) != 3
            or set(classes) != {
                "garden",
                "not_garden",
                "unusable",
            }
        ):
            raise ValueError(
                "Model metadata must define the three expected classes"
            )

        if not metadata.get("version"):
            raise ValueError("Missing model version")

        # Validate the effective threshold before loading.
        resolve_threshold(metadata)

        # Verify checkpoint integrity when available.
        expected_hash = metadata.get("weights_sha256")

        if expected_hash:
            with self.model_path.open("rb") as f:
                actual_hash = hashlib.file_digest(
                    f, "sha256"
                ).hexdigest()

            if actual_hash != expected_hash:
                raise ValueError(
                    "Model weights SHA256 mismatch"
                )

        # Create architecture without random-weight inference.
        model = models.resnet18(weights=None)

        model.fc = torch.nn.Linear(
            model.fc.in_features,
            len(classes),
        )

        state = torch.load(
            self.model_path,
            map_location="cpu",
            weights_only=True,
        )

        model.load_state_dict(state, strict=True)
        model.eval()

        transform = transforms.Compose([
            transforms.Resize(256),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=metadata.get(
                    "mean",
                    [0.485, 0.456, 0.406],
                ),
                std=metadata.get(
                    "std",
                    [0.229, 0.224, 0.225],
                ),
            ),
        ])

        # Publish only a fully loaded model.
        self._transform = transform
        self._metadata = metadata
        self._model = model

    def predict(self, image):

        if not self.ready:
            raise ModelUnavailable(
                "Trained model is not installed"
            )

        import torch

        with self._lock, torch.inference_mode():

            tensor = self._transform(image).unsqueeze(0)

            logits = self._model(tensor)

            scores = torch.softmax(logits, dim=1)[0]

            if not torch.isfinite(scores).all().item():
                raise ModelUnavailable(
                    "Model returned invalid probabilities"
                )

        index = int(scores.argmax().item())

        return (
            self._metadata["classes"][index],
            float(scores[index].item()),
        )