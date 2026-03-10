import os
import re
from typing import List, Tuple


def extract_text_from_pdf(filepath: str) -> str:
    """Extract text from a PDF file."""
    try:
        from PyPDF2 import PdfReader
        reader = PdfReader(filepath)
        text = ''
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + '\n\n'
        return text.strip()
    except Exception as e:
        print(f"Error extracting PDF: {e}")
        return ''


def extract_text_from_docx(filepath: str) -> str:
    """Extract text from a DOCX file."""
    try:
        from docx import Document
        doc = Document(filepath)
        text = ''
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text += paragraph.text + '\n'
        return text.strip()
    except Exception as e:
        print(f"Error extracting DOCX: {e}")
        return ''


def extract_text_from_txt(filepath: str) -> str:
    """Extract text from a TXT file."""
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read().strip()
    except Exception as e:
        print(f"Error extracting TXT: {e}")
        return ''


def extract_text(filepath: str, file_type: str) -> str:
    """Extract text based on file type."""
    extractors = {
        'pdf': extract_text_from_pdf,
        'docx': extract_text_from_docx,
        'txt': extract_text_from_txt,
    }
    extractor = extractors.get(file_type.lower())
    if extractor:
        return extractor(filepath)
    return ''


def clean_text(text: str) -> str:
    """Clean and normalize extracted text."""
    # Remove excessive whitespace
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r' {2,}', ' ', text)
    # Remove special characters that aren't useful
    text = re.sub(r'[^\w\s.,;:!?\'\"()\-\n/]', '', text)
    return text.strip()


def chunk_text(text: str, chunk_size: int = 512, overlap: int = 50) -> List[str]:
    """Split text into overlapping chunks preserving context."""
    words = text.split()
    if len(words) <= chunk_size:
        return [text] if text.strip() else []

    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk = ' '.join(words[start:end])

        # Try to end at a sentence boundary
        if end < len(words):
            last_period = chunk.rfind('.')
            last_question = chunk.rfind('?')
            last_exclaim = chunk.rfind('!')
            best_break = max(last_period, last_question, last_exclaim)
            if best_break > len(chunk) * 0.5:
                chunk = chunk[:best_break + 1]

        chunks.append(chunk.strip())
        start = end - overlap

    return [c for c in chunks if c.strip()]


def process_document(filepath: str, file_type: str, chunk_size: int = 512, overlap: int = 50) -> Tuple[str, List[str]]:
    """Full pipeline: extract → clean → chunk."""
    raw_text = extract_text(filepath, file_type)
    cleaned_text = clean_text(raw_text)
    chunks = chunk_text(cleaned_text, chunk_size, overlap)
    return cleaned_text, chunks
