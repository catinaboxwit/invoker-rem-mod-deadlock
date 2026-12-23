"""Make the smallest Test.42 revision: stop shipping the global ability table."""
import copy,json,shutil
from pathlib import Path
from runtime_common import ROOT
p=copy.deepcopy(json.loads((ROOT/'config/runtime_v42_plan.json').read_text()));p.update(version='0.1.0-runtime-test.43-cosmetic-package',base='staging/v42_compiled',payload='staging/v43_compiled',game=str(ROOT/'staging/v43_compiled'),content=p['content'],native_patches=[],seeds=[],compile_sources=[],removed_resources=['scripts/abilities.vdata_c'],packaging_only=True,authoring_source_plan='config/runtime_v42_plan.json');base=ROOT/p['base'];out=ROOT/p['payload'];excluded=set(p['removed_resources']);expected={f.relative_to(base).as_posix() for f in base.rglob('*') if f.is_file()}-excluded
out.mkdir(parents=True,exist_ok=True)
for name in sorted(expected):
 target=out/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(base/name,target)
assert {f.relative_to(out).as_posix() for f in out.rglob('*') if f.is_file()}==expected
(ROOT/'config/runtime_v43_plan.json').write_text(json.dumps(p,indent=2));print('STAGED',len(expected),'unchanged Test.42 assets; removed only',sorted(excluded))
