"""Read-only application journeys in an actual unprivileged graphical session."""
import base64
import json
import os
from pathlib import Path
import sys
import tempfile
import time

sys.path.insert(0, '/usr/share/void/void_apps')
from desktop_support import application
from center import Center
from installer import Installer


def main():
    if os.geteuid() == 0 or not os.environ.get('WAYLAND_DISPLAY'):
        raise RuntimeError('an unprivileged Wayland desktop session is required')
    app = application('VOID application acceptance')

    def settle(condition, timeout=90):
        deadline = time.monotonic()+timeout
        while time.monotonic() < deadline:
            app.processEvents()
            if condition():
                return
            time.sleep(.05)
        raise RuntimeError('application journey timed out')

    def screenshot(window, name):
        with tempfile.TemporaryDirectory(prefix='void-app-qa-') as directory:
            path = Path(directory)/name
            if not window.grab().save(str(path), 'PNG'):
                raise RuntimeError('application framebuffer capture failed')
            print('VOID_QA:ARTIFACT '+name+' '+base64.b64encode(path.read_bytes()).decode(), flush=True)

    center = Center()
    center.show()
    settle(lambda: bool(center.packages) and not center.busy)
    count = len(center.packages)
    center.search.setText('firefox')
    matches = [row for row in range(center.table.rowCount()) if center.table.item(row, 0).text() == 'firefox']
    if not matches:
        raise RuntimeError('Firefox missing from real software catalog')
    center.table.selectRow(matches[0])
    center.show_details()
    settle(lambda: not center.busy)
    if 'firefox' not in center.details.toPlainText().lower():
        raise RuntimeError('native package details did not load')
    screenshot(center, 'software-center.png')
    center.close()
    app.processEvents()
    result = dict(packages=count, catalog_loaded=True, search=True, native_details=True,
                  package_mutations='not performed by this read-only GUI probe')
    if 'archisobasedir=void' in Path('/proc/cmdline').read_text().split():
        installer = Installer()
        installer.show()
        app.processEvents()
        installer.advance()
        settle(lambda: installer.pages.currentIndex() == 1)
        disks = [installer.disk.itemData(index) for index in range(installer.disk.count())
                 if installer.disk.itemData(index)]
        if '/dev/vda' not in disks or installer.disk.currentData() is not None:
            raise RuntimeError('installer did not enumerate the unselected disposable disk')
        screenshot(installer, 'installer-disks.png')
        installer.close()
        result['installer'] = dict(disks=disks, explicit_selection_required=True, disk_writes=False)
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
