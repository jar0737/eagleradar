import easyocr

reader = easyocr.Reader(["de"], gpu=False)


def read_text(image_path: str) -> list[dict]:
    results = reader.readtext(image_path)

    extracted_text = []

    for _, text, confidence in results:
        extracted_text.append({"text": text, "confidence": float(confidence)})

    return extracted_text
