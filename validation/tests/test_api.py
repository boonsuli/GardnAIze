# F.286.1 - GDAI-VALID API regression tests

from io import BytesIO

import pytest

from PIL import Image
from fastapi.testclient import TestClient

from app.main import app
from app.core.config import settings, resolve_threshold
from app.models.resnet18_model import ModelUnavailable
from app.services.validation_service import classifier


def image_bytes():
    buf = BytesIO()
    Image.new("RGB", (32, 32)).save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def client(monkeypatch):

    # Prevent tests from loading real deployment weights.
    monkeypatch.setattr(classifier, "load", lambda: None)
    monkeypatch.setattr(classifier, "_model", None)
    monkeypatch.setattr(classifier, "_metadata", None)

    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def ready_model(monkeypatch):

    monkeypatch.setattr(classifier, "_model", object())

    monkeypatch.setattr(
        classifier,
        "_metadata",
        {
            "version": "v3",
            "run_id": "run02",
            "classes": [
                "garden",
                "not_garden",
                "unusable",
            ],
        },
    )

    monkeypatch.setattr(
        "app.core.config.settings",
        type(
            "TestSettings",
            (),
            {"decision_threshold": 0.70},
        )(),
    )


@pytest.mark.parametrize(
    "endpoint",
    ["/docs", "/redoc", "/openapi.json"],
)
def test_documentation(client, endpoint):
    assert client.get(endpoint).status_code == 200


def test_health_without_model(client):
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["model_ready"] is False


def test_health_with_model(client, ready_model):
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["model_ready"] is True


def test_model_info(client, ready_model):
    response = client.get("/api/v1/model/info")

    assert response.status_code == 200

    body = response.json()

    assert body["ready"] is True
    assert body["version"] == "v3"
    assert body["run_id"] == "run02"
    assert body["threshold"] == 0.70


def test_missing_model_returns_503(client):

    response = client.post(
        "/api/v1/validation/photo",
        files={
            "photo": (
                "garden.png",
                image_bytes(),
                "image/png",
            )
        },
    )

    assert response.status_code == 503


def test_bad_mime_returns_415(client):

    response = client.post(
        "/api/v1/validation/photo",
        files={
            "photo": (
                "x.txt",
                b"hello",
                "text/plain",
            )
        },
    )

    assert response.status_code == 415


def test_invalid_image_returns_422(client):

    response = client.post(
        "/api/v1/validation/photo",
        files={
            "photo": (
                "x.png",
                b"not an image",
                "image/png",
            )
        },
    )

    assert response.status_code == 422


def test_large_image_returns_413(client):

    response = client.post(
        "/api/v1/validation/photo",
        files={
            "photo": (
                "large.png",
                b"x" * (settings.max_image_bytes + 1),
                "image/png",
            )
        },
    )

    assert response.status_code == 413


def test_long_description_returns_422(client):

    response = client.post(
        "/api/v1/validation/photo",
        files={
            "photo": (
                "garden.png",
                image_bytes(),
                "image/png",
            )
        },
        data={"description": "x" * 1001},
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "predicted_class,confidence,expected_valid,reason",
    [
        ("garden", 0.95, True, None),
        ("garden", 0.70, True, None),
        ("garden", 0.69, False, "LOW_CONFIDENCE"),
        ("not_garden", 0.95, False, "NOT_A_GARDEN"),
        ("unusable", 0.95, False, "NOT_A_GARDEN"),
    ],
)
def test_validation_decision(
    client,
    ready_model,
    monkeypatch,
    predicted_class,
    confidence,
    expected_valid,
    reason,
):

    monkeypatch.setattr(
        classifier,
        "predict",
        lambda image: (predicted_class, confidence),
    )

    response = client.post(
        "/api/v1/validation/photo",
        files={
            "photo": (
                "test.png",
                image_bytes(),
                "image/png",
            )
        },
        data={"request_id": "test-run02"},
    )

    assert response.status_code == 200

    body = response.json()

    assert body["valid"] is expected_valid
    assert body["predicted_class"] == predicted_class
    assert body["reason_code"] == reason
    assert body["request_id"] == "test-run02"
    assert body["model"]["version"] == "v3"

    assert body["status"] == (
        "VALID" if expected_valid else "INVALID"
    )


def test_threshold_environment_priority(ready_model):

    assert resolve_threshold(
        {"threshold": 0.90}
    ) == 0.70