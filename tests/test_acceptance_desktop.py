import json
from pathlib import Path
import socket
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'distro'))
import acceptance_guest


class DesktopAcceptance(unittest.TestCase):
    def test_gnome_requires_its_real_wayland_session_not_plasma_processes(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            marker = base/'void-desktop'
            marker.write_text('gnome\n')
            runtime = base/'run/user/1000'
            runtime.mkdir(parents=True)
            with socket.socket(socket.AF_UNIX) as wayland:
                wayland.bind(str(runtime/'wayland-0'))
                def path(value):
                    return marker if value == '/etc/void-desktop' else base/'run/user' if value == '/run/user' else Path(value)
                def query(argv):
                    return json.dumps([dict(uid=1000, session='2')]) if argv[1] == 'list-sessions' else 'wayland\n'
                with patch.object(acceptance_guest, 'Path', side_effect=path), \
                     patch.object(acceptance_guest.pwd, 'getpwnam', return_value=SimpleNamespace(pw_uid=1000)), \
                     patch.object(acceptance_guest.subprocess, 'run', return_value=SimpleNamespace(returncode=0)) as probe, \
                     patch.object(acceptance_guest, 'command', side_effect=query):
                    result = acceptance_guest.desktop('alice')
                self.assertEqual(result['shell'], 'gnome-shell')
                self.assertEqual(result['compositor'], 'mutter')
                self.assertEqual(result['session_types'], ['wayland'])
                self.assertEqual(probe.call_args.args[0][-1], 'gnome-shell')


if __name__ == '__main__':
    unittest.main()
