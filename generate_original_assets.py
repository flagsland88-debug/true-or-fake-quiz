#!/usr/bin/env python3
import json
from pathlib import Path

from PIL import Image, ImageDraw


ASSETS = Path("/assets")
IMAGE_NAME = "quiz_background.png"


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    width, height = 1920, 1080
    image = Image.new("RGB", (width, height), "#101820")
    draw = ImageDraw.Draw(image)

    for y in range(height):
        blend = y / (height - 1)
        color = (
            int(12 + 8 * blend),
            int(24 + 14 * blend),
            int(42 + 20 * blend),
        )
        draw.line((0, y, width, y), fill=color)

    draw.polygon(
        [(0, 0), (width * 0.46, 0), (width * 0.18, height), (0, height)],
        fill="#17344A",
    )
    draw.polygon(
        [(width, 0), (width * 0.72, 0), (width, height * 0.70)],
        fill="#24354A",
    )
    for x, y, radius in [
        (150, 160, 7), (400, 820, 6), (1640, 220, 8),
        (1490, 860, 5), (970, 130, 5), (810, 920, 7),
        (1770, 580, 6), (230, 510, 5), (1190, 720, 5),
    ]:
        draw.ellipse(
            (x - radius, y - radius, x + radius, y + radius),
            fill="#D9E7F2",
        )

    image.save(ASSETS / IMAGE_NAME, format="PNG", optimize=True)
    manifest = {
        "images": [{
            "file": IMAGE_NAME,
            "license": "CC0 1.0",
            "source": "Original procedural artwork created for True or Fake Studio by generate_original_assets.py; no third-party material.",
        }],
        "music": [],
        "sounds": [],
    }
    (ASSETS / "license_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Created {ASSETS / IMAGE_NAME} and {ASSETS / 'license_manifest.json'}")


if __name__ == "__main__":
    main()
