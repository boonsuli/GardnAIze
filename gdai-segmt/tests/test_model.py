import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from model import GardenUNet


def test_output_shape():
    model = GardenUNet(pretrained=False).eval()
    with torch.no_grad():
        output = model(torch.randn(1, 3, 128, 128))
    assert output.shape == (1, 6, 128, 128)


def test_encoder_stages():
    model = GardenUNet(pretrained=False)
    assert not any(p.requires_grad for p in model.encoder.parameters())
    model.set_encoder_stage("partial")
    assert all(p.requires_grad for p in model.encoder.layer4.parameters())
    assert not any(p.requires_grad for p in model.encoder.layer1.parameters())
    model.set_encoder_stage("full")
    assert all(p.requires_grad for p in model.encoder.parameters())


def test_frozen_batchnorm():
    model = GardenUNet(pretrained=False).train()
    assert not model.encoder.bn1.training
    assert model.head.training
