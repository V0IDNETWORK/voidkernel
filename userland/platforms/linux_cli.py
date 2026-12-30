#!/usr/bin/env python3
"""Bounded Linux diagnostics worker used asynchronously by the desktop UI."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import uuid
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from platforms.linux import LinuxSystem
from voidcore.service import Dispatcher
from voidcore.events import redact


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['network.inspect', 'hardware.inspect', 'report'])
    args = parser.parse_args()
    service = Dispatcher(LinuxSystem())
    def call(operation):
        return service.dispatch(dict(api_version=1, request_id=uuid.uuid4().hex, operation=operation))
    if args.operation != 'report':
        response = call(args.operation)
        print(json.dumps(redact(response), indent=2))
        return 0 if response['ok'] else 1
    report = dict(api_version=1, created_utc=datetime.now(timezone.utc).isoformat(),
        results=[call(operation) for operation in ('system.snapshot', 'hardware.inspect', 'network.inspect')],
        limitations=['Read-only current-system diagnostics; not a hardware certification',
                     'No private file contents, environment variables or credentials collected'])
    directory = Path.home()/'Documents/VOID Reports'
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    target = directory/('void-report-'+uuid.uuid4().hex+'.json')
    fd = os.open(target, os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w') as stream:
        json.dump(redact(report), stream, indent=2)
        stream.write('\n')
    print('Local report saved: '+str(target))
    return 0


if __name__ == '__main__':
    sys.exit(main())
