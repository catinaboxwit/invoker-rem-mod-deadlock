import json,zipfile,hashlib
from pathlib import Path
r=json.loads(Path('reports/v22_package_audit.json').read_text());p=Path('dist')/('young_invoker_rem_'+r['version']+'.zip')
print(json.dumps({'resources':r['compiled_resources'],'passed':r['passed'],'zip':str(p.resolve()),'zip_bytes':p.stat().st_size,'vpk_sha256':r['vpk_sha256'],'missing_dependencies':r['missing_dependencies']},indent=2))
assert r['compiled_resources']==2155
with zipfile.ZipFile(p) as z:assert len(z.namelist())==1;assert hashlib.sha256(z.read(z.namelist()[0])).hexdigest()==r['vpk_sha256']
print('FINAL ZIP CONFIRMED')
