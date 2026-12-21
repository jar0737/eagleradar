import cv2


def preprocess_image(image, remove_noise=False):
    """Bereitet ein Bild für die Texterkennung vor."""

    if image is None or image.size == 0:
        raise ValueError("Kein  gültiges Bild übergeben.")

    # 1. Graustufen
    if image.ndim == 2:
        gray = image.copy()
    elif image.ndim == 3 and image.shape[2] == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        raise ValueError("Bildformat nicht unterstützt.")

    if remove_noise:
        gray = cv2.medianBlur(gray, 3)

    # 2. Kleine Bilder vergrößern
    height, width = gray.shape

    if max(height, width) < 1200:
        gray = cv2.resize(
            gray,
            None,
            fx=2,
            fy=2,
            interpolation=cv2.INTER_CUBIC,
        )

    # 3. Lokalen Kontrast verbessern
    clahe = cv2.createCLAHE(
        clipLimit=2.0,
        tileGridSize=(8, 8),
    )

    enhanced = clahe.apply(gray)

    return enhanced
