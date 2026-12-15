import pytesseract

from utils.pdf_utils import render_pdf_pages


def ocr_pdf(path: str):
    """Read a scanned PDF with Tesseract.

    Returns (text, confidence). Confidence is the average word confidence
    reported by Tesseract, as a number between 0 and 1.
    """
    texts, confidences = [], []

    for image in render_pdf_pages(path):
        texts.append(pytesseract.image_to_string(image))
        data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
        for word, conf in zip(data["text"], data["conf"]):
            if word.strip() and float(conf) >= 0:
                confidences.append(float(conf))

    confidence = (sum(confidences) / len(confidences) / 100) if confidences else 0.0
    return "\n".join(texts).strip(), round(confidence, 2)
