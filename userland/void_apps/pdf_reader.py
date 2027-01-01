"""VOID Reader. Local Qt adaptation of V0IDNETWORK/PDF-reader. See NOTICE.md."""
from pathlib import Path
import re
import sys

from PySide6.QtCore import QProcess, QTimer, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QComboBox, QFileDialog, QHBoxLayout, QLabel, QPlainTextEdit,
                               QPushButton, QScrollArea, QSpinBox, QStackedWidget)

from desktop_support import Window, application
from document import IMAGES


class Reader(Window):
    def __init__(self):
        super().__init__('VOID Reader')
        self.path = None
        self.worker = QProcess(self)
        self.worker.finished.connect(self.finish)
        self.worker.errorOccurred.connect(self.failed)
        self.open_button = self.action('Open…', self.choose, 'Ctrl+O', primary=True)
        self.save_button = self.action('Save text…', self.export, 'Ctrl+S')
        self.save_button.setEnabled(False)
        self.status.setText('Open a PDF, Word document or image to read its text locally.')
        self.stack = QStackedWidget()
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setPlaceholderText('Extracted text appears here. You can select and copy any part of it.')
        self.text.setAccessibleName('Extracted document text')
        self.stack.addWidget(self.text)
        self.image = QLabel()
        self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image.setAccessibleName('PDF page preview')
        scroll = QScrollArea()
        scroll.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        scroll.setWidget(self.image)
        self.stack.addWidget(scroll)
        self.body.addWidget(self.stack, 1)
        bar = QHBoxLayout()
        self.body.addLayout(bar)
        self.read = QPushButton('Full text')
        self.read.clicked.connect(lambda: self.run('text'))
        self.page = QSpinBox()
        self.page.setRange(1, 100000)
        self.page.setPrefix('Page ')
        self.page.setAccessibleName('PDF page number')
        self.preview = QPushButton('Preview')
        self.preview.clicked.connect(lambda: self.run('preview'))
        self.language = QComboBox()
        self.language.setAccessibleName('OCR language')
        codes = {p.stem for p in Path('/usr/share/tessdata').glob('*.traineddata')
                 if re.fullmatch('[a-z]{3}(?:_[a-zA-Z]+)?', p.stem) and p.stem != 'osd'}
        for code in sorted(codes or {'eng'}, key=lambda code: (code != 'eng', code)):
            label = {'eng': 'English', 'fas': 'فارسی', 'ara': 'العربية'}.get(code, code)
            self.language.addItem(label, code)
        self.ocr = QPushButton('Scan text')
        self.ocr.clicked.connect(lambda: self.run('ocr'))
        self.stop = QPushButton('Cancel')
        self.stop.setShortcut('Esc')
        self.stop.clicked.connect(self.worker.terminate)
        for item in (self.read, self.page, self.preview, self.language, self.ocr, self.stop):
            bar.addWidget(item)
        self.update_actions(False)

    def update_actions(self, busy):
        suffix = self.path.suffix.lower() if self.path else ''
        self.open_button.setEnabled(not busy)
        self.save_button.setEnabled(not busy and not self.text.document().isEmpty())
        self.stop.setVisible(busy)
        self.page.setVisible(suffix == '.pdf')
        self.page.setEnabled(not busy)
        self.preview.setVisible(not busy and suffix == '.pdf')
        self.read.setVisible(not busy and suffix == '.pdf')
        for widget in (self.ocr, self.language):
            widget.setVisible(not busy and suffix in IMAGES | {'.pdf'})

    def choose(self):
        name, _ = QFileDialog.getOpenFileName(self, 'Read document', '',
                                              'Documents (*.pdf *.docx *.png *.jpg *.jpeg *.bmp)')
        if name:
            self.open_path(name)

    def open_path(self, name):
        self.path = Path(name).absolute()
        self.page.setValue(1)
        self.run('ocr' if self.path.suffix.lower() in IMAGES else 'text')

    def run(self, mode):
        self.mode = mode
        self.status.setText(f'Reading {self.path.name}…')
        self.text.clear()
        self.image.clear()
        self.stack.setCurrentIndex(0)
        self.update_actions(True)
        self.worker.start(sys.executable, ['-I', '-B', str(Path(__file__).with_name('document.py')),
                                           str(self.path), mode, str(self.page.value()),
                                           self.language.currentData()])

    def failed(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.status.setText('The document worker could not start.')
            self.update_actions(False)

    def finish(self, code, state):
        message = bytes(self.worker.readAllStandardError()).decode(errors='replace')
        output = bytes(self.worker.readAllStandardOutput())
        if code or state == QProcess.ExitStatus.CrashExit:
            self.status.setText(message.strip()[:240] or 'Could not read this document.')
        elif self.mode == 'preview':
            page = QPixmap()
            if page.loadFromData(output, 'PNG'):
                width = max(280, self.stack.width() - 36)
                self.image.setPixmap(page.scaledToWidth(width, Qt.TransformationMode.SmoothTransformation))
                self.image.adjustSize()
                self.stack.setCurrentIndex(1)
                self.status.setText(f'{self.path.name}    /    Page {self.page.value()}')
            else:
                self.status.setText('Page unavailable. Check the page number.')
        else:
            content = output.decode('utf-8', errors='replace')
            self.text.setPlainText(content)
            self.status.setText(f'{self.path.name}    /    {len(content):,} characters')
        self.update_actions(False)

    def export(self):
        data = self.text.toPlainText().encode('utf-8')
        self.save('Save extracted text', self.path.with_suffix('.txt'), 'Plain text (*.txt)',
                  lambda output: output.write(data) == len(data))

    def closeEvent(self, event):
        if self.worker.state() != QProcess.ProcessState.NotRunning:
            self.worker.terminate()
            if not self.worker.waitForFinished(1500):
                self.worker.kill()
                self.worker.waitForFinished(1000)
        super().closeEvent(event)


if __name__ == '__main__':
    app = application('VOID Reader')
    window = Reader()
    window.show()
    if len(sys.argv) == 2:
        QTimer.singleShot(0, lambda: window.open_path(sys.argv[1]))
    sys.exit(app.exec())
