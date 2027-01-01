"""Manual local camera preview adapted from simple_computer_vision. See NOTICE.md."""
from datetime import datetime
from pathlib import Path
import sys
from time import monotonic

from PySide6.QtCore import QEvent, Qt, QTimer, Slot
from PySide6.QtGui import QShortcut
from PySide6.QtMultimedia import QCamera, QMediaCaptureSession, QMediaDevices, QVideoFrame
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import QComboBox, QLabel, QStackedWidget

from desktop_support import Window, application


class Camera(Window):
    def __init__(self):
        super().__init__('VOID Camera')
        self.camera = None
        self.toggle = self.action('Start camera', self.switch, primary=True)
        self.capture = self.action('Save frame…', self.save_frame, 'Ctrl+S')
        self.capture.setEnabled(False)
        self.devices = QMediaDevices(self)
        self.selection = QComboBox()
        self.selection.setAccessibleName('Camera device')
        self.body.addWidget(self.selection)
        self.stack = QStackedWidget()
        self.body.addWidget(self.stack, 1)
        self.empty = QLabel('Camera off')
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty.setStyleSheet('background: #1c1c1e; color: #bfccd5; font-size: 21px; border-radius: 10px;')
        self.stack.addWidget(self.empty)
        self.video = QVideoWidget()
        self.stack.addWidget(self.video)
        self.session = QMediaCaptureSession(self)
        self.session.setVideoOutput(self.video)
        self.video.videoSink().videoFrameChanged.connect(self.observe)
        self.meter = QLabel()
        self.body.addWidget(self.meter)
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(lambda: self.stop('Camera did not respond. Check permissions and try again.'))
        self.escape = QShortcut(Qt.Key.Key_Escape, self)
        self.escape.activated.connect(self.stop)
        self.devices.videoInputsChanged.connect(self.refresh)
        self.refresh()

    def refresh(self):
        self.stop()
        self.inputs = self.devices.videoInputs()
        self.selection.clear()
        self.selection.addItems([device.description() for device in self.inputs])
        self.selection.setVisible(bool(self.inputs))
        self.toggle.setEnabled(bool(self.inputs))
        self.empty.setText('Camera off' if self.inputs else 'No camera detected')
        if not self.inputs:
            self.status.setText('Connect a camera and allow camera access for this desktop session.')

    def switch(self):
        if self.camera:
            self.stop()
            return
        if self.selection.currentIndex() < 0:
            return
        self.camera = QCamera(self.inputs[self.selection.currentIndex()], self)
        self.camera.errorOccurred.connect(self.error)
        self.selection.setEnabled(False)
        self.toggle.setText('Stop camera')
        self.status.setText('Starting camera…')
        self.since, self.frames = monotonic(), 0
        self.session.setCamera(self.camera)
        self.timeout.start(10000)
        self.camera.start()

    def error(self, code, reason):
        if self.sender() is self.camera:
            self.stop(reason or 'Could not access the camera.')

    @Slot(QVideoFrame)
    def observe(self, frame):
        if not self.camera or not frame.isValid():
            return
        if not self.capture.isEnabled():
            self.capture.setEnabled(True)
            self.stack.setCurrentWidget(self.video)
            self.status.setText('Camera on. Press Esc to stop the preview.')
        if self.timeout.remainingTime() < 5000:
            self.timeout.start(10000)
        self.frames += 1
        now = monotonic()
        if now - self.since >= 2:
            fps = self.frames / (now - self.since)
            self.meter.setText(f'{frame.width()} × {frame.height()}     {fps:.1f} fps')
            self.since, self.frames = now, 0

    def save_frame(self):
        if not self.camera:
            return
        frame = self.video.videoSink().videoFrame().toImage()
        if frame.isNull():
            self.status.setText('Frame unavailable. Wait for the preview and try again.')
            return
        name = datetime.now().strftime('VOID-%Y%m%d-%H%M%S.png')
        self.save('Save camera frame', Path.home() / name, 'PNG image (*.png)',
                  lambda output: frame.save(output, 'PNG'))

    def stop(self, message='Camera off. Frames stay in memory until you choose to save one.'):
        camera, self.camera = self.camera, None
        self.timeout.stop()
        if camera:
            camera.stop()
            self.session.setCamera(None)
            camera.deleteLater()
            self.video.videoSink().setVideoFrame(QVideoFrame())
        self.stack.setCurrentWidget(self.empty)
        self.selection.setEnabled(True)
        self.capture.setEnabled(False)
        self.toggle.setText('Start camera')
        self.status.setText(message)
        self.meter.clear()

    def changeEvent(self, event):
        if event.type() == QEvent.Type.WindowStateChange and self.isMinimized() and self.camera:
            self.stop()
        super().changeEvent(event)

    def closeEvent(self, event):
        self.stop()
        super().closeEvent(event)


if __name__ == '__main__':
    app = application('VOID Camera')
    window = Camera()
    window.show()
    sys.exit(app.exec())
