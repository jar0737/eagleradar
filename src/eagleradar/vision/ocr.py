_reader = None


def get_reader():
    global _reader

    if _reader is None:
        import easyocr

        _reader = easyocr.Reader(["de"], gpu=False)

    return _reader


def read_text(image_path: str) -> list[dict]:
    reader = get_reader()
    results = reader.readtext(image_path)

    extracted_text = []

    for _, text, confidence in results:
        extracted_text.append({"text": text, "confidence": float(confidence)})

    return extracted_text
