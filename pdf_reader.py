"""PDF text extraction with PyQt6-Pdf (headless, no window needed)."""
import os
import threading

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QCoreApplication
from PyQt6.QtPdf import QPdfDocument

_app = QCoreApplication.instance() or QCoreApplication([])
_lock = threading.Lock()


def extract_text(path: str, max_pages: int = 60) -> str:
    with _lock:
        doc = QPdfDocument(None)
        if doc.load(path) != QPdfDocument.Error.None_:
            raise ValueError("Cannot open the PDF file")
        parts = []
        for page in range(min(doc.pageCount(), max_pages)):
            parts.append(doc.getAllText(page).text())
        doc.close()
        return "\n".join(parts)
