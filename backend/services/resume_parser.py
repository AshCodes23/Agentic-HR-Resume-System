"""
Resume Parser — Extracts text from PDF and DOCX resume files.
Uses PyMuPDF for PDFs and python-docx for Word documents.
"""
import os
import re
import fitz  # PyMuPDF
from docx import Document


def parse_pdf(file_path):
    """
    Extract text from a PDF file using PyMuPDF.
    
    Args:
        file_path: Path to the PDF file
        
    Returns:
        str: Extracted and cleaned text
    """
    text_parts = []
    
    with fitz.open(file_path) as doc:
        for page in doc:
            text_parts.append(page.get_text())
    
    raw_text = "\n".join(text_parts)
    return _clean_text(raw_text)


def parse_docx(file_path):
    """
    Extract text from a DOCX file using python-docx.
    
    Args:
        file_path: Path to the DOCX file
        
    Returns:
        str: Extracted and cleaned text
    """
    doc = Document(file_path)
    text_parts = []
    
    # Extract from paragraphs
    for para in doc.paragraphs:
        if para.text.strip():
            text_parts.append(para.text.strip())
    
    # Extract from tables
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                text_parts.append(row_text)
    
    raw_text = "\n".join(text_parts)
    return _clean_text(raw_text)


def parse_resume(file_path):
    """
    Auto-detect file format and extract text.
    
    Args:
        file_path: Path to the resume file (PDF or DOCX)
        
    Returns:
        str: Extracted and cleaned text
        
    Raises:
        ValueError: If file format is not supported
    """
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext == ".pdf":
        return parse_pdf(file_path)
    elif ext == ".docx":
        return parse_docx(file_path)
    else:
        raise ValueError(f"Unsupported file format: {ext}. Use PDF or DOCX.")


def _clean_text(text):
    """
    Clean extracted text: normalize whitespace, remove control chars, etc.
    
    Args:
        text: Raw extracted text
        
    Returns:
        str: Cleaned text
    """
    # Remove null bytes and control characters (keep newlines and tabs)
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
    
    # Normalize multiple spaces to single space
    text = re.sub(r'[ \t]+', ' ', text)
    
    # Normalize multiple newlines to double newline
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    # Strip leading/trailing whitespace from each line
    lines = [line.strip() for line in text.split('\n')]
    text = '\n'.join(lines)
    
    return text.strip()
