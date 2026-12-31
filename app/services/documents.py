"""Takes the text out of a resume or job description that somebody uploads. The file is read
in memory and never stored."""
import io
import re
import zipfile
from xml.etree import ElementTree

MOST_BYTES = 5 * 1024 * 1024
MOST_PAGES = 15
_WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


class Unreadable(ValueError):
    """With a message for the person who uploaded it."""


def text_of(data: bytes) -> str:
    """The kind of file is recognised by what is in it; a name can say anything."""
    if len(data) > MOST_BYTES:
        raise Unreadable("That file is over 5 MB. Try a smaller one, or paste the text.")
    try:
        if data[:1024].lstrip().startswith(b"%PDF"):
            text = _pdf(data)
        elif data.startswith(b"PK"):
            text = _docx(data)
        elif b"\0" in data[:4096]:
            raise Unreadable("Only PDF, Word (.docx) and text files can be read.")
        else:
            text = _plain(data)
    except Unreadable:
        raise
    except Exception:
        raise Unreadable("This file couldn't be opened. Try another one, or paste the text.")
    text = _tidy(text)
    if len(text.split()) < 5:
        raise Unreadable("There is no text in this file. If it is a scan or a picture, paste the text instead.")
    return text


def _plain(data: bytes) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="ignore")


def _pdf(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    if reader.is_encrypted and not reader.decrypt(""):
        raise Unreadable("This PDF is locked with a password. Upload one without, or paste the text.")
    return "\n".join(reader.pages[i].extract_text() or "" for i in range(min(len(reader.pages), MOST_PAGES)))


def _docx(data: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        if "word/document.xml" not in z.namelist():
            raise Unreadable("Only PDF, Word (.docx) and text files can be read.")
        with z.open("word/document.xml") as f:
            xml = f.read(MOST_BYTES * 2 + 1)        # a small file can unpack to a huge one
    if len(xml) > MOST_BYTES * 2 or b"<!DOCTYPE" in xml[:2048] or b"<!ENTITY" in xml:
        raise Unreadable("This file couldn't be opened. Try another one, or paste the text.")
    lines = []
    for paragraph in ElementTree.fromstring(xml).iter(f"{_WORD}p"):
        parts = []
        for node in paragraph.iter():
            if node.tag == f"{_WORD}t":
                parts.append(node.text or "")
            elif node.tag in (f"{_WORD}tab", f"{_WORD}br"):
                parts.append(" ")
        lines.append("".join(parts))
    return "\n".join(lines)


def _tidy(text: str) -> str:
    text = "".join(c for c in text.replace("\r\n", "\n").replace("\r", "\n") if c in "\n\t" or c.isprintable())
    text = re.sub(r"[ \t\u00a0]+", " ", text)
    return re.sub(r"\n\s*\n\s*(\n\s*)+", "\n\n", text).strip()
