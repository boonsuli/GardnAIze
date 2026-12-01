"""Six-class semantic segmentation with a ResNet-18 encoder."""
import torch
from torch import nn
from torch.nn import functional as F
from torchvision.models import resnet18, ResNet18_Weights

CLASSES = ("LAWN", "VEGETATION", "SOIL", "HARD_SURFACE", "STRUCTURE", "OTHER")


class DecoderBlock(nn.Module):
    def __init__(self, in_channels, skip_channels, out_channels):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv2d(in_channels + skip_channels, out_channels, 3, padding=1, bias=False),
            nn.GroupNorm(8, out_channels), nn.ReLU(inplace=True),
            nn.Conv2d(out_channels, out_channels, 3, padding=1, bias=False),
            nn.GroupNorm(8, out_channels), nn.ReLU(inplace=True),
        )

    def forward(self, x, skip):
        x = F.interpolate(x, size=skip.shape[-2:], mode="bilinear", align_corners=False)
        return self.conv(torch.cat((x, skip), dim=1))


class GardenUNet(nn.Module):
    def __init__(self, pretrained=True, num_classes=len(CLASSES)):
        super().__init__()
        self.encoder = resnet18(weights=ResNet18_Weights.DEFAULT if pretrained else None)
        self.encoder.fc = nn.Identity()
        self.d4 = DecoderBlock(512, 256, 256)
        self.d3 = DecoderBlock(256, 128, 128)
        self.d2 = DecoderBlock(128, 64, 64)
        self.d1 = DecoderBlock(64, 64, 32)
        self.head = nn.Conv2d(32, num_classes, 1)
        self.set_encoder_stage("frozen")

    def set_encoder_stage(self, stage):
        if stage not in ("frozen", "partial", "full"):
            raise ValueError(stage)
        for name, param in self.encoder.named_parameters():
            param.requires_grad = stage == "full" or (
                stage == "partial" and name.startswith(("layer3.", "layer4.")))
        self.train(self.training)

    def train(self, mode=True):
        super().train(mode)
        # Keep frozen encoder batch-normalization statistics fixed.
        for module in self.encoder.modules():
            if isinstance(module, nn.BatchNorm2d) and not any(
                p.requires_grad for p in module.parameters()
            ):
                module.eval()
        return self

    def forward(self, x):
        size = x.shape[-2:]
        e = self.encoder
        s0 = e.relu(e.bn1(e.conv1(x)))
        s1 = e.layer1(e.maxpool(s0))
        s2 = e.layer2(s1)
        s3 = e.layer3(s2)
        s4 = e.layer4(s3)
        y = self.d1(self.d2(self.d3(self.d4(s4, s3), s2), s1), s0)
        return F.interpolate(self.head(y), size=size, mode="bilinear", align_corners=False)
