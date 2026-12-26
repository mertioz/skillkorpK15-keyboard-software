"""Recrée uniquement la copie applicative à partir de la version fournie."""
import hashlib
from pathlib import Path
import sys
exe = Path(sys.argv[1]).read_bytes()
if hashlib.sha256(exe).hexdigest() != 'cae399f09e62059e89e568822cfb5f4968ceaf2482f63127bf295a91a0dd3d0b':
    raise ValueError('Version de OemDrv.exe non reconnue.')
for src,dst in [(b'SETUPAPI.dll',b'K15Linux.dll'),(b'HID.DLL',b'K15.DLL')]:
    if len(src)!=len(dst) or exe.count(src+b'\0')!=1:
        raise ValueError('Imports inattendus.')
    exe=exe.replace(src+b'\0',dst+b'\0')
out=Path(__file__).resolve().parents[2]/'.analyse'/'compilation'
out.mkdir(parents=True,exist_ok=True)
(out/'K15.exe').write_bytes(exe)
