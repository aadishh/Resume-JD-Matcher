import unittest
from io import BytesIO
from utils.parser import clean_extracted_text, parse_txt, parse_resume_file
from services.file_validator import validate_uploaded_file

class DummyFile:
    def __init__(self, filename, content=b""):
        self.filename = filename
        self._content = content
        self._pos = 0

    def read(self, n=-1):
        if n == -1:
            res = self._content[self._pos:]
            self._pos = len(self._content)
            return res
        res = self._content[self._pos:self._pos + n]
        self._pos += len(res)
        return res

    def seek(self, pos, whence=0):
        if whence == 0:
            self._pos = pos
        elif whence == 2:
            self._pos = len(self._content)
        return self._pos

    def tell(self):
        return self._pos

class TestParser(unittest.TestCase):
    def test_clean_extracted_text(self):
        dirty = "Software\u00a0Engineer\n\n\n\nPython\tDeveloper"
        clean = clean_extracted_text(dirty)
        self.assertIn("Software Engineer", clean)
        self.assertIn("Python Developer", clean)
        self.assertNotIn("\u00a0", clean)
        self.assertNotIn("\n\n\n\n", clean)

    def test_parse_txt_file(self):
        content = b"John Doe\nSoftware Engineer with 5 years experience in Python and Flask."
        f = DummyFile("resume.txt", content)
        text = parse_txt(f)
        self.assertIn("John Doe", text)
        self.assertIn("Python", text)

    def test_empty_txt_raises_error(self):
        f = DummyFile("empty.txt", b"   ")
        with self.assertRaises(ValueError):
            parse_txt(f)

    def test_unsupported_file_extension(self):
        f = DummyFile("image.png", b"PNG binary content")
        with self.assertRaises(ValueError):
            parse_resume_file(f)

    def test_file_validator_magic_bytes(self):
        # Valid text file
        valid_txt = DummyFile("notes.txt", b"Hello world text document.")
        is_val, err, _, ext = validate_uploaded_file(valid_txt)
        self.assertTrue(is_val)
        self.assertEqual(ext, "txt")

        # Fake PDF (extension says .pdf but header does not start with %PDF-)
        fake_pdf = DummyFile("fake.pdf", b"Not a real pdf stream")
        is_val, err, _, _ = validate_uploaded_file(fake_pdf)
        self.assertFalse(is_val)
        self.assertIn("not a valid PDF", err)

        # Empty file
        empty_file = DummyFile("empty.pdf", b"")
        is_val, err, _, _ = validate_uploaded_file(empty_file)
        self.assertFalse(is_val)
        self.assertIn("empty", err)

if __name__ == "__main__":
    unittest.main()
