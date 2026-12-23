"""Generate compile descriptors for the authored runtime action library."""
import copy
import json
import subprocess
from runtime_common import ROOT,parse_kv3,save
CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
VPK=r'F:\SteamLibrary\steamapps\common\Deadlock\game\citadel\pak01_dir.vpk'
references=ROOT/'assets/rem/runtime_clip_templates'
references.mkdir(exist_ok=True)
templates={}
for name in ['weapon_stand_idle','weapon_run_n','shoot_idle','ability_stand_cast','ability_hit_the_sack_toss','knockdown_small','jump_ground']:
    path=references/(name+'.vnmclip')
    if not path.exists():
        run=subprocess.run([str(CLI),'-i',VPK,'-f',f'models/heroes_wip/familiar/clips/{name}.vnmclip_c','-d','-o',str(path)],capture_output=True,text=True,encoding='utf-8',errors='replace')
        assert path.exists(),(name,run.stdout[-500:])
    templates[name]=parse_kv3(path.read_text())
rows=json.loads((ROOT/'reports/runtime_action_export.json').read_text())
for row in rows:
    name=row['clip']
    template='weapon_stand_idle'
    if name.startswith('run_'):template='weapon_run_n'
    if name.startswith('ranged_'):template='shoot_idle'
    if name=='cast_stand':template='ability_stand_cast'
    if name=='cast_sack':template='ability_hit_the_sack_toss'
    if name=='damage_heavy':template='knockdown_small'
    if name=='double_jump':template='jump_ground'
    doc=copy.deepcopy(templates[template])
    doc['m_sourceFilename']=f'models/invoker_rem/clips/{name}.dmx'
    doc['m_animationSkeletonName']='models/heroes_wip/familiar/familiar.vnmskel'
    if name.startswith('face_') or name in ('idle','orbs') or name.startswith('run_'):
        doc['m_additiveType']='None'
    if name.startswith('face_') or name=='orbs':doc['m_eventTracks']=[]
    save(ROOT/f'staging/content/models/invoker_rem/clips/{name}.vnmclip',doc)
print('PREPARED',len(rows),'runtime clip descriptors; original animation event tracks retained where applicable')
if (ROOT/'config/runtime_recovery.json').exists():
    # Prop/finger layers must not overwrite facial channels from body actions.
    import importlib.util
    spec=importlib.util.spec_from_file_location('dmxdata',ROOT/'tools/BlenderSource2Tools/io_scene_valvesource2/datamodel.py')
    dm=importlib.util.module_from_spec(spec);spec.loader.exec_module(dm)
    for name,source in [('claw','idle'),('dragon_idle','dragon_idle'),('dragon_move','dragon_move')]:
        path=ROOT/f'staging/content/models/invoker_rem/clips/{name}.dmx'
        data=dm.load(str(ROOT/f'staging/content/models/invoker_rem/clips/{source}.dmx'))
        for element in data.elements:
            if element.type=='DmeChannelsClip':
                element['channels'][:]=[c for c in element['channels'] if c.get('toAttribute')!='flexWeight']
        data.write(str(path),'binary',9)
        doc=parse_kv3((ROOT/f'staging/content/models/invoker_rem/clips/{source}.vnmclip').read_text())
        doc['m_sourceFilename']=f'models/invoker_rem/clips/{name}.dmx';doc['m_additiveType']='None';doc['m_eventTracks']=[]
        save(ROOT/f'staging/content/models/invoker_rem/clips/{name}.vnmclip',doc)
