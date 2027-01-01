"""Recovery evidence must be from the right update and an uninterrupted run."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from void_release_check import GateError, PHASES, recovery_target, verify_report


def boot_command(firmware, live, iso):
    command = ['qemu-system-x86_64', '-machine', 'q35', '-accel', 'kvm', '-cpu', 'host',
               '-m', '2304', '-smp', '2', '-display', 'none', '-no-reboot', '-monitor', 'none',
               '-device', 'virtio-gpu-pci', '-device', 'qemu-xhci', '-device', 'usb-tablet',
               '-nic', 'user,model=virtio-net-pci',
               '-drive', 'file=/evidence/target.qcow2,if=none,id=target_disk,format=qcow2',
               '-device', 'virtio-blk-pci,drive=target_disk,serial=VOID_ACCEPTANCE',
               '-device', 'virtio-scsi-pci,id=qa_scsi',
               '-drive', 'file=/evidence/qa-seed.iso,if=none,id=qa_seed,media=cdrom,format=raw,readonly=on',
               '-device', 'scsi-cd,drive=qa_seed,bus=qa_scsi.0',
               '-serial', 'unix:/evidence/serial.sock,server=on,wait=on',
               '-qmp', 'unix:/evidence/qmp.sock,server=on,wait=off']
    if live:
        command += ['-cdrom', iso]
    command += ['-boot', 'order=d' if live else 'order=c']
    if firmware == 'uefi':
        command += ['-drive', 'if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd',
                    '-drive', 'if=pflash,format=raw,file=/evidence/vars.fd']
    return command


def measurements():
    return dict(samples=[dict(cpu_percent=1.0, memory_used_bytes=100, memory_total_bytes=1000)
                         for index in range(10)], cpu_mean_percent=1.0,
                memory_used_median_bytes=100, uptime_seconds=120,
                command_launch={name: dict(median_ms=1.0, samples_ms=[1.0]*7)
                                for name in ('true', 'python', 'shell')})


class ReleaseCheck(unittest.TestCase):
    def setUp(self):
        self.snapshot = 'pre-update-' + 'a'*32
        self.report = dict(schema_version=2, mode='install', passed=True, iso_sha256='b'*64,
                           iso='/evidence/void.iso', phases=[])
        self.details = {
            'idle_and_command_launch_measurements': measurements(),
            'on_demand_control_center_cost': dict(idle=measurements(), control_center_running=measurements()),
            'installed_account_isolation': dict(live_account_removed=True, root_locked=True,
                                               graphical_login_required=True),
            'package_install_run_update_remove': dict(package='tree', operations=[
                dict(action=action, exit_code=0) for action in ('install', 'update', 'remove')]),
            'failed_upgrade_recovery_point': dict(snapshot=self.snapshot, pacman_failed=True,
                                                  inventory_preserved=True, retry_blocked=True),
            'offline_restore': dict(snapshot=self.snapshot),
            'restored_system_boot_and_file': dict(package_database_ok=True, restored_file=True,
                                                   live_kernel_commandline_absent=True),
        }
        for name, (firmware, live, names) in PHASES.items():
            if name == 'installed':
                names = names | {'failed_upgrade_recovery_point', 'on_demand_control_center_cost'}
            checks = [dict(name=n, status='PASS', detail=self.details.get(n, {'fixture': True})) for n in names]
            self.report['phases'].append(dict(phase=name, firmware=firmware, live_iso_attached=live,
                qemu_command=boot_command(firmware, live, self.report['iso']),
                passed=True, exit_code=0,
                reboot_requested_and_vm_reset=True, guest=dict(phase=name, checks=checks, passed=True)))

    def test_recovery_chain(self):
        verify_report(self.report, 'b'*64)
        self.assertEqual(recovery_target({'phases': []}, self.report), self.snapshot)
        self.details['offline_restore']['snapshot'] = 'pre-update-' + 'b'*32
        with self.assertRaises(GateError):
            verify_report(self.report, 'b'*64)

    def test_legacy_schema_cannot_bypass_recovery_checks(self):
        self.report['schema_version'] = 1
        self.report['phases'][1]['guest']['checks'] = [
            check for check in self.report['phases'][1]['guest']['checks']
            if check['name'] != 'failed_upgrade_recovery_point']
        with self.assertRaises(GateError):
            verify_report(self.report, 'b'*64)

    def test_exit_code_must_be_an_integer_not_a_boolean(self):
        for value in (False, 0.0, '0', None):
            with self.subTest(value=value):
                self.report['phases'][0]['exit_code'] = value
                with self.assertRaises(GateError):
                    verify_report(self.report, 'b'*64)

    def test_qemu_arguments_must_be_unambiguous(self):
        for value in ('-cdrom', ['-cdrom', '-cdrom'], ['-cdrom', None]):
            with self.subTest(value=value):
                self.report['phases'][0]['qemu_command'] = value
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

    def test_missing_or_mismatched_media_is_rejected(self):
        for arguments in (['qemu-system-x86_64', '-cdrom'],
                          ['qemu-system-x86_64', '-cdrom', '/another.iso'],
                          ['not-qemu', '-cdrom', self.report['iso']]):
            self.report['phases'][0]['qemu_command'] = arguments
            with self.subTest(arguments=arguments), self.assertRaises(GateError):
                verify_report(self.report, 'b'*64)

    def test_alternate_media_and_firmware_overrides_are_rejected(self):
        for phase in self.report['phases']:
            saved = phase['qemu_command'][:]
            for extra in (['-drive', 'file=/evidence/void.iso,media=cdrom,readonly=on', '-boot', 'd'],
                          ['-bios', '/firmware/legacy-bios.bin'],
                          ['-blockdev', 'driver=file,filename=/evidence/void.iso'],
                          ['-hda', '/evidence/void.iso']):
                with self.subTest(phase=phase['phase'], extra=extra):
                    phase['qemu_command'] = saved + extra
                    with self.assertRaises(GateError):
                        verify_report(self.report, 'b'*64)
            phase['qemu_command'] = saved

    def test_uefi_requires_actual_pflash_configuration(self):
        phase = self.report['phases'][2]
        phase['qemu_command'] = boot_command('bios', True, self.report['iso'])
        with self.assertRaises(GateError):
            verify_report(self.report, 'b'*64)

    def test_pass_label_cannot_hide_failed_or_missing_details(self):
        check = self.report['phases'][0]['guest']['checks'][0]
        for detail in (None, {}, '', {'passed': False}, {'error': 'measurement failed'}):
            check['detail'] = detail
            with self.subTest(detail=detail), self.assertRaises(GateError):
                verify_report(self.report, 'b'*64)

    def test_critical_details_require_actual_structure(self):
        for name in ('idle_and_command_launch_measurements', 'on_demand_control_center_cost',
                     'installed_account_isolation', 'package_install_run_update_remove'):
            check = next(check for check in self.report['phases'][1]['guest']['checks'] if check['name'] == name)
            saved = check['detail']
            check['detail'] = {'fixture': True}
            with self.subTest(name=name), self.assertRaises(GateError):
                verify_report(self.report, 'b'*64)
            check['detail'] = saved

    def test_nonfinite_measurements_and_boolean_package_exit_are_rejected(self):
        sample = self.details['idle_and_command_launch_measurements']['samples'][0]
        for value in (float('nan'), float('inf'), True, -1, 10**400):
            sample['cpu_percent'] = value
            with self.subTest(value=value), self.assertRaises(GateError):
                verify_report(self.report, 'b'*64)
        sample['cpu_percent'] = 1.0
        self.details['package_install_run_update_remove']['operations'][0]['exit_code'] = False
        with self.assertRaises(GateError):
            verify_report(self.report, 'b'*64)

    def test_target_disk_continuity_within_install_and_restore(self):
        for index in (1, 3):
            command = self.report['phases'][index]['qemu_command']
            position = command.index('-drive') + 1
            original = command[position]
            command[position] = original.replace('target.qcow2', 'unrelated.qcow2')
            with self.subTest(phase=index), self.assertRaises(GateError):
                verify_report(self.report, 'b'*64)
            command[position] = original
        for phase in self.report['phases'][2:]:
            command = phase['qemu_command']
            position = command.index('-drive') + 1
            command[position] = command[position].replace('target.qcow2', 'restoration.qcow2')
        verify_report(self.report, 'b'*64)

    def test_measurement_summaries_must_match_samples(self):
        detail = self.details['idle_and_command_launch_measurements']
        for field, value in (('cpu_mean_percent', 0), ('memory_used_median_bytes', 10**30)):
            saved = detail[field]
            detail[field] = value
            with self.subTest(field=field), self.assertRaises(GateError):
                verify_report(self.report, 'b'*64)
            detail[field] = saved
        detail['command_launch']['true']['median_ms'] = 0
        with self.assertRaises(GateError):
            verify_report(self.report, 'b'*64)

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
