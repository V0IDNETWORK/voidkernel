"""Bounded local extraction worker for the PDF-reader port. See NOTICE.md."""
import io
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET


IMAGES = {'.bmp', '.jpg', '.jpeg', '.png'}
TEXT_LIMIT = 2 * 1024 * 1024
WORD_NS = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


def word_text(path):
    # Read only the document stream. Never extract the archive or resolve relationships.
    with zipfile.ZipFile(path) as package:
        xml = package.getinfo('word/document.xml')
        if xml.file_size > TEXT_LIMIT * 4:
            raise ValueError('The document is too large. Try a shorter excerpt.')
        data = package.read(xml).decode('utf-8-sig')
    if '<!DOCTYPE' in data or '\x00' in data:
        raise ValueError('Unsupported document encoding or XML declaration.')
    root = ET.fromstring(data)
    paragraphs = []
    for paragraph in root.iter(WORD_NS + 'p'):
        line = []
        for part in paragraph.iter():
            if part.tag == WORD_NS + 't':
                line.append(part.text or '')
            elif part.tag == WORD_NS + 'tab':
                line.append('\t')
            elif part.tag == WORD_NS + 'br':
                line.append('\n')
        paragraphs.append(''.join(line))
    return '\n'.join(paragraphs)


def pdf_page(path, page):
    if not 1 <= page <= 100000:
        raise ValueError('Choose a valid page number.')
    return subprocess.run(['/usr/bin/pdftoppm', '-f', str(page), '-l', str(page),
                           '-scale-to', '2048', '-singlefile', '-png', str(path)],
                          timeout=25, check=True, capture_output=True).stdout


def recognize(source, language):
    if not re.fullmatch('[a-z]{3}(?:_[a-zA-Z]+)?', language):
        raise ValueError('Select an installed OCR language.')
    if not Path('/usr/bin/tesseract').is_file():
        raise ValueError('Install tesseract and language data such as tesseract-data-eng for OCR.')
    # Decode accepted raster formats only. Tesseract also accepts lists of file
    # paths, so never hand it untrusted input without normalizing it first.
    from PIL import Image, ImageOps
    with Image.open(source, formats=['JPEG', 'PNG', 'BMP']) as image:
        if image.width * image.height > 24000000:
            raise ValueError('Resize the image to 24 megapixels or less.')
        image.thumbnail((3200, 3200))
        out = io.BytesIO()
        gray = ImageOps.exif_transpose(image).convert('L')
        ImageOps.autocontrast(gray).save(out, format='PNG')
    return subprocess.run(['/usr/bin/tesseract', 'stdin', 'stdout', '-l', language],
                          input=out.getvalue(), check=True, timeout=45, capture_output=True).stdout


def extract(path, mode='text', page=1, language='eng'):
    path = Path(path).resolve(strict=True)
    if not path.is_file() or path.stat().st_size > 128 * 1024 * 1024:
        raise ValueError('Choose a regular file up to 128 MiB.')
    suffix = path.suffix.lower()
    if suffix == '.docx' and mode == 'text':
        data = word_text(path).encode('utf-8')
    elif suffix == '.pdf' and mode == 'text':
        data = subprocess.run(['/usr/bin/pdftotext', '-enc', 'UTF-8', '-nopgbrk', str(path), '-'],
                              timeout=30, check=True, capture_output=True).stdout
    elif suffix == '.pdf' and mode == 'preview':
        return pdf_page(path, page)
    elif mode == 'ocr' and suffix in IMAGES | {'.pdf'}:
        source = io.BytesIO(pdf_page(path, page)) if suffix == '.pdf' else path
        data = recognize(source, language)
    else:
        raise ValueError('Choose a PDF, DOCX or supported image.')
    if len(data) > TEXT_LIMIT:
        raise ValueError('Text exceeds 2 MiB. Try a shorter excerpt.')
    if not data.strip():
        hint = ' Use Preview or scan an individual page.' if suffix == '.pdf' else ''
        raise ValueError('No text found.' + hint)
    return data


if __name__ == '__main__':
    import resource
    import signal
    # Unwind subprocess.run so it also stops the active renderer on cancellation.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit('Cancelled.'))
    # Apply process limits only to the worker and its local renderer or OCR child.
    resource.setrlimit(resource.RLIMIT_AS, (512 << 20, 512 << 20))
    resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
    try:
        sys.stdout.buffer.write(extract(sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]))
    except (UnicodeError, ET.ParseError, OSError, KeyError, zipfile.BadZipFile, RuntimeError):
        sys.exit('Cannot read this file. Check its format and permissions.')
    except subprocess.TimeoutExpired:
        sys.exit('Processing took too long. Try a smaller file.')
    except subprocess.CalledProcessError:
        sys.exit('Check that the file is unlocked, the page exists and any OCR language is installed.')
    except ValueError as exc:
        sys.exit(str(exc))
