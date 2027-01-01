"""Shared native controls for user-initiated VOID desktop apps."""
from pathlib import Path

from PySide6.QtCore import QIODevice, QSaveFile, Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (QApplication, QFileDialog, QHBoxLayout, QLabel,
                               QPushButton, QVBoxLayout, QWidget)


def application(name):
    app = QApplication([name])
    app.setApplicationName(name)
    app.setStyle('Fusion')
    palette = QPalette()
    for role, color in {'Window': '#121212', 'WindowText': '#f5f7fa', 'Base': '#1c1c1e',
                        'Text': '#f5f7fa', 'Button': '#28282c', 'ButtonText': '#f5f7fa',
                        'Highlight': '#64ccff', 'HighlightedText': '#08141c',
                        'PlaceholderText': '#afb7c2'}.items():
        palette.setColor(getattr(QPalette.ColorRole, role), QColor(color))
    app.setPalette(palette)
    app.setStyleSheet('''
        QWidget { font-size: 14px; }
        QLabel#title { font-size: 23px; font-weight: 600; }
        QLabel#status { color: #bfccd5; }
        QPlainTextEdit { font-size: 16px; padding: 12px; border: 1px solid #414144; border-radius: 8px; }
        QPushButton, QComboBox, QSpinBox { padding: 7px 12px; border: 2px solid #444448;
            border-radius: 6px; background: #28282c; }
        QPushButton#primary:enabled { color: #08141c; background: #64ccff; border-color: #64ccff; }
        QPushButton:disabled, QComboBox:disabled, QSpinBox:disabled { color: #96969e; }
        QPushButton:enabled:hover, QComboBox:enabled:hover { border-color: #64ccff; }
        QPushButton#primary:enabled:hover { background: #91dbff; }
        QPushButton:focus, QPushButton#primary:enabled:focus, QComboBox:focus,
        QSpinBox:focus, QPlainTextEdit:focus { border-color: white; }
    ''')
    return app


class Window(QWidget):
    def __init__(self, title):
        super().__init__()
        self.setWindowTitle(title)
        self.resize(820, 540)
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(20, 18, 20, 16)
        self.body.setSpacing(14)
        self.top = QHBoxLayout()
        self.body.addLayout(self.top)
        heading = QLabel(title)
        heading.setObjectName('title')
        self.top.addWidget(heading)
        self.top.addStretch()
        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setObjectName('status')
        self.status.setWordWrap(True)
        self.body.addWidget(self.status)

    def action(self, label, callback, shortcut=None, primary=False):
        button = QPushButton(label)
        if shortcut:
            button.setShortcut(shortcut)
            button.setToolTip(shortcut)
        if primary:
            button.setObjectName('primary')
        button.clicked.connect(callback)
        self.top.addWidget(button)
        return button

    def save(self, title, suggested, file_filter, write):
        name, _ = QFileDialog.getSaveFileName(self, title, str(suggested), file_filter)
        if not name:
            return
        output = QSaveFile(name)
        if not output.open(QIODevice.OpenModeFlag.WriteOnly) or not write(output) or not output.commit():
            self.status.setText('Could not save this file. Check the location and free space.')
            return
        self.status.setText(f'Saved {Path(name).name}')
