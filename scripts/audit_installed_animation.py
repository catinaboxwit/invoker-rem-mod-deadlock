"""Read-only audit of deployed VPKs and Rem animation path collisions."""
import hashlib,json,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ADDONS=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\addons')

def entries(path):
    with path.open('rb') as stream:
        magic,version,size=struct.unpack('<III',stream.read(12))
        assert magic==0x55aa1234 and version in (1,2)
        header=28 if version==2 else 12
        stream.seek(header);tree=stream.read(size)
    pos=0;result={}
    def string():
        nonlocal pos
        end=tree.index(0,pos);s=tree[pos:end].decode();pos=end+1;return s
    while (ext:=string()):
        while (folder:=string()):
            while (stem:=string()):
                crc,preload,archive,offset,length,end=struct.unpack_from('<IHHIIH',tree,pos)
                assert end==0xffff
                pos+=18;pre=tree[pos:pos+preload];pos+=preload
                name=((folder+'/' if folder!=' ' else '')+stem+'.'+ext).lower()
                result[name]=(archive,offset,length,pre,header+size)
    return result

def read_entry(path,row):
    archive,offset,length,pre,base=row
    file=path if archive==0x7fff else path.with_name(path.name.replace('_dir.vpk',f'_{archive:03}.vpk'))
    with file.open('rb') as stream:
        stream.seek(offset+(base if archive==0x7fff else 0));return pre+stream.read(length)

def main():
    manifest=json.loads((ROOT/'dist/young_invoker_rem_0.1.0-runtime-test.11.manifest.json').read_text())
    tracked={r['path'].lower() for r in manifest['resources']}
    metadata=json.loads((ADDONS/'.dmm.json').read_text())
    active={name:row for row in metadata['mods'].values() if row['enabled'] for name in row['currentVpks']}
    result=[]
    versions={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'dist').glob('young_invoker_rem_*.vpk')}
    for name,mod in active.items():
        file=ADDONS/name;index=entries(file)
        relevant={p for p in index if p in tracked or ('familiar' in p and p.endswith(('.vnmgraph_c','.vnmclip_c','.vnmskel_c')))}
        if not relevant:continue
        digest=hashlib.sha256(file.read_bytes()).hexdigest()
        matches=[n for n,h in versions.items() if h==digest]
        rows=[{'path':p,'sha256':hashlib.sha256(read_entry(file,index[p])).hexdigest()} for p in sorted(relevant)]
        result.append({'installed':str(file),'original_names':mod['originalVpkNames'],'exact_local_package_matches':matches,
                       'bytes':file.stat().st_size,'relevant_entries':rows})
    overlaps={p:[Path(r['installed']).name for r in result if any(e['path']==p for e in r['relevant_entries'])] for p in tracked}
    overlaps={p:v for p,v in overlaps.items() if len(v)>1}
    out={'read_only':True,'packages':result,'tracked_path_collisions':overlaps}
    (ROOT/'reports/installed_animation_audit.json').write_text(json.dumps(out,indent=2))
    print(json.dumps({'read_only':True,'packages':[{k:v for k,v in r.items() if k!='relevant_entries'}|{'relevant_resources':len(r['relevant_entries'])} for r in result],
                      'tracked_path_collisions':overlaps},indent=2))

if __name__=='__main__':main()
