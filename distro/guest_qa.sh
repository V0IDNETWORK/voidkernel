#!/usr/bin/env bash
# Runs only in an explicitly requested QEMU QA boot; never scans remote targets.
set -u
mkdir -p /var/log/void-qa
exec > >(tee /var/log/void-qa/results.log /dev/ttyS0) 2>&1
status=0
run_test() {
    name=$1
    shift
    printf 'VOID_OS:TEST_BEGIN %s\n' "$name"
    limit=90
    if test "$name" = firefox_https; then limit=180; fi
    if timeout "$limit" "$@"; then printf 'VOID_OS:PASS %s\n' "$name"; else printf 'VOID_OS:FAIL %s\n' "$name"; status=1; fi
}
echo 'VOID_OS:LINUX_BOOT_READY'
uname -a
cat /etc/void-release
run_test ip_address ip -j address
run_test routes ip -j route
for attempt in {1..30}; do
    if getent ahostsv4 example.com >/dev/null; then break; fi
    sleep 2
done
run_test dns getent ahostsv4 example.com
run_test https curl --fail --silent --show-error --location --max-time 45 https://example.com/
run_test ping ping -c 2 -W 3 10.0.2.2
run_test python python3 -c 'import sys,ssl; print(sys.version); print(ssl.OPENSSL_VERSION); assert sum(range(10))==45'
printf '#include <stdio.h>\nint main(void){puts("VOID C compiler works");return 0;}\n' >/tmp/void-qa.c
run_test gcc gcc /tmp/void-qa.c -o /tmp/void-qa-gcc
run_test gcc_program /tmp/void-qa-gcc
run_test clang clang /tmp/void-qa.c -o /tmp/void-qa-clang
run_test clang_program /tmp/void-qa-clang
printf '#include <iostream>\nint main(){std::cout << "VOID C++ works" << std::endl;}\n' >/tmp/void-qa.cpp
run_test cxx g++ /tmp/void-qa.cpp -o /tmp/void-qa-cxx
run_test cxx_program /tmp/void-qa-cxx
run_test git git --version
run_test vim vim --version
run_test nvim nvim --version
run_test nmap nmap -sT -Pn -p 1 127.0.0.1
run_test wireshark tshark --version
run_test vpm python3 /usr/share/void/vpm.py doctor
run_test vpm_search python3 /usr/share/void/vpm.py search vim
run_test timezone python3 -c 'from zoneinfo import available_timezones,ZoneInfo; from datetime import datetime; z=available_timezones();print(len(z));assert len(z)>400;[datetime(2026,12,30,tzinfo=ZoneInfo(n)).utcoffset() for n in z]'
run_test firewall nft list ruleset
run_test package_integrity pacman -Qk firefox linux-lts kwin python gcc vim nmap
for attempt in {1..60}; do
    if test -S /run/user/1000/wayland-0; then break; fi
    sleep 2
done
if test -S /run/user/1000/wayland-0; then
    echo 'VOID_OS:WAYLAND_READY'
    run_test firefox_version runuser -u void -- env XDG_RUNTIME_DIR=/run/user/1000 firefox --version
    # A screenshot can depict a network/certificate error page. Assert browser navigation
    # with certificate bypass disabled before accepting Firefox HTTPS as functional.
    run_test firefox_https runuser -u void -- env XDG_RUNTIME_DIR=/run/user/1000 MOZ_ENABLE_WAYLAND=1 python3 - <<'PY'
import base64
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import tempfile
import time


def receive(connection):
    prefix = bytearray()
    while True:
        part = connection.recv(1)
        if not part:
            raise RuntimeError('Marionette connection closed')
        if part == b':':
            break
        if not part.isdigit() or len(prefix) >= 9:
            raise RuntimeError('Invalid Marionette frame length')
        prefix.extend(part)
    length = int(prefix)
    if not 0 < length <= 4 * 1024 * 1024:
        raise RuntimeError('Marionette frame exceeds QA limit')
    payload = bytearray()
    while len(payload) < length:
        part = connection.recv(length - len(payload))
        if not part:
            raise RuntimeError('Incomplete Marionette frame')
        payload.extend(part)
    return json.loads(payload)


with tempfile.TemporaryDirectory(prefix='void-firefox-qa-') as directory:
    profile = Path(directory)
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        port = probe.getsockname()[1]
    (profile / 'user.js').write_text('user_pref("marionette.port", '+str(port)+');\n')
    with (profile / 'firefox.log').open('w+') as log:
        browser = subprocess.Popen(['firefox', '--headless', '--no-remote', '--marionette',
            '--profile', str(profile), 'about:blank'], stdout=log, stderr=subprocess.STDOUT,
            start_new_session=True)
        try:
            deadline = time.monotonic() + 100
            while True:
                if browser.poll() is not None:
                    log.seek(0)
                    raise RuntimeError('Firefox exited before automation: '+log.read()[-4000:])
                try:
                    connection = socket.create_connection(('127.0.0.1', port), timeout=2)
                    break
                except OSError:
                    if time.monotonic() >= deadline:
                        raise RuntimeError('Firefox automation startup timed out')
                    time.sleep(1)
            with connection:
                connection.settimeout(60)
                greeting = receive(connection)
                if greeting.get('marionetteProtocol') != 3:
                    raise RuntimeError('Unsupported Firefox automation protocol')
                identity = 0
                def command(name, parameters=None):
                    global identity
                    identity += 1
                    packet = json.dumps([0, identity, name, parameters or {}]).encode()
                    connection.sendall(str(len(packet)).encode()+b':'+packet)
                    response = receive(connection)
                    if not isinstance(response, list) or len(response) != 4 or response[:2] != [1, identity]:
                        raise RuntimeError('Unexpected Firefox automation response')
                    if response[2] is not None:
                        raise RuntimeError('Firefox operation failed: '+json.dumps(response[2]))
                    return response[3]
                session = command('WebDriver:NewSession', {'capabilities': {
                    'alwaysMatch': {'acceptInsecureCerts': False}}})
                capabilities = session.get('capabilities', {})
                if capabilities.get('acceptInsecureCerts') is not False:
                    raise RuntimeError('Firefox did not confirm strict certificate checks')
                command('WebDriver:Navigate', {'url': 'https://example.com/'})
                url = command('WebDriver:GetCurrentURL')['value']
                title = command('WebDriver:GetTitle')['value']
                source = command('WebDriver:GetPageSource')['value']
                if not url.startswith('https://example.com/') or title != 'Example Domain' or 'Example Domain' not in source:
                    raise RuntimeError('Firefox rendered unexpected content or an error page')
                screenshot = command('WebDriver:TakeScreenshot', {'full': False, 'scroll': False})['value']
                pixels = base64.b64decode(screenshot, validate=True)
                if not pixels.startswith(b'\x89PNG\r\n\x1a\n'):
                    raise RuntimeError('Firefox did not return a PNG screenshot')
                Path('/home/void/firefox-https.png').write_bytes(pixels)
                print(json.dumps(dict(url=url, title=title, acceptInsecureCerts=False,
                    screenshot='/home/void/firefox-https.png')), flush=True)
        finally:
            if browser.poll() is None:
                os.killpg(browser.pid, signal.SIGTERM)
                try:
                    browser.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    os.killpg(browser.pid, signal.SIGKILL)
                    browser.wait(timeout=5)
PY
    # The interactive window still requires independent QEMU display/input verification.
    runuser -u void -- env XDG_RUNTIME_DIR=/run/user/1000 WAYLAND_DISPLAY=wayland-0 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus firefox https://example.com/ >/var/log/void-qa/firefox.log 2>&1 &
    echo 'VOID_OS:FIREFOX_GUI_LAUNCH_REQUESTED'
else
    echo 'VOID_OS:FAIL wayland_startup'
    status=1
fi
if test "$status" = 0; then echo 'VOID_OS:QA_PASS'; else echo 'VOID_OS:QA_FAILED'; fi
exit "$status"
