from pathlib import Path

import pytest

from eagleradar.vision.ocr import read_text

IMAGE_DIR = Path(__file__).parent / "test_images"

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def test_read_all_images():
    """Test OCR text recognition on all available test images."""

    image_paths = [
        path
        for path in IMAGE_DIR.iterdir()
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    ]

    if not image_paths:
        pytest.skip("No OCR test images found. Add images to tests/vision/test_images/.")

    for image_path in image_paths:
        print(f"\n--- Testing: {image_path.name} ---")

        results = read_text(str(image_path))

        if not results:
            print("No text detected.")
            continue

        for result in results:
            print(f"Text: {result['text']} | Confidence: {result['confidence']:.2f}")
