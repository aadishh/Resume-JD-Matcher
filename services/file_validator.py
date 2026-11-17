import os
import re
try:
    from werkzeug.utils import secure_filename
except ImportError:
    def secure_filename(filename: str) -> str:
        filename = re.sub(r"[/\\?%*:|\"<>\x7F\x00-\x1F]", "", filename)
        return filename.strip(" .")
from config import Config

def validate_uploaded_file(file):
    """
    Validate uploaded file size, extension, and binary magic bytes.
    Returns: (is_valid: bool, error_message: str or None, sanitized_name: str, file_ext: str)
    """
    if not file or not file.filename:
        return False, "No file provided or file has no name.", "", ""
    
    raw_filename = secure_filename(file.filename)
    if not raw_filename:
        return False, "Invalid filename provided.", "", ""
        
    parts = raw_filename.rsplit(".", 1)
    if len(parts) < 2:
        return False, "File must have a valid extension (.pdf, .docx, .txt).", "", ""
        
    ext = parts[1].lower()
    if ext not in Config.ALLOWED_EXTENSIONS:
        return False, f"Unsupported format '.{ext}'. Allowed formats: PDF, DOCX, TXT.", "", ""
        
    # Read first 512 bytes for magic byte verification
    file.seek(0, os.SEEK_END)
    file_size = file.tell()
    file.seek(0)
    
    if file_size == 0:
        return False, "The uploaded file is empty (0 bytes).", "", ""
        
    if file_size > Config.MAX_CONTENT_LENGTH:
        return False, f"File size exceeds 16MB limit ({file_size / (1024*1024):.1f}MB).", "", ""
        
    header = file.read(512)
    file.seek(0)
    
    # Verify magic signatures
    if ext == "pdf":
        if not header.startswith(b"%PDF-"):
            return False, "File has a .pdf extension but is not a valid PDF document.", "", ""
    elif ext == "docx":
        # Microsoft Office OOXML files are Zip archives starting with PK\x03\x04
        if not header.startswith(b"PK\x03\x04"):
            return False, "File has a .docx extension but is not a valid Word document.", "", ""
    elif ext == "txt":
        try:
            sample = header.decode("utf-8")
            # Check for excessive binary null bytes which indicate non-text files
            if "\x00" in sample:
                return False, "Text file appears to contain binary content.", "", ""
        except UnicodeDecodeError:
            try:
                header.decode("latin-1")
            except Exception:
                return False, "Text file could not be decoded as text.", "", ""
                
    return True, None, raw_filename, ext
