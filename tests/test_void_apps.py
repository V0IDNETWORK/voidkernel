"""Run with python3 -B tests/test_void_apps.py on the host or in the VOID root."""
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'userland/void_apps'))
import document


class ExtractionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'typed document.DOCX'

    def make_docx(self, xml):
        with zipfile.ZipFile(self.path, 'w', compression=zipfile.ZIP_DEFLATED) as doc:
            doc.writestr('word/document.xml', xml)
            doc.writestr('../never-extract', 'ignored')

    def test_multilingual_docx(self):
        ns = document.WORD_NS[1:-1]
        self.make_docx(f'<w:document xmlns:w="{ns}"><w:body><w:p><w:r><w:t>VOID</w:t>'
                       '<w:tab/><w:t>سلام</w:t></w:r></w:p><w:p><w:r><w:t>Next</w:t>'
                       '</w:r></w:p></w:body></w:document>')
        self.assertEqual(document.extract(self.path).decode(), 'VOID\tسلام\nNext')
        self.assertFalse((self.path.parent / 'never-extract').exists())

    def test_document_declaration_and_size_limits(self):
        self.make_docx('<!DOCTYPE xml><doc/>')
        with self.assertRaisesRegex(ValueError, 'declaration'):
            document.extract(self.path)
        self.make_docx(' ' * 120)
        with patch.object(document, 'TEXT_LIMIT', 16), self.assertRaisesRegex(ValueError, 'too large'):
            document.extract(self.path)

    def test_single_pdf_page_bounded_render(self):
        path = self.path.with_name('-fake ; file.pdf')
        path.touch()
        with patch.object(document.subprocess, 'run') as run:
            with self.assertRaises(ValueError):
                document.extract(path, 'preview', 0)
            run.assert_not_called()
            run.return_value.stdout = b'page'
            self.assertEqual(document.extract(path, 'preview', 4), b'page')
            self.assertEqual(run.call_args.args[0], ['/usr/bin/pdftoppm', '-f', '4', '-l', '4',
                                                    '-scale-to', '2048', '-singlefile', '-png', str(path)])
            self.assertNotIn('shell', run.call_args.kwargs)

    def test_ocr_is_optional_and_does_not_install_software(self):
        with patch.object(Path, 'is_file', return_value=False), patch.object(document.subprocess, 'run') as run:
            with self.assertRaisesRegex(ValueError, 'tesseract-data-eng'):
                document.recognize('file.jpg', 'fas')
            with self.assertRaisesRegex(ValueError, 'language'):
                document.recognize('file.jpg', '--config')
            run.assert_not_called()


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'needs the VOID desktop runtime')
class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ['QT_QPA_PLATFORM'] = 'offscreen'
        from desktop_support import application
        cls.app = application('VOID apps test')

    def test_camera_starts_off_and_clears_preview(self):
        from PySide6.QtGui import QImage
        from PySide6.QtMultimedia import QVideoFrame
        from vision import Camera
        camera = Camera()
        self.addCleanup(camera.close)
        camera.show()
        self.assertIsNone(camera.camera)
        self.assertFalse(camera.capture.isEnabled())
        frame = QVideoFrame(QImage(80, 60, QImage.Format.Format_RGB32))
        camera.observe(frame)
        self.assertFalse(camera.capture.isEnabled())
        from unittest.mock import Mock
        camera.camera = Mock()
        camera.frames, camera.since = 0, 0
        camera.video.videoSink().setVideoFrame(frame)
        self.app.processEvents()
        self.assertIn('80 × 60', camera.meter.text())
        self.assertTrue(camera.capture.isEnabled())
        with tempfile.TemporaryDirectory() as folder:
            name = str(Path(folder) / 'still.png')
            with patch('desktop_support.QFileDialog.getSaveFileName', return_value=(name, '')):
                camera.save_frame()
            self.assertEqual(QImage(name).size(), frame.size())
        camera.stop()
        self.assertFalse(camera.video.videoSink().videoFrame().isValid())
        self.assertFalse(camera.capture.isEnabled())

    @unittest.skipUnless(Path('/usr/bin/pdftotext').is_file(), 'needs Poppler')
    def test_local_pdf_render_extract_and_save(self):
        from PySide6.QtGui import QPainter, QPdfWriter
        from pdf_reader import Reader
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'test.pdf'
            pdf = QPdfWriter(str(path))
            painter = QPainter(pdf)
            painter.drawText(200, 500, 'VOID reader')
            painter.end()
            del pdf
            reader = Reader()
            self.addCleanup(reader.close)
            reader.show()
            reader.open_path(path)
            self.assertTrue(reader.worker.waitForFinished(10000))
            self.assertIn('VOID reader', reader.text.toPlainText(), reader.status.text())
            dest = path.with_suffix('.txt')
            with patch('desktop_support.QFileDialog.getSaveFileName', return_value=(str(dest), '')):
                reader.export()
            self.assertEqual(dest.read_text(), reader.text.toPlainText())
            reader.run('preview')
            self.assertTrue(reader.worker.waitForFinished(10000))
            self.assertEqual(reader.stack.currentIndex(), 1, reader.status.text())
            self.assertFalse(reader.image.pixmap().isNull())


if __name__ == '__main__':
    unittest.main()
