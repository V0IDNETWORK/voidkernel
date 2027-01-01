"""Unprivileged VOID setup. The privileged CLI independently rebuilds the plan."""
import json
from pathlib import Path
import subprocess
import sys
from zoneinfo import available_timezones
from PySide6.QtCore import QProcess, Qt
from PySide6.QtWidgets import (QComboBox, QFormLayout, QLabel, QLineEdit, QPlainTextEdit,
                               QProgressBar, QStackedWidget, QWidget, QMessageBox)
from desktop_support import Window, application
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import void_installer as engine
from platforms.health import hardware


class Installer(Window):
    def __init__(self, mode='install'):
        super().__init__('VOID Installer')
        self.resize(920,670)
        self.plan=None
        self.worker=QProcess(self)
        self.worker.setProcessChannelMode(QProcess.MergedChannels)
        self.worker.readyReadStandardOutput.connect(self.output)
        self.worker.finished.connect(self.finished)
        self.worker.errorOccurred.connect(self.error)
        self.action('Live desktop', self.close)
        self.back=self.action('Back', self.previous)
        self.next=self.action('Continue', self.advance, primary=True)
        self.pages=QStackedWidget()
        self.body.addWidget(self.pages)
        self.hardware=QPlainTextEdit(readOnly=True)
        self.hardware.setPlainText(json.dumps(hardware(),indent=2))
        self.pages.addWidget(self.hardware)
        form=QWidget()
        fields=QFormLayout(form)
        fields.setVerticalSpacing(18)
        self.disk=QComboBox()
        self.user=QLineEdit()
        self.host=QLineEdit('void-workstation')
        self.zone=QComboBox()
        self.zone.addItems(sorted(available_timezones()))
        self.zone.setCurrentText('UTC')
        self.password=QLineEdit(echoMode=QLineEdit.Password)
        self.repeat=QLineEdit(echoMode=QLineEdit.Password)
        self.mode=QComboBox()
        self.mode.addItems(['Install offline • erase entire disk','Restore a VOID snapshot'])
        self.mode.setCurrentIndex(int(mode=='recovery'))
        self.snapshot=QLineEdit('initial')
        for label,field in [('Operation',self.mode),('Target disk',self.disk),('Account',self.user),('Computer',self.host),
                            ('Time zone',self.zone),('Password • 12+ characters',self.password),('Repeat password',self.repeat),('Snapshot',self.snapshot)]:
            fields.addRow(label,field)
            field.setAccessibleName(label)
        def update_fields():
            for field in (self.user,self.host,self.zone,self.password,self.repeat):
                field.setEnabled(not self.mode.currentIndex())
            self.snapshot.setEnabled(bool(self.mode.currentIndex()))
        self.mode.currentIndexChanged.connect(update_fields)
        update_fields()
        self.pages.addWidget(form)
        self.review=QPlainTextEdit(readOnly=True)
        self.pages.addWidget(self.review)
        self.confirm=QLineEdit()
        self.confirm.setPlaceholderText('Type the exact confirmation shown above')
        self.confirm.setAccessibleName('Disk change confirmation')
        self.body.addWidget(self.confirm)
        self.progress=QProgressBar()
        self.progress.setRange(0,5)
        self.body.addWidget(self.progress)
        self.show_page(0)
        if mode=='hardware':
            self.next.hide()
            self.status.setText('Hardware inventory   /   Driver binding does not certify compatibility.')

    def show_page(self,index):
        self.pages.setCurrentIndex(min(index,2))
        self.confirm.clear()
        self.confirm.setVisible(index==2)
        self.progress.setVisible(index>=3)
        self.back.setEnabled(index in (1,2))
        self.next.setEnabled(index!=3)
        self.next.setText(['Continue','Review','Apply changes','Working…','Restart'][index])
        self.status.setText(['01   /   Hardware    •    Review your devices or return to the live desktop.',
            '02   /   Choose a disk    •    Installation erases all partitions. GPT, Btrfs and GRUB. No encryption or dual boot.',
            '03   /   Review the operation and type the exact phrase. Changes cannot be undone.',
            '04   /   Keep the computer powered on.', 'Complete    •    Remove the boot medium when restarting.'][index])

    def previous(self):
        self.plan=None
        self.show_page(self.pages.currentIndex()-1)

    def advance(self):
        try:
            index=self.pages.currentIndex()
            if self.progress.value()==5:
                if QMessageBox.question(self,'Restart','Restart this computer now?')==QMessageBox.Yes:
                    subprocess.run(['/usr/bin/systemctl','reboot'],check=True)
            elif index==0:
                data=json.loads(engine.run(['/usr/bin/void-install','disks'],capture=True,timeout=12))
                self.disk.clear()
                self.disk.addItem('Choose a whole disk…',None)
                for d in data['blockdevices']:
                    if d['type']=='disk':
                        self.disk.addItem(f"{d['path']}   {int(d['size'])/2**30:.1f} GiB   {d.get('model') or ''}",d['path'])
                self.show_page(1)
            elif index==1:
                disk=self.disk.currentData()
                if not disk:
                    raise ValueError('Select a disk explicitly.')
                if self.mode.currentIndex():
                    self.args=['/usr/bin/void-recovery','restore',self.snapshot.text(),'--disk',disk]
                    self.plan=json.loads(engine.run(['/usr/bin/pkexec',*self.args],capture=True))
                else:
                    engine.validate_password(self.password.text())
                    if self.password.text()!=self.repeat.text():
                        raise ValueError('Passwords differ.')
                    self.plan=engine.make_plan(engine.inspect_disk(disk),self.user.text(),self.host.text(),self.zone.currentText())
                    self.args=['/usr/bin/void-install','install','--disk',disk,'--username',self.user.text(),
                               '--hostname',self.host.text(),'--timezone',self.zone.currentText(),'--password-stdin']
                self.review.setPlainText(self.plan['confirmation']+'\n\n'+json.dumps(self.plan,indent=2))
                self.show_page(2)
            elif index==2:
                if not self.plan or self.confirm.text()!=self.plan['confirmation']:
                    raise ValueError('Confirmation differs. No changes made.')
                self.review.clear()
                self.progress.setValue(0)
                self.pages.setCurrentIndex(2)
                self.show_page(3)
                self.worker.start('/usr/bin/pkexec',[*self.args,'--confirm',self.plan['confirmation']])
                if not self.mode.currentIndex():
                    self.worker.write((self.password.text()+'\n').encode())
                self.worker.closeWriteChannel()
                self.password.clear()
                self.repeat.clear()
        except (ValueError,RuntimeError,OSError,KeyError,subprocess.SubprocessError) as exc:
            self.status.setText(str(exc))

    def output(self):
        text=bytes(self.worker.readAllStandardOutput()).decode(errors='replace')
        self.review.appendPlainText(text)
        for i,tag in enumerate(('PARTITION','COPY_ROOT','CONFIGURE','BOOTLOADERS'),1):
            if 'VOID_INSTALL:'+tag in text:
                self.progress.setValue(i)
                self.status.setText(tag.replace('_',' ').title())

    def error(self,code):
        if code==QProcess.FailedToStart:
            self.finished(1,QProcess.CrashExit)

    def finished(self,code,status):
        self.output()
        if code==0 and status==QProcess.NormalExit and ('VOID_INSTALL:SUCCESS_REBOOT_REQUIRED' in self.review.toPlainText()
                or 'restored_reboot_required' in self.review.toPlainText()):
            self.progress.setValue(5)
            self.show_page(4)
        else:
            self.plan=None
            self.back.setEnabled(True)
            self.status.setText('Operation failed or cancelled. Review the log before retrying.')

    def closeEvent(self,event):
        if self.worker.state()!=QProcess.NotRunning:
            event.ignore()
        else:
            event.accept()


if __name__=='__main__':
    args=Path('/proc/cmdline').read_text().split()
    mode=next((k for k in ('install','hardware','recovery') if 'void.setup='+k in args),None)
    if '--boot' in sys.argv and (not mode or 'archisobasedir=void' not in args):
        sys.exit(0)
    app=application('VOID Installer')
    window=Installer(mode if '--boot' in sys.argv else 'install')
    window.showMaximized()
    sys.exit(app.exec())
