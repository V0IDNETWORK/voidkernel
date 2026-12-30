"""Recovery evidence must be from the right update and an uninterrupted run."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from void_release_check import GateError, PHASES, recovery_target, verify_report


class ReleaseCheck(unittest.TestCase):
    def setUp(self):
        self.snapshot = 'pre-update-' + 'a'*32
        self.report = dict(schema_version=2, mode='install', passed=True, iso_sha256='b'*64, phases=[])
        self.details = {
            'failed_upgrade_recovery_point': dict(snapshot=self.snapshot, pacman_failed=True,
                                                  inventory_preserved=True, retry_blocked=True),
            'offline_restore': dict(snapshot=self.snapshot),
            'restored_system_boot_and_file': dict(package_database_ok=True, restored_file=True,
                                                   live_kernel_commandline_absent=True),
        }
        for name, (firmware, live, names) in PHASES.items():
            if name == 'installed':
                names = names | {'failed_upgrade_recovery_point', 'on_demand_control_center_cost'}
            checks = [dict(name=n, status='PASS', detail=self.details.get(n)) for n in names]
            self.report['phases'].append(dict(phase=name, firmware=firmware, live_iso_attached=live,
                qemu_command=['-cdrom'] if live else [], passed=True, exit_code=0,
                reboot_requested_and_vm_reset=True, guest=dict(phase=name, checks=checks, passed=True)))

    def test_recovery_chain(self):
        verify_report(self.report, 'b'*64)
        self.assertEqual(recovery_target({'phases': []}, self.report), self.snapshot)
        self.details['offline_restore']['snapshot'] = 'pre-update-' + 'b'*32
        with self.assertRaises(GateError):
            verify_report(self.report, 'b'*64)

    def test_unsafe_name_and_retry(self):
        failure = self.details['failed_upgrade_recovery_point']
        for field, value in [('snapshot', '../wrong-root'), ('retry_blocked', False)]:
            saved = failure[field]
            failure[field] = value
            with self.assertRaises(GateError):
                recovery_target(self.report)
            failure[field] = saved

    def test_disk_database_and_media(self):
        self.details['restored_system_boot_and_file']['package_database_ok'] = False
        with self.assertRaises(GateError):
            verify_report(self.report, 'b'*64)
        self.details['restored_system_boot_and_file']['package_database_ok'] = True
        self.report['phases'][-1]['qemu_command'].append('-cdrom')
        with self.assertRaises(GateError):
            verify_report(self.report, 'b'*64)

    def test_resume_and_mismatched_bytes(self):
        with self.assertRaises(GateError):
            verify_report(self.report, 'd'*64)
        self.report['resumed_from'] = 'previous'
        with self.assertRaises(GateError):
            verify_report(self.report, 'b'*64)


if __name__ == '__main__':
    unittest.main()
