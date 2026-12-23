"""Pack compiled override resources into a single-file VPK and DMM import ZIP.

No upload, install, or publication occurs. Source files are never a substitute
for compiled resources. Use only after the compiler has produced the model.
"""
import argparse
import hashlib
import json
import struct
import zipfile
import zlib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MODEL='models/heroes_wip/familiar/familiar_wip.vmdl_c'

def pack(directory,output,required_model=MODEL):
    entries=[]
    for file in sorted(directory.rglob('*')):
        if not file.is_file():continue
        relative=file.relative_to(directory).as_posix()
        if not relative.endswith('_c'):raise ValueError(f'Only compiled resources belong in the payload: {relative}')
        entries.append((relative,file.read_bytes()))
    if required_model is not None and required_model not in {n for n,_ in entries}:raise ValueError(f'Missing compiled hero override: {required_model}')
    by_extension={}
    offset=0
    for name,content in entries:
        path=Path(name)
        extension=path.suffix[1:]
        folder=path.parent.as_posix()
        by_extension.setdefault(extension,{}).setdefault(folder,[]).append((path.stem,content,offset))
        offset+=len(content)
    tree=bytearray()
    def string(value):tree.extend(value.encode('utf-8')+b'\0')
    for extension,folders in sorted(by_extension.items()):
        string(extension)
        for folder,files in sorted(folders.items()):
            string(folder if folder!='.' else ' ')
            for stem,content,position in files:
                string(stem)
                tree.extend(struct.pack('<IHHIIH',zlib.crc32(content)&0xffffffff,0,0x7fff,position,len(content),0xffff))
            string('')
        string('')
    string('')
    output.parent.mkdir(parents=True,exist_ok=True)
    # VPK v2 includes checksums for the tree and complete directory file.
    digest=hashlib.md5()
    with output.open('wb') as stream:
        header=struct.pack('<IIIIIII',0x55aa1234,2,len(tree),offset,0,48,0)
        stream.write(header)
        digest.update(header)
        stream.write(tree)
        digest.update(tree)
        for _,content in entries:
            stream.write(content)
            digest.update(content)
        other=hashlib.md5(tree).digest()+hashlib.md5(b'').digest()
        stream.write(other)
        digest.update(other)
        stream.write(digest.digest())
    return [{'path':name,'sha256':hashlib.sha256(content).hexdigest(),'bytes':len(content)} for name,content in entries]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiled',type=Path,default=ROOT/'staging/compiled')
    parser.add_argument('--version',default='0.1.0-alpha.1')
    args=parser.parse_args()
    if not args.compiled.is_dir():parser.error('No compiled output directory exists. Run CSDK 13 compilation and the dependency staging step first.')
    if not args.version or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-' for c in args.version):parser.error('Unsafe version string')
    output=ROOT/'dist'/('young_invoker_rem_'+args.version+'.vpk')
    try:manifest=pack(args.compiled,output)
    except ValueError as error:parser.error(str(error))
    archive=output.with_suffix('.zip')
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as bundle:
        bundle.write(output,output.name)
    metadata={'version':args.version,'vpk':str(output),'dmm_import_zip':str(archive),'resources':manifest,
              'published':False,'public_release_ready':False,'note':'Private candidate only. Complete the documented in-game and publishing gates before sharing.'}
    output.with_suffix('.manifest.json').write_text(json.dumps(metadata,indent=2))
    print(archive)

if __name__=='__main__':main()
