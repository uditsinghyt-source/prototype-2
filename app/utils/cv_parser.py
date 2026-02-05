import os
from pypdf import PdfReader
from docx import Document

def extract_text_from_file(filepath):
    """
    Extracts text from a PDF or DOCX file.
    Returns the text content or an empty string if failed.
    """
    ext = os.path.splitext(filepath)[1].lower()
    text = ""

    try:
        if ext == '.pdf':
            reader = PdfReader(filepath)
            for page in reader.pages:
                text += page.extract_text() + "\n"
        elif ext in ['.doc', '.docx']:
            # python-docx only supports .docx directly. .doc support is limited.
            if ext == '.doc':
                 # .doc is binary, python-docx can't read it.
                 # For now we'll skip or return error message text.
                 return "[Error: .doc format not supported, please convert to .docx or .pdf]"

            doc = Document(filepath)
            for para in doc.paragraphs:
                text += para.text + "\n"
    except Exception as e:
        print(f"Error extracting text from {filepath}: {e}")
        return ""

    return text.strip()
