"""Retain accepted procedural book/neck metadata around the new clothing skin."""
import copy,json,shutil
from pathlib import Path
from runtime_common import ROOT,parse_kv3,serialize
from inspect_secondary_motion import read
from kv3_resource_writer import blocks,replace_data
from book_orientation_v44 import metadata_string,replace_metadata_string
from package_dmm import pack
p=json.loads((ROOT/'config/runtime_v49_plan.json').read_text());name=p['hero_model']+'_c';base=ROOT/p['base'];game=Path(p['game']);a=(base/name).read_bytes();b=(game/name).read_bytes();aa=blocks(a)[1];bb=blocks(b)[1];assert len(aa)==len(bb) and [t for t,d in aa]==[t for t,d in bb];olddata=dict(aa)[b'DATA'];newdata=dict(bb)[b'DATA'];oldtext=metadata_string(olddata);newtext=metadata_string(newdata);ma=parse_kv3(oldtext);mb=parse_kv3(newtext);tail=mb['BoneConstraintList'][-1:];assert len(mb['BoneConstraintList'])==len(ma['BoneConstraintList'])+1 and tail[0]['_class']=='COrientConstraint';i=oldtext.index('[',oldtext.index('BoneConstraintList'))+1;depth=1
while depth:depth+=(oldtext[i]=='[')-(oldtext[i]==']');i+=1
prefix=oldtext[:i-1];text=prefix+('' if prefix.rstrip().endswith(',') else ',')+'\n'+serialize(tail[0])+',\n'+oldtext[i-1:];expected=copy.deepcopy(ma);expected['BoneConstraintList'].extend(tail);assert parse_kv3(text)==expected;patched=replace_data(b,replace_metadata_string(newdata,text));(game/name).write_bytes(patched)
old=read(base/name,'DATA');new=read(game/name,'DATA');before=copy.deepcopy(old);after=copy.deepcopy(new);sa=before['m_modelSkeleton'];sb=after['m_modelSkeleton']
for k in sa:
    if k in ('m_boneSphere','m_nFlag'):continue
    for i,n in enumerate(sa['m_boneName']):
        j=sb['m_boneName'].index(n);x=sa[k][i];y=sb[k][j]
        if k=='m_nParent':x=sa['m_boneName'][x] if x>=0 else None;y=sb['m_boneName'][y] if y>=0 else None
        assert x==y,(k,n)
after['m_modelSkeleton']=before['m_modelSkeleton'];after['m_modelInfo']['m_keyValueText']=before['m_modelInfo']['m_keyValueText']
for key in ('m_remappingTable','m_remappingTableStarts'):after[key]=before[key]
assert before==after
payload=ROOT/p['payload'];shutil.copytree(base,payload,dirs_exist_ok=True);shutil.copy2(game/name,payload/name);pack(payload,ROOT/'reports/v49_review.vpk');review=ROOT/'staging/v49_review_game';review.mkdir(exist_ok=True);(review/'gameinfo.gi').write_text((ROOT/'staging/v42_review_game/gameinfo.gi').read_text().replace('v42_compiled','v49_compiled'));(ROOT/'reports/v49_model.json').write_text(json.dumps(new,indent=2));print('STAGED only hero model; exact accepted book/neck/cloth metadata; physics updated')
