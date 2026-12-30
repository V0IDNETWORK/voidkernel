"""Seed newly linked untrusted PE/COFF and FDT parsers with valid local material."""
from pathlib import Path
import shutil
import struct

pe = Path('build/fuzz/pe-corpus');pe.mkdir(parents=True,exist_ok=True)
for source in Path('build/fuzz/winapps').glob('*'):
    if source.suffix in ('.exe','.dll'):shutil.copyfile(source,pe/source.name)
fdt=Path('build/fuzz/fdt-corpus');fdt.mkdir(parents=True,exist_ok=True)
strings=b'#address-cells\0#size-cells\0reg\0timebase-frequency\0'
def be(*values):return struct.pack('>'+'I'*len(values),*values)
def node(name):
    value=name.encode()+b'\0'
    return be(1)+value+b'\0'*((-len(value))%4)
def prop(name,value):return be(3,len(value),strings.index(name.encode()+b'\0'))+value+b'\0'*((-len(value))%4)
body=(node('')+prop('#address-cells',be(2))+prop('#size-cells',be(2))+
      node('memory@40000000')+prop('reg',struct.pack('>QQ',0x40000000,128*1024*1024))+be(2)+
      node('cpus')+prop('timebase-frequency',be(10000000))+be(2)+be(2,9))
offset=56;end=offset+len(body)
header=be(0xd00dfeed,end+len(strings),offset,end,40,17,16,0,len(strings),len(body))
(fdt/'virt-memory.dtb').write_bytes(header+b'\0'*16+body+strings)
