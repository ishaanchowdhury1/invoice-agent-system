import pdfplumber
import pypdfium2 as pdfium


def extract_text_from_pdf(path: str) -> str:
    """Read the text layer of a PDF. Scanned PDFs have none and return an empty string."""
    text = ""
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text.strip()


def render_pdf_pages(path: str, scale: int = 3):
    """Turn every PDF page into a grayscale image, so OCR can read it."""
    pdf = pdfium.PdfDocument(path)
    try:
        return [pdf[i].render(scale=scale).to_pil().convert("L") for i in range(len(pdf))]
    finally:
        pdf.close()
