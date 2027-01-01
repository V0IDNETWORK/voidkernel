#!/usr/bin/env python3
import base64
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import tempfile
import time


class FirefoxOperationError(RuntimeError):
    def __init__(self, detail):
        self.kind = detail.get('error') if isinstance(detail, dict) else None
        super().__init__('Firefox operation failed: ' + json.dumps(detail))


def verified_page(command):
    # Marionette must finish page loading before the longer socket deadline.
    command('WebDriver:SetTimeouts', {'pageLoad': 45000})
    attempts = []
    for attempt in range(1, 3):
        started = time.monotonic()
        try:
            command('WebDriver:Navigate', {'url': 'https://example.com/'})
        except FirefoxOperationError as error:
            attempts.append(dict(attempt=attempt, status='FAIL', error=error.kind,
                                 seconds=round(time.monotonic()-started, 3)))
            if error.kind != 'timeout' or attempt == 2:
                raise RuntimeError('HTTPS navigation failed: ' + json.dumps(attempts)) from error
            continue
        url = command('WebDriver:GetCurrentURL')['value']
        title = command('WebDriver:GetTitle')['value']
        source = command('WebDriver:GetPageSource')['value']
        if not url.startswith('https://example.com/') or title != 'Example Domain' or 'Example Domain' not in source:
            raise RuntimeError('Firefox rendered unexpected content or an error page')
        attempts.append(dict(attempt=attempt, status='PASS',
                             seconds=round(time.monotonic()-started, 3)))
        return dict(url=url, title=title, navigation_attempts=attempts)
    raise RuntimeError('HTTPS navigation did not complete')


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


def main():
    with tempfile.TemporaryDirectory(prefix='void-firefox-qa-') as directory:
        profile = Path(directory)
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
            port = probe.getsockname()[1]
        (profile / 'user.js').write_text('user_pref("marionette.port", '+str(port)+');\n')
        with (profile / 'firefox.log').open('w+') as log:
            browser = subprocess.Popen(['firefox', '--no-remote', '--marionette',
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
                        nonlocal identity
                        identity += 1
                        packet = json.dumps([0, identity, name, parameters or {}]).encode()
                        connection.sendall(str(len(packet)).encode()+b':'+packet)
                        response = receive(connection)
                        if not isinstance(response, list) or len(response) != 4 or response[:2] != [1, identity]:
                            raise RuntimeError('Unexpected Firefox automation response')
                        if response[2] is not None:
                            raise FirefoxOperationError(response[2])
                        return response[3]
                    session = command('WebDriver:NewSession', {'capabilities': {
                        'alwaysMatch': {'acceptInsecureCerts': False}}})
                    capabilities = session.get('capabilities', {})
                    if capabilities.get('acceptInsecureCerts') is not False:
                        raise RuntimeError('Firefox did not confirm strict certificate checks')
                    page = verified_page(command)
                    screenshot = command('WebDriver:TakeScreenshot', {'full': False, 'scroll': False})['value']
                    pixels = base64.b64decode(screenshot, validate=True)
                    if not pixels.startswith(b'\x89PNG\r\n\x1a\n'):
                        raise RuntimeError('Firefox did not return a PNG screenshot')
                    (Path.home()/'firefox-https.png').write_bytes(pixels)
                    print('VOID_QA:ARTIFACT firefox-https.png '+base64.b64encode(pixels).decode(), flush=True)
                    print(json.dumps(dict(**page, acceptInsecureCerts=False,
                        screenshot=str(Path.home()/'firefox-https.png'))), flush=True)
            finally:
                if browser.poll() is None:
                    os.killpg(browser.pid, signal.SIGTERM)
                    try:
                        browser.wait(timeout=8)
                    except subprocess.TimeoutExpired:
                        os.killpg(browser.pid, signal.SIGKILL)
                        browser.wait(timeout=5)


if __name__ == '__main__':
    main()
