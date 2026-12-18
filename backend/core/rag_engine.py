from backend.core.pdf_reader import read_pdf
from backend.core.ai_brain import ask_ai
from pathlib import Path

UPLOAD_DIR = Path(__file__).resolve().parents[2] / "uploads"


def ask_pdf(filename: str, question: str):
    file_path = UPLOAD_DIR / Path(filename).name

    if not file_path.exists() or file_path.suffix.lower() != ".pdf":
        return "PDF file not found. Please upload the PDF first."

    pdf_text = read_pdf(str(file_path))

    if not pdf_text or pdf_text.startswith("PDF Error:"):
        return "Unable to read the PDF."

    prompt = f"""
    Answer the question using the PDF content below.
    If the answer is not available in the PDF, clearly say so.
    Explain in simple English and natural Telugu.

    PDF CONTENT:
    {pdf_text[:12000]}

    QUESTION:
    {question}
    """

    return ask_ai(prompt)
