import email
from email import policy
from io import BytesIO

from pypdf import PdfReader
from docx import Document


def parse_document(filename: str, content: bytes) -> str:
    """Extract raw text from an uploaded complaint document.
    No OCR — assumes text-based PDFs/DOCX/EML/TXT, per assessment scope."""
    ext = filename.lower().rsplit(".", 1)[-1]

    if ext == "pdf":
        reader = PdfReader(BytesIO(content))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    if ext == "docx":
        doc = Document(BytesIO(content))
        return "\n".join(p.text for p in doc.paragraphs)

    if ext == "eml":
        msg = email.message_from_bytes(content, policy=policy.default)
        parts = [f"From: {msg['from']}", f"Subject: {msg['subject']}"]
        body = msg.get_body(preferencelist=("plain",))
        if body:
            parts.append(body.get_content())
        return "\n".join(parts)

    # txt or anything else — best-effort decode
    return content.decode("utf-8", errors="ignore")
