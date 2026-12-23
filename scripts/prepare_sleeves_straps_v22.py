"""Isolate test.21 sources and original case texture for sleeve/book refinements."""
import json,shutil,subprocess
from pathlib import Path
from runtime_common import ROOT
from audit_installed_animation import entries,read_entry
SDK=ROOT.parent/'tools/Reduced_CSDK_13';old=json.loads((ROOT/'config/runtime_v21_plan.json').read_text());CONTENT=SDK/'content/citadel_addons/invoker_rem_straps22';GAME=SDK/'game/citadel_addons/invoker_rem_straps22'
if not CONTENT.exists():shutil.copytree(Path(old['content']),CONTENT)
for file in (ROOT/'staging/v21_compiled').rglob('*_c'):
 target=GAME/file.relative_to(ROOT/'staging/v21_compiled');target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(file,target)
plan=dict(old,version='0.1.0-runtime-test.22-orbit-fx-book-straps',content=str(CONTENT),game=str(GAME),base='staging/v21_compiled',native_case_dmx='models/invoker_rem/book22/closed_book_carry.dmx',loose_book_dmx='models/invoker_rem/book22/closed_book_loose.dmx')
(ROOT/'config/runtime_v22_plan.json').write_text(json.dumps(plan,indent=2))
ref=ROOT/'assets/v22_reference';ref.mkdir(parents=True,exist_ok=True)
vpk=Path(r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\addons\686938_pak02_dir.vpk');idx=entries(vpk)
name='models/heroes_wip/familiar/materials/business_accessories_normal_png_16bbe377.vtex_c';p=ref/'strap_normal.vtex_c';p.write_bytes(read_entry(vpk,idx[name]))
image=ref/'strap_normal.png';subprocess.run([str(ROOT/'tools/cli/Source2Viewer-CLI.exe'),'-i',str(p),'-d','-o',str(image)],check=True,capture_output=True);assert image.is_file()
target=CONTENT/'materials/models/invoker_rem/book22/strap_normal.png';target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(image,target)
for name,color,rough,metal in [('case_straps22',[.085,.032,.012],.78,0.),('case_buckles22',[.25,.14,.045],.48,.55)]:
 text='"Layer0"\n{\n "shader" "pbr.vfx"\n "F_USE_NPR_LIGHTING" "1"\n "F_USE_STATUS_EFFECTS_PROXY" "1"\n "F_RENDER_BACKFACES" "1"\n'
 text+=f' "TextureColor1" "[{color[0]} {color[1]} {color[2]} 0]"\n "TextureNormal1" "materials/models/invoker_rem/book22/strap_normal.png"\n "TextureRoughness1" "[{rough} {rough} {rough} 0]"\n "TextureMetalness1" "[{metal} {metal} {metal} 0]"\n "TextureAmbientOcclusion1" "[1 1 1 0]"\n}}\n'
 target=CONTENT/f'models/invoker_rem/{name}.vmat';target.write_text(text)
print('PREPARED',CONTENT)
