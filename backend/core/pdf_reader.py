from pypdf import PdfReader

def read_pdf(file_path: str):
    try:
        reader = PdfReader(file_path)
        text = ""

        for page in reader.pages:
            text += page.extract_text() or ""

        return text

    except Exception as e:
        return f"PDF Error: {str(e)}"