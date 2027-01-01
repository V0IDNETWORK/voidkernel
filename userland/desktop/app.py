#!/usr/bin/env python3
"""VOID Glass Control: real Linux metrics, hardware, package queries, themes and local diagnostics."""
import ctypes
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from zoneinfo import ZoneInfo, available_timezones
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from voidcore.themes import THEMES, PROFILES
from voidcore.settings import load, save, DEFAULT
from voidcore.events import EventLog, redact
from platforms.linux import LinuxSystem
from voidcore.service import Dispatcher
from PySide6.QtCore import QObject, Property, QTimer, Signal, Slot, QUrl, QProcess
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtQuickControls2 import QQuickStyle
from shiboken6 import getCppPointer


class Bridge(QObject):
    changed=Signal()
    completed=Signal()
    def __init__(self):
        super().__init__()
        self.system=LinuxSystem();self.service=Dispatcher(self.system)
        self.data={};self.text='';self.running=False;self.settings_issue=''
        self.preferences=Path.home()/'.config/void/settings.json'
        try:self.settings=load(self.preferences)
        except (OSError,ValueError) as error:
            self.settings=DEFAULT.copy();self.settings_issue=str(error)
            self.text='Saved settings unavailable; original file preserved: '+str(error)
        self.events=EventLog(Path.home()/'.local/state/void/events.jsonl')
        self.process=QProcess(self);self.process.setProcessChannelMode(QProcess.MergedChannels)
        self.process.readyReadStandardOutput.connect(self.read_output)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.process_error)
        self.deadline=QTimer(self);self.deadline.setSingleShot(True)
        self.deadline.timeout.connect(self.process_timeout)
        self.history=[];self.window=None;self.effect=None
        self.timer=QTimer(self);self.timer.timeout.connect(self.refresh)
        self.timer.start(PROFILES[self.settings['profile']]['interval_ms']);self.refresh()
    @Property(str,constant=True)
    def settingsIssue(self):return self.settings_issue
    @Property('QVariantMap',notify=changed)
    def state(self):return self.data
    @Property('QVariantMap',notify=changed)
    def preferencesData(self):return self.settings
    @Property('QVariantList',constant=True)
    def themes(self):return THEMES
    @Property('QStringList',constant=True)
    def zones(self):return sorted(available_timezones())
    @Property(str,notify=changed)
    def output(self):return self.text
    @Property(bool,notify=changed)
    def busy(self):return self.running
    @Slot()
    def refresh(self):
        try:
            response=self.service.dispatch(dict(api_version=1,request_id='desktop-snapshot',operation='system.snapshot'))
            if not response['ok']:raise ValueError(response['error']['description'])
            self.data=response['data']
            now=datetime.now(ZoneInfo(self.settings['timezone']))
            self.data['clock']=now.strftime('%H:%M:%S' if self.settings['hour24'] else '%I:%M:%S %p')
            self.data['zone']=self.settings['timezone'];self.data['blur']=bool(self.effect and self.effect.void_blur_available())
            self.history=(self.history+[self.data.get('cpu_percent') or 0])[-80:]
            self.data['cpu_history']=self.history
        except (OSError,ValueError,KeyError) as error:self.text='Metrics unavailable: '+str(error)
        self.changed.emit()
    def run(self,argv):
        if self.running:return
        self.text='';self.running=True;self.changed.emit()
        self.process.start(argv[0],argv[1:])
        self.deadline.start(45000)
    def process_error(self,error):
        self.text+='\nProcess error: '+self.process.errorString()+'\n'
        if self.process.state()==QProcess.NotRunning:
            self.running=False;self.deadline.stop()
        self.changed.emit()
    def process_timeout(self):
        if self.running:
            self.text+='\nOperation exceeded the 45-second deadline; stopping worker.\n'
            self.process.kill();self.changed.emit()
    @Slot()
    def read_output(self):
        self.text=(self.text+bytes(self.process.readAllStandardOutput()).decode(errors='replace'))[-200000:];self.changed.emit()
    def finished(self,code,status):
        self.deadline.stop();self.read_output()
        self.running=False;self.events.write('VOID-PROC-RESULT','desktop','INFO' if code==0 else 'ERROR',
            'Requested operation completed',exit_code=code)
        self.text+=f'\nExit code: {code}\n';self.changed.emit();self.completed.emit()
    @Slot(str)
    def inspect(self,section):
        if section=='packages':self.run(['/usr/bin/vpm','list'])
        elif section=='logs':self.run(['journalctl','--user','-n','100','--no-pager','--output=short-iso'])
        elif section in ('network','hardware'):
            operation={'network':'network.inspect','hardware':'hardware.inspect'}[section]
            self.run([sys.executable,str(Path(__file__).resolve().parents[1]/'platforms/linux_cli.py'),operation])
    @Property('QStringList',constant=True)
    def bundles(self):
        from vpk import catalog
        data = catalog()
        return [group+' / '+name for group in ('profile', 'collection') for name in data[group+'s']]
    @Slot(str,str)
    def bundleAction(self,action,selection):
        if selection not in self.bundles or action not in ('info', 'install', 'remove'):
            return
        group, name = selection.split(' / ')
        argv = ['/usr/bin/vpk', group, action, name]
        if action == 'info':
            self.run(argv)
        else:
            QProcess.startDetached('/usr/bin/konsole', ['--hold','-e','/usr/bin/sudo',*argv])
    @Slot(str,str)
    def search(self,source,query):
        if source not in ('arch','ubuntu','kali') or query.startswith('-') or len(query)>80:return
        self.run(['/usr/bin/vpm','search','--source',source,query])
    @Slot(str,str,str)
    def packageAction(self,action,source,package):
        if action not in ('install','remove','info'):return
        from vpm import checked_packages
        try:checked_packages([package])
        except ValueError:self.text='Invalid package identifier';self.changed.emit();return
        if action=='info':self.run(['/usr/bin/vpm','info','--source',source,package]);return
        argv=['vpm',action,'--source',source,package]
        # Authentication and transaction output stay in the real terminal.
        if source=='arch':argv=['sudo',*argv]
        QProcess.startDetached('konsole',['--hold','-e',*argv])
    @Slot(str)
    def launch(self,name):
        programs={'terminal':['konsole'],'files':['dolphin'],'editor':['kate'],
                  'firefox':['firefox','https://example.com'],'settings':['systemsettings'],
                  'monitor':['plasma-systemmonitor']}
        argv=programs.get(name)
        if name=='center':argv=['void-center']
        if Path('/etc/void-desktop').is_file():
            argv={'terminal':['kgx'],'files':['nautilus'],'editor':['gnome-text-editor'],
                  'settings':['gnome-control-center'],'monitor':['gnome-system-monitor']}.get(name,argv)
        if argv and shutil.which(argv[0]):QProcess.startDetached(argv[0],argv[1:])
    @Slot(str,str)
    def preference(self,name,value):
        if self.settings_issue:
            self.text='Settings were preserved after validation failed. Review '+str(self.preferences)+' before saving.'
            self.changed.emit();return
        changed=self.settings.copy()
        if name in ('theme','profile','timezone'):changed[name]=value
        elif name=='hour24':changed[name]=value=='true'
        else:return
        try:
            if name=='timezone' and value not in available_timezones():raise ValueError('Unknown IANA zone')
            save(self.preferences,changed);self.settings=changed
            self.timer.setInterval(PROFILES[changed['profile']]['interval_ms'])
            if self.effect and self.window:
                self.effect.void_enable_blur(getCppPointer(self.window)[0],int(PROFILES[changed['profile']]['blur']))
            self.refresh()
        except (OSError,ValueError) as error:self.text=str(error);self.changed.emit()
    @Slot()
    def exportReport(self):
        self.run([sys.executable,str(Path(__file__).resolve().parents[1]/'platforms/linux_cli.py'),'report'])
    def enable_effect(self,window):
        self.window=window
        try:
            self.effect=ctypes.CDLL('/usr/lib/void/libvoid-effects.so')
            self.effect.void_enable_blur.argtypes=[ctypes.c_void_p,ctypes.c_int]
            self.effect.void_blur_available.restype=ctypes.c_int
            self.effect.void_enable_blur(getCppPointer(window)[0],int(PROFILES[self.settings['profile']]['blur']))
        except OSError:self.effect=None
        self.refresh()


def main():
    QQuickStyle.setStyle("Basic")
    app=QGuiApplication(sys.argv);app.setApplicationName('VOID Glass');app.setOrganizationName('V0IDNETWORK')
    bridge=Bridge();engine=QQmlApplicationEngine();engine.rootContext().setContextProperty('Void',bridge)
    engine.load(QUrl.fromLocalFile(str(Path(__file__).with_name('Main.qml'))))
    if not engine.rootObjects():return 1
    bridge.enable_effect(engine.rootObjects()[0])
    if os.environ.get('VOID_UI_SMOKE'):
        def capture():
            target=os.environ['VOID_UI_SMOKE']
            ok=engine.rootObjects()[0].grabWindow().save(target)
            print('VOID_OS:QML_SMOKE_'+('PASS' if ok else 'FAIL'),flush=True)
            app.exit(0 if ok else 1)
        QTimer.singleShot(1800,capture)
    return app.exec()


if __name__=='__main__':sys.exit(main())
