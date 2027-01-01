"""Local conversion contracts and optional FFmpeg / Qt integration checks."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'userland'))
import void_convert as convert


class ConvertTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.source = self.root/'sound $1 & 2.WAV'
        with wave.open(str(self.source), 'wb') as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(16000)
            audio.writeframes(bytes(8000))

    def test_local_single_file_inputs_only(self):
        for source in (Path('https://example.com/sample.mp4'), Path('song.mp3'), self.root/'missing.mov',
                       self.root/'playlist.m3u8', self.root/'folder.wav'):
            if source.suffix == '.m3u8':
                source.touch()
            if source.name == 'folder.wav':
                source.mkdir()
            with self.subTest(source=source), self.assertRaises(ValueError):
                convert.formats(source)
        args = convert.arguments(self.source, self.root/'sound.flac')
        self.assertEqual(args[args.index('-i')+1], str(self.source))
        self.assertEqual(args[args.index('-protocol_whitelist')+1], 'file')
        self.assertEqual(args[args.index('-f')+1], 'wav')
        self.assertIn('-n', args)
        self.assertNotIn('-y', args)
        for path, fmt in [(Path('relative.wav'), 'wav'), (self.root/'wrong.png', 'wav'), (self.root/'bad.png', 'png')]:
            with self.assertRaises(ValueError):
                convert.Conversion(self.source, path, fmt)

    def test_no_overwrite_even_during_publication(self):
        target = self.root/'output.wav'
        original = self.source.read_bytes()
        with self.assertRaises(FileExistsError):
            convert.Conversion(self.source, self.source, 'wav')
        job = convert.Conversion(self.source, target, 'wav')
        job.output.write_bytes(b'media')
        target.write_bytes(b'keep')
        with self.assertRaises(FileExistsError):
            job.finish(True)
        self.assertEqual(target.read_bytes(), b'keep')
        self.assertEqual(self.source.read_bytes(), original)
        self.assertFalse(job.output.parent.exists())

    def test_cancel_and_empty_output_leave_no_files(self):
        target = self.root/'output.wav'
        job = convert.Conversion(self.source, target, 'wav')
        job.output.write_bytes(b'partial')
        job.finish(False)
        self.assertFalse(job.output.parent.exists())
        self.assertFalse(target.exists())
        job = convert.Conversion(self.source, target, 'wav')
        job.output.touch()
        with self.assertRaises(OSError):
            job.finish(True)
        self.assertFalse(job.output.parent.exists())
        self.assertFalse(target.exists())

    @unittest.skipUnless(Path(convert.FFMPEG).is_file(), 'Requires local /usr/bin/ffmpeg')
    def test_ffmpeg_converts_all_output_presets(self):
        video = self.root/'clip.mp4'
        subprocess.run([convert.FFMPEG, '-loglevel', 'error', '-nostdin', '-n', '-f', 'lavfi', '-i',
                        'color=c=blue:s=32x24:d=0.25', '-i', str(self.source), '-c:v', 'libx264',
                        '-c:a', 'aac', str(video)], check=True, timeout=15)
        for ext in convert.formats(video):
            with self.subTest(ext=ext):
                target = self.root/('converted.' + ext)
                job = convert.Conversion(video, target, ext)
                result = subprocess.run([convert.FFMPEG, *job.arguments], timeout=15)
                job.finish(result.returncode == 0)
                self.assertEqual(result.returncode, 0)
                self.assertGreater(target.stat().st_size, 0)
        image = self.root/'converted.png'
        job = convert.Conversion(image, self.root/'from-image.jpg', 'jpg')
        subprocess.run([convert.FFMPEG, *job.arguments], timeout=15, check=True)
        job.finish(True)
        self.assertTrue(job.destination.read_bytes().startswith(b'\xff\xd8'))

    @unittest.skipUnless(importlib.util.find_spec('PySide6') and Path(convert.FFMPEG).is_file(),
                         'Requires the VOID Qt and FFmpeg environment')
    def test_qt_async_convert_and_cancel(self):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PySide6.QtWidgets import QApplication, QFileDialog
        app = QApplication.instance() or QApplication(['VOID Convert test'])
        window = convert.create_window()
        window.show()
        app.processEvents()
        with patch.object(QFileDialog, 'getOpenFileName', return_value=(str(self.source), '')):
            window.choose()
        window.format.setCurrentIndex(window.format.findData('flac'))
        for cancel in [True, False]:
            target = self.root/'output.flac'
            with patch.object(QFileDialog, 'getSaveFileName', return_value=(str(target), '')):
                window.start()
            self.assertFalse(window.convert.isEnabled())
            if cancel:
                window.cancel()
            window.worker.waitForFinished(10000)
            app.processEvents()
            self.assertIsNone(window.job)
            self.assertEqual(target.exists(), not cancel)
            self.assertTrue(window.convert.isEnabled())
        self.assertTrue(target.read_bytes().startswith(b'fLaC'))
        window.close()


if __name__ == '__main__':
    unittest.main()
