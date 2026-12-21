import numpy as np
import pytest

from eagleradar.vision.preprocessing import preprocess_image


@pytest.mark.parametrize(
    "shape",
    [
        (100, 200, 3),  # Farbbild
        (100, 200),  # Graustufenbild
    ],
)
def test_preprocess_image(shape):
    image = np.zeros(shape, dtype=np.uint8)

    result = preprocess_image(image)

    assert result.shape == (200, 400)
    assert result.dtype == np.uint8


def test_noise_reduction():
    image = np.zeros((100, 200, 3), dtype=np.uint8)

    result = preprocess_image(image, remove_noise=True)

    assert result.shape == (200, 400)


def test_invalid_image():
    with pytest.raises(ValueError):
        preprocess_image(None)
