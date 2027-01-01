#!/usr/bin/env python3
"""VOID Convert. Convert one local media file without replacing the original."""
import os
from pathlib import Path
import sys
import tempfile


FFMPEG = '/usr/bin/ffmpeg'
# Specify the input demuxer explicitly. A renamed playlist must not select a
# network or multi-file input handler through automatic format detection.
DEMUXERS = {
    'png': 'png_pipe', 'jpg': 'jpeg_pipe', 'jpeg': 'jpeg_pipe', 'webp': 'webp_pipe', 'bmp': 'bmp_pipe',
    'wav': 'wav', 'mp3': 'mp3', 'flac': 'flac', 'ogg': 'ogg', 'opus': 'ogg', 'm4a': 'mov', 'aac': 'aac',
    'mp4': 'mov', 'mov': 'mov', 'mkv': 'matroska', 'webm': 'matroska', 'avi': 'avi',
}
IMAGES = {'png': ['-c:v', 'png'], 'jpg': ['-c:v', 'mjpeg', '-q:v', '2'], 'webp': ['-c:v', 'libwebp']}
AUDIO = {'mp3': ['-c:a', 'libmp3lame', '-q:a', '2'], 'wav': ['-c:a', 'pcm_s16le'], 'flac': ['-c:a', 'flac']}
VIDEO = {'mp4': ['-c:v', 'libx264', '-preset', 'veryfast', '-c:a', 'aac', '-movflags', '+faststart'],
         'webm': ['-c:v', 'libvpx-vp9', '-cpu-used', '4', '-c:a', 'libopus']}


def extension(path):
    return path.suffix.lower().lstrip('.')


def formats(source):
    ext = extension(source)
    if not source.is_absolute() or ext not in DEMUXERS or not source.is_file():
        raise ValueError('Choose a supported local image, audio or video file.')
    if ext in ('mp4', 'mov', 'mkv', 'webm', 'avi'):
        return [*VIDEO, *AUDIO, *IMAGES]
    if DEMUXERS[ext].endswith('_pipe'):
        return list(IMAGES)
    return list(AUDIO)


def arguments(source, output):
    ext = extension(output)
    if ext not in formats(source):
        raise ValueError('Choose an output format supported by this file type.')
    if ext in IMAGES:
        options = ['-map', '0:v:0', '-frames:v', '1', *IMAGES[ext], '-f', 'image2', '-update', '1']
    elif ext in AUDIO:
        options = ['-map', '0:a:0', *AUDIO[ext]]
    else:
        options = ['-map', '0:v:0', '-map', '0:a:0?', '-pix_fmt', 'yuv420p',
                   '-vf', 'pad=ceil(iw/2)*2:ceil(ih/2)*2', *VIDEO[ext]]
    return ['-nostdin', '-hide_banner', '-loglevel', 'error', '-n', '-filter_threads', '1',
            '-threads', '2', '-protocol_whitelist', 'file', '-f', DEMUXERS[extension(source)],
            '-i', str(source), '-map_metadata', '-1', '-map_chapters', '-1', *options, '-threads', '2', str(output)]


class Conversion:
    """Encode privately on the destination filesystem, then publish without replacement."""
    def __init__(self, source, destination, output_format):
        if not destination.is_absolute() or extension(destination) != output_format or output_format not in formats(source):
            raise ValueError('Choose a local destination with the selected extension.')
        if os.path.lexists(destination):
            raise FileExistsError('This name is taken. Choose a new filename.')
        self.destination = destination
        self.directory = tempfile.TemporaryDirectory(prefix='.void-convert-', dir=destination.parent)
        self.output = Path(self.directory.name) / ('result.' + output_format)
        self.arguments = arguments(source, self.output)

    def finish(self, success):
        try:
            if success:
                if self.output.is_symlink() or not self.output.is_file() or self.output.stat().st_size == 0:
                    raise OSError('No media was produced. Check the source and selected format.')
                # Atomic create-if-absent, including if a file appeared during conversion.
                os.link(self.output, self.destination)
        finally:
            self.directory.cleanup()


def create_window():
    from PySide6.QtCore import QProcess, Qt
    from PySide6.QtWidgets import (QComboBox, QFileDialog, QHBoxLayout, QLabel, QPushButton,
                                    QVBoxLayout, QWidget)

    class Converter(QWidget):
        def __init__(self):
            super().__init__()
            self.setWindowTitle('VOID Convert')
            self.resize(600, 330)
            self.setStyleSheet('''
                QWidget { background: #121212; color: #f5f7fa; font: 14px "Noto Sans"; }
                QLabel#title { font-size: 25px; font-weight: 600; }
                QLabel#status, QLabel#hint { color: #b2bcc8; }
                QPushButton, QComboBox { padding: 8px 15px; background: #1d1f22;
                    border: 2px solid #58626a; border-radius: 6px; }
                QPushButton:enabled:hover, QComboBox:enabled:hover { border-color: #64ccff; }
                QPushButton#convert:enabled { background: #64ccff; color: #071821; border-color: #64ccff; }
                QComboBox QAbstractItemView { background: #1d1f22;
                    selection-background-color: #64ccff; selection-color: #071821; }
                QPushButton:disabled, QComboBox:disabled { color: #a6afb9; border-color: #343b42; }
                QPushButton:focus, QPushButton#convert:enabled:focus, QComboBox:focus { border-color: white; }
            ''')
            self.source = self.job = None
            self.cancelled = self.closing = False
            self.worker = QProcess(self)
            self.worker.finished.connect(self.finished)
            self.worker.errorOccurred.connect(self.process_error)
            self.worker.setStandardErrorFile(QProcess.nullDevice())
            self.worker.setStandardOutputFile(QProcess.nullDevice())
            body = QVBoxLayout(self)
            body.setContentsMargins(24, 20, 24, 20)
            body.setSpacing(14)
            title = QLabel('VOID Convert')
            title.setObjectName('title')
            body.addWidget(title)
            hint = QLabel('Convert images, audio and video locally. Your original file stays intact.')
            hint.setWordWrap(True)
            hint.setObjectName('hint')
            body.addWidget(hint)
            files = QHBoxLayout()
            self.open_button = QPushButton('&Choose file…')
            self.open_button.clicked.connect(self.choose)
            files.addWidget(self.open_button)
            self.filename = QLabel('No file selected')
            self.filename.setTextFormat(Qt.TextFormat.PlainText)
            self.filename.setWordWrap(True)
            files.addWidget(self.filename, 1)
            body.addLayout(files)
            row = QHBoxLayout()
            label = QLabel('Output &format')
            row.addWidget(label)
            self.format = QComboBox()
            label.setBuddy(self.format)
            row.addWidget(self.format, 1)
            body.addLayout(row)
            self.status = QLabel('Choose a file to see available formats.')
            self.status.setTextFormat(Qt.TextFormat.PlainText)
            self.status.setObjectName('status')
            self.status.setWordWrap(True)
            body.addWidget(self.status, 1)
            actions = QHBoxLayout()
            actions.addStretch()
            self.cancel_button = QPushButton('Cancel')
            self.cancel_button.setShortcut('Escape')
            self.cancel_button.clicked.connect(self.cancel)
            self.convert = QPushButton('Con&vert as…')
            self.convert.setObjectName('convert')
            self.convert.clicked.connect(self.start)
            actions.addWidget(self.cancel_button)
            actions.addWidget(self.convert)
            body.addLayout(actions)
            self.update_controls()

        def update_controls(self):
            idle = self.job is None
            self.open_button.setEnabled(idle)
            self.format.setEnabled(idle and self.source is not None)
            self.convert.setEnabled(self.format.isEnabled())
            self.cancel_button.setEnabled(not idle and not self.cancelled)

        def choose(self):
            patterns = ' '.join('*.' + suffix for suffix in DEMUXERS)
            name, _ = QFileDialog.getOpenFileName(self, 'Choose local media', '', f'Media ({patterns});;All files (*)')
            if not name:
                return
            path = Path(name)
            try:
                choices = formats(path)
            except (OSError, ValueError) as error:
                self.status.setText(str(error))
                return
            self.source = path
            self.filename.setText(path.name)
            self.format.clear()
            for ext in choices:
                text = ext.upper()
                if 'mp4' in choices and ext in IMAGES:
                    text += '  ·  First frame'
                elif 'mp4' in choices and ext in AUDIO:
                    text += '  ·  Audio only'
                self.format.addItem(text, ext)
            self.status.setText('Select a format, then choose a new filename.')
            self.update_controls()

        def start(self):
            ext = self.format.currentData()
            proposed = self.source.with_name(self.source.stem + '-converted.' + ext)
            name, _ = QFileDialog.getSaveFileName(self, 'Save a new file', str(proposed),
                f'{ext.upper()} (*.{ext})', options=QFileDialog.Option.DontConfirmOverwrite)
            if not name:
                return
            destination = Path(name)
            if not destination.suffix:
                destination = destination.with_suffix('.' + ext)
            try:
                self.job = Conversion(self.source, destination, ext)
            except (OSError, ValueError) as error:
                self.status.setText(str(error))
                return
            self.cancelled = False
            self.update_controls()
            self.status.setText(f'Converting to {ext.upper()}… Press Escape to cancel.')
            self.worker.start(FFMPEG, self.job.arguments)

        def process_error(self, error):
            if error == QProcess.ProcessError.FailedToStart:
                self.finished(-1, QProcess.ExitStatus.CrashExit)

        def finished(self, code, status):
            if self.job is None:
                return
            job, self.job = self.job, None
            success = not self.cancelled and code == 0 and status == QProcess.ExitStatus.NormalExit
            try:
                job.finish(success)
                if success:
                    message = f'Saved {job.destination}'
                elif self.cancelled:
                    message = 'Conversion cancelled.'
                elif code == -1:
                    message = 'Could not start FFmpeg. Check that it is installed.'
                else:
                    message = 'Conversion failed. Check the input, selected format and free space.'
            except FileExistsError:
                message = 'Another file now uses this name. Choose a new filename.'
            except OSError as error:
                message = f'Could not save the file. {error}'
            self.status.setText(message)
            self.update_controls()
            if self.closing:
                self.close()

        def cancel(self):
            if self.job is not None:
                self.cancelled = True
                self.update_controls()
                self.worker.kill()

        def closeEvent(self, event):
            if self.job is None:
                event.accept()
            else:
                event.ignore()
                self.closing = True
                self.cancel()

    return Converter()


if __name__ == '__main__':
    from PySide6.QtWidgets import QApplication
    app = QApplication(['VOID Convert'])
    app.setStyle('Fusion')
    window = create_window()
    window.show()
    sys.exit(app.exec())
