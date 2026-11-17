from io import BytesIO
import re
try:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError
except ImportError:
    PdfReader = None
    PdfReadError = Exception

try:
    import docx
except ImportError:
    docx = None

def parse_resume_file(file):
    """
    Parse an uploaded file object (PDF, DOCX, or TXT) and return extracted clean text.
    Resets file pointer to 0 before and after read.
    """
    filename = (file.filename or "").lower()
    file.seek(0)
    
    if filename.endswith(".pdf"):
        return parse_pdf(file)
    elif filename.endswith(".docx"):
        return parse_docx(file)
    elif filename.endswith(".txt"):
        return parse_txt(file)
    else:
        raise ValueError("Unsupported file format. Please upload PDF, DOCX, or TXT.")

def parse_pdf(file):
    """Extract text cleanly from PDF, handling multi-page and encrypted edge cases."""
    if PdfReader is None:
        raise ValueError("pypdf is required to parse PDF files.")
    file.seek(0)
    try:
        pdf_reader = PdfReader(BytesIO(file.read()))
        if pdf_reader.is_encrypted:
            try:
                pdf_reader.decrypt("")
            except Exception:
                raise ValueError("The uploaded PDF is password protected and cannot be read.")
                
        text_parts = []
        for idx, page in enumerate(pdf_reader.pages):
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text.strip())
                
        full_text = "\n\n".join(text_parts).strip()
        if not full_text:
            raise ValueError("The PDF appears to be empty or contains only scanned images without selectable text.")
        return clean_extracted_text(full_text)
    except PdfReadError as e:
        raise ValueError(f"Corrupted or invalid PDF file: {str(e)}")
    finally:
        file.seek(0)

def parse_docx(file):
    """Extract paragraphs and table text from DOCX."""
    if docx is None:
        raise ValueError("python-docx is required to parse DOCX files.")
    file.seek(0)
    try:
        doc = docx.Document(BytesIO(file.read()))
        text_parts = []
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text.strip())
                
        # Also extract text inside tables (resumes often use tables for layouts)
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    text_parts.append(row_text)
                    
        full_text = "\n".join(text_parts).strip()
        if not full_text:
            raise ValueError("The DOCX file does not contain any readable text.")
        return clean_extracted_text(full_text)
    except Exception as e:
        raise ValueError(f"Failed to read DOCX file: {str(e)}")
    finally:
        file.seek(0)

def parse_txt(file):
    """Extract plain text with encoding fallback."""
    file.seek(0)
    raw = file.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        try:
            text = raw.decode("latin-1")
        except Exception as e:
            raise ValueError(f"Unable to decode text file: {str(e)}")
    finally:
        file.seek(0)
        
    cleaned = clean_extracted_text(text)
    if not cleaned:
        raise ValueError("The text file is empty.")
    return cleaned

def clean_extracted_text(text: str) -> str:
    """Normalize whitespace and remove non-printable characters."""
    if not text:
        return ""
    # Replace non-breaking spaces and tabs
    text = text.replace("\u00a0", " ").replace("\t", " ")
    # Replace excessive blank lines
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Remove control characters except newline and tab
    text = "".join(c for c in text if c == "\n" or (c >= " " and c <= "~") or ord(c) > 127)
    return text.strip()
