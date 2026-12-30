#!/usr/bin/env python3
"""Inspect a task-owned QEMU socket, capture real pixels or inject guest input."""
import argparse
import json
from pathlib import Path
import socket
import time


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['status','shot','key','text','quit'])
    parser.add_argument('value',nargs='?',default='')
    parser.add_argument('--state',default='build/linux/qa-direct-running.json')
    args=parser.parse_args()
    project=Path(__file__).resolve().parents[1];build=project/'build'
    state=Path(args.state).resolve()
    if build not in state.parents:parser.error('state must be within this project build directory')
    data=json.loads(state.read_text())
    sock=Path(data['qmp_socket'])
    if not sock.name=='qmp.sock' or not (sock.parent.name.startswith(('void-linux-','voidkernel-')) or (sock.parent.parent.name.startswith('void-acceptance-') and sock.parent.name in ('baseline','install','installed','restore','recovered'))):
        parser.error('unrecognized task runtime socket')
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as connection:
        connection.settimeout(10);connection.connect(str(sock));stream=connection.makefile('rwb')
        json.loads(stream.readline())
        def request(name,arguments=None):
            stream.write(json.dumps(dict(execute=name,arguments=arguments or {})).encode()+b'\n');stream.flush()
            while True:
                line=stream.readline()
                if not line:raise RuntimeError('QEMU connection closed')
                response=json.loads(line)
                if 'error' in response:raise RuntimeError(response['error'])
                if 'return' in response:return response['return']
        request('qmp_capabilities')
        def keys(codes):
            request('send-key',{'keys':[dict(type='qcode',data=code) for code in codes], 'hold-time':40})
            time.sleep(.07)
        if args.action=='status':print(json.dumps(request('query-status')))
        elif args.action=='shot':
            target=(project/(args.value or 'build/linux/evidence/guest.png')).resolve()
            if build not in target.parents:parser.error('screenshot must stay under build/')
            target.parent.mkdir(parents=True,exist_ok=True)
            request('screendump',dict(filename=str(target),format='png'));print(target)
        elif args.action=='key':keys(args.value.split('+'))
        elif args.action=='text':
            plain={' ':'spc','\n':'ret','/':'slash','.':'dot','-':'minus','=':'equal',',':'comma',
                   ';':'semicolon',"'":'apostrophe','[':'bracket_left',']':'bracket_right','\\':'backslash',chr(96):'grave_accent'}
            shifted={':':'semicolon','"':'apostrophe','_':'minus','+':'equal','!':'1','@':'2','#':'3','$':'4',
                     '%':'5','^':'6','&':'7','*':'8','(':'9',')':'0','<':'comma','>':'dot','?':'slash','|':'backslash','~':'grave_accent'}
            for ch in args.value:
                if ch in shifted:keys(['shift',shifted[ch]])
                elif ch.isascii() and ch.isupper():keys(['shift',ch.lower()])
                elif ch in plain:keys([plain[ch]])
                elif ch.isascii() and ch.isalnum():keys([ch])
                else:parser.error('input currently supports printable ASCII and newline only')
        else:request('quit')


if __name__=='__main__':main()
