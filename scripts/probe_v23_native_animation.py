import sys,importlib.util
from pathlib import Path
sys.path.insert(0,'scripts');from runtime_common import ROOT
s=importlib.util.spec_from_file_location('dm',ROOT/'tools/BlenderSource2Tools/io_scene_valvesource2/datamodel.py');dm=importlib.util.module_from_spec(s);s.loader.exec_module(dm)
d=dm.load(str(ROOT/'assets/rem/v9_clip_templates/weapon_run_n.dmx'))
for e in d.elements:
 if e.type in ['DmeModel','DmeChannelsClip','DmeAnimationList']:print(e.type,e.name,list(e.keys()))
cc=next(e for e in d.elements if e.type=='DmeChannelsClip');print([(c['toElement'].name,c['toAttribute'],len(c['log']['layers'][0]['values']),list(c['log']['layers'][0].keys())) for c in cc['channels']][:8]);m=next(e for e in d.elements if e.type=='DmeModel');print('joints',len(m['jointList']),[j.name for j in m['jointList']][:10]);print('frames',dict(cc['timeFrame']));print('root',d.root.type,d.root.keys());print('time',cc['channels'][0]['log']['layers'][0]['times'][:3]);print('elementtype',m['jointList'][0].type)
