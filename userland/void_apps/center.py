"""On-demand VOID Software Center; native changes use the existing VPK engine."""
import json
import codecs
import os
from pathlib import Path
import sys

from PySide6.QtCore import QProcess, QProcessEnvironment, QTimer, Qt
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QSplitter,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)
from desktop_support import Window, application
import center_backend as backend


class Center(Window):
    def __init__(self, autoload=True):
        super().__init__('VOID Software Center')
        self.resize(1100, 760)
        self.packages = []
        self.collections = {}
        self.busy = False
        self.changing = False
        self.commit_approved = False
        self.awaiting_confirmation = False
        self.buffer = ''
        self.answered_offset = 0
        self.decoder = codecs.getincrementaldecoder('utf-8')(errors='replace')
        self.result_action = None
        self.refresh = self.action('Refresh catalog', self.load_catalog)
        self.repositories = self.action('Repository trust', lambda: self.read('repositories'))
        self.updates = self.action('Check updates', lambda: self.read('updates'))
        self.upgrade = self.action('Full system upgrade', lambda: self.change('upgrade'))
        filters = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText('Search native packages by name or repository')
        self.search.setAccessibleName('Search applications')
        self.category = QComboBox()
        self.category.addItems(['All native packages', 'Installed', 'Collections'])
        self.category.setAccessibleName('Catalog category')
        filters.addWidget(self.search, 1)
        filters.addWidget(self.category)
        self.body.addLayout(filters)
        split = QSplitter()
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(['Package / collection', 'Source', 'Available', 'Installed'])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setAccessibleName('Native software catalog')
        self.table.horizontalHeader().setStretchLastSection(True)
        split.addWidget(self.table)
        panel = QWidget()
        layout = QVBoxLayout(panel)
        notice = QLabel('Native packages run without a sandbox. Source metadata is not an audit or safety rating. '
                        'Repository changes remain CLI-only. No external source is added by this application.')
        notice.setWordWrap(True)
        layout.addWidget(notice)
        self.details = QPlainTextEdit(readOnly=True)
        self.details.setAccessibleName('Package details and provenance')
        layout.addWidget(self.details, 1)
        actions = QHBoxLayout()
        self.info = QPushButton('Details')
        self.install = QPushButton('Install')
        self.remove = QPushButton('Remove')
        self.install.setObjectName('primary')
        for button in (self.info, self.install, self.remove):
            actions.addWidget(button)
        layout.addLayout(actions)
        split.addWidget(panel)
        split.setSizes([540, 480])
        self.body.addWidget(split, 1)
        self.progress = QProgressBar()
        self.progress.setAccessibleName('Backend operation in progress; no percentage estimate')
        self.progress.hide()
        self.body.addWidget(self.progress)
        self.log = QPlainTextEdit(readOnly=True)
        self.log.document().setMaximumBlockCount(1500)
        self.log.setMaximumHeight(200)
        self.log.setAccessibleName('Live transaction output')
        self.body.addWidget(self.log)
        review = QHBoxLayout()
        self.approve = QPushButton('Approve displayed package transaction')
        self.decline = QPushButton('Cancel at confirmation')
        review.addWidget(self.approve)
        review.addWidget(self.decline)
        self.body.addLayout(review)
        self.worker = QProcess(self)
        self.worker.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.worker.readyReadStandardOutput.connect(self.output)
        self.worker.finished.connect(self.finished)
        self.worker.errorOccurred.connect(self.failed_start)
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(self.read_timeout)
        self.search.textChanged.connect(self.filter_catalog)
        self.category.currentIndexChanged.connect(self.filter_catalog)
        self.info.clicked.connect(self.show_details)
        self.install.clicked.connect(lambda: self.change('install'))
        self.remove.clicked.connect(lambda: self.change('remove'))
        self.approve.clicked.connect(lambda: self.answer(True))
        self.decline.clicked.connect(lambda: self.answer(False))
        self.status.setText('Native Pacman catalog / VPK transactions. No background package service.')
        self.set_busy(False)
        if autoload:
            QTimer.singleShot(0, self.load_catalog)

    def set_busy(self, busy):
        self.busy = busy
        for control in (self.refresh, self.repositories, self.updates, self.upgrade,
                        self.info, self.install, self.remove, self.search, self.category):
            control.setEnabled(not busy)
        self.approve.setEnabled(busy and self.awaiting_confirmation)
        self.decline.setEnabled(busy and self.changing and (not self.commit_approved or self.awaiting_confirmation))
        self.decline.setText('Cancel at confirmation' if self.awaiting_confirmation else 'Cancel preparation')
        self.progress.setVisible(busy)
        self.progress.setRange(0, 0 if busy else 1)

    def load_catalog(self):
        self.read('catalog')

    def start(self, command, changing=False, action=None):
        if self.busy:
            return
        self.changing = changing
        self.commit_approved = False
        self.result_action = action
        self.buffer = ''
        self.answered_offset = 0
        self.decoder.reset()
        self.awaiting_confirmation = False
        self.log.clear()
        self.set_busy(True)
        environment = QProcessEnvironment.systemEnvironment()
        for name in ('LD_LIBRARY_PATH', 'LD_PRELOAD', 'PYTHONHOME', 'PYTHONPATH'):
            environment.remove(name)
        environment.insert('LC_ALL', 'C')
        environment.insert('PATH', '/usr/bin:/bin')
        self.worker.setProcessEnvironment(environment)
        self.status.setText('Authenticating / preparing transaction. Read all backend output.' if changing
                            else 'Reading local package metadata...')
        self.worker.start(command[0], command[1:])
        if not changing:
            self.timeout.start(65000)

    def read(self, action, name=None):
        command = ['/usr/bin/python3', '-I', '-B', str(Path(backend.__file__).resolve()), 'read', action]
        if name is not None:
            command.append(name)
        self.start(command, action=action)

    def filter_catalog(self):
        query = self.search.text().casefold()
        collection_mode = self.category.currentIndex() == 2
        entries = ([dict(name=name, repository='VOID collection definition', version='', installed='',
                         title=value['title']) for name, value in self.collections.items()]
                   if collection_mode else self.packages)
        entries = [entry for entry in entries if
            (self.category.currentIndex() != 1 or entry['installed']) and
            query in (entry['name']+' '+(entry['repository'] or '')+' '+entry.get('title', '')).casefold()]
        self.table.setRowCount(len(entries))
        for row, entry in enumerate(entries):
            for column, value in enumerate((entry['name'], entry['repository'] or 'Local / origin unknown',
                                            entry['version'] or '-', entry['installed'] or '-')):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, entry['name'])
                    item.setToolTip(entry.get('title', entry['name']))
                self.table.setItem(row, column, item)
        self.table.resizeColumnToContents(0)

    def selection(self):
        row = self.table.currentRow()
        if row < 0:
            raise ValueError('Select a package or collection first.')
        return self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)

    def show_details(self):
        try:
            self.read('collection' if self.category.currentIndex() == 2 else 'details', self.selection())
        except ValueError as error:
            self.status.setText(str(error))

    def change(self, action):
        if self.busy:
            return
        try:
            names = [] if action == 'upgrade' else [self.selection()]
            if names and self.category.currentIndex() == 2:
                action = 'collection-'+action
            command = backend.helper_command(action, names)
        except (ValueError, OSError) as error:
            self.status.setText(str(error))
            return
        question = QMessageBox(self)
        question.setWindowTitle('Review native package change')
        question.setTextFormat(Qt.TextFormat.PlainText)
        question.setText(action+' '+', '.join(names)+'\nAdministrator authorization is required. '
            'VPK enforces signatures, locking and recovery checks. Pacman resolves dependencies next. '
            'Review its final package list before approval. Do not interrupt package writes. '
            'Full upgrades may require reboot and create a recovery snapshot on installed systems.')
        question.setStandardButtons(QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel)
        question.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if question.exec() == QMessageBox.StandardButton.Ok:
            self.start(command, changing=True)

    def output(self):
        payload = self.decoder.decode(bytes(self.worker.readAllStandardOutput()))
        if not payload:
            return
        if not self.changing and len(self.buffer) + len(payload) > 8 * 1024 * 1024:
            self.worker.kill()
            self.status.setText('Output limit reached. Inspect package state with VPK; no automatic retry.')
            return
        self.buffer += payload
        if self.changing:
            removed = max(0, len(self.buffer)-8*1024*1024)
            self.answered_offset = max(0, self.answered_offset-removed)
            self.buffer = self.buffer[-8 * 1024 * 1024:]
        self.log.setPlainText(self.buffer[-180000:])
        self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum())
        if self.changing:
            self.awaiting_confirmation = backend.pending_confirmation(self.buffer[self.answered_offset:])
            self.approve.setEnabled(self.awaiting_confirmation)
            self.decline.setEnabled(not self.commit_approved or self.awaiting_confirmation)
            self.decline.setText('Cancel at confirmation' if self.awaiting_confirmation else 'Cancel preparation')
            if self.awaiting_confirmation:
                self.status.setText('Review the dependency and size summary below, then approve or cancel. '
                                    'For other questions, cancel preparation and use VPK in a terminal.')

    def answer(self, accepted):
        if self.busy and self.changing and (self.awaiting_confirmation or (not accepted and not self.commit_approved)):
            self.worker.write(b'y\n' if accepted else b'n\n')
            if accepted:
                self.commit_approved = True
            self.answered_offset = len(self.buffer)
            self.awaiting_confirmation = False
            self.approve.setEnabled(False)
            self.decline.setEnabled(False)

    def finished(self, code, exit_status):
        self.output()
        self.timeout.stop()
        self.awaiting_confirmation = False
        self.set_busy(False)
        if code != 0 or exit_status != QProcess.ExitStatus.NormalExit:
            self.status.setText('Operation did not complete. Review output; inspect VPK history before retrying changes.')
            return
        if self.changing:
            self.status.setText('VPK completed successfully. Refresh the catalog to inspect installed state.')
            return
        try:
            result = json.loads(self.buffer)
            if self.result_action == 'catalog':
                self.packages, self.collections = result['packages'], result['collections']
                self.filter_catalog()
                self.status.setText(f'{len(self.packages)} native packages / cached repository metadata. '
                                    'Collection membership is not installed status.')
            else:
                self.details.setPlainText(result.get('notice', '')+'\n\n'+
                    (result['output'] if 'output' in result else json.dumps(result, indent=2)))
                self.status.setText('Local metadata read. No network synchronization or system changes.')
        except (ValueError, KeyError, TypeError) as error:
            self.status.setText('Invalid backend response: '+str(error))

    def failed_start(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.timeout.stop()
            self.set_busy(False)
            self.status.setText('Backend unavailable: '+self.worker.errorString())

    def read_timeout(self):
        if self.busy and not self.changing:
            self.worker.kill()

    def closeEvent(self, event):
        if self.busy:
            self.status.setText('Wait for the backend, or cancel at its confirmation. Package writes are not force-killed.')
            event.ignore()
        else:
            event.accept()


def main():
    app = application('VOID Software Center')
    if hasattr(os, 'geteuid') and os.geteuid() == 0:
        print('Run the graphical Center as a regular user; only VPK transactions authenticate.', file=sys.stderr)
        return 2
    window = Center()
    window.show()
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
