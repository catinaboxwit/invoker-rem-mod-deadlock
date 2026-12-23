"""Compile the Build 91 belt, bow and shirt assets; staging preserves90 physics except front-bow spatial scaling."""
import json
import re
import subprocess
from pathlib import Path
from runtime_common import ROOT

p = json.loads((ROOT / 'config/runtime_v91_plan.json').read_text())
sdk = ROOT.parent / 'tools/Reduced_CSDK_13'
log = ROOT / 'reports/build91/compile_hero.log'
with log.open('w') as f:
    result = subprocess.run([str(sdk / 'game/bin/win64/resourcecompiler.exe'), '-i',
                             str(Path(p['content']) / p['hero_model']), '-game',
                             str(sdk / 'game/citadel'), '-nop4', '-fshallow'],
                            stdout=f, stderr=subprocess.STDOUT)
text = log.read_text(errors='replace')
assert result.returncode == 0 and '0 failed' in text and not re.search(r'RESOURCE COMPILE ERROR:|accessviolation|loses value information', text, re.I), text[-6000:]
assert (Path(p['game']) / (p['hero_model'] + '_c')).exists()
print('COMPILED91 hero')
