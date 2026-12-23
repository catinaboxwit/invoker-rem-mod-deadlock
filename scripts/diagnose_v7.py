import sys,json,re,subprocess,collections
from runtime_common import ROOT,parse_kv3
CLI=ROOT/'tools/cli/Source2Viewer-CLI.exe'
ADDON=ROOT.parent/'tools/Reduced_CSDK_13/game/citadel_addons/invoker_rem'
def decode(raw):
    raw=raw.split('--- Data for block "DATA" ---')[-1]
    raw=re.sub(r'"""(.*?)"""',lambda m:json.dumps(m[1]),raw,flags=re.S)
    return parse_kv3(re.sub(r'#\[.*?\]','[]',raw,flags=re.S))
def compiled(p):return decode(subprocess.check_output([str(CLI),'-i',str(ADDON/p),'-b','DATA'],encoding='utf-8'))
old=decode((ROOT/'reports/runtime_skeleton_data.txt').read_text(encoding='utf-8-sig'))
cur=decode((ROOT/'reports/v7_current_skeleton_data.txt').read_text(encoding='utf-8-sig'))
print('SKELETON',len(old['m_boneIDs']),len(cur['m_boneIDs']))
print('SKELETON DIFFERENCES',[(k, str(old.get(k))[:200],str(cur.get(k))[:200]) for k in cur if old.get(k)!=cur[k]])
mod=compiled('models/heroes_wip/familiar/familiar_wip.vmdl_c')
game=decode((ROOT/'reports/v7_current_model_data.txt').read_text(encoding='utf-8-sig'))
print('MODEL KEYS',list(game))
for k in ('m_animGraph2Refs','m_modelSkeleton'):
    if k!='m_modelSkeleton':print(k,'MOD',mod.get(k),'GAME',game.get(k))
a,b=mod['m_modelSkeleton'],game['m_modelSkeleton']
print('MODEL BONES',len(a['m_boneName']),len(b['m_boneName']), 'addedgame',set(b['m_boneName'])-set(a['m_boneName']))
for n in b['m_boneName']:
    if n not in a['m_boneName']:continue
    i,j=a['m_boneName'].index(n),b['m_boneName'].index(n)
    for k in b:
        if k=='m_boneName':continue
        if a[k][i]!=b[k][j] and k!='m_boneSphere':
            if k=='m_nParent':
                av=a['m_boneName'][a[k][i]] if a[k][i]>=0 else None
                bv=b['m_boneName'][b[k][j]] if b[k][j]>=0 else None
                if av!=bv:print('PARENT DIFF',n,av,bv)
            elif n in ('root_motion','pelvis','leg_upper_L','arm_upper_L'):print('BONE DIFF',n,k,a[k][i],b[k][j])
for label,obj in [('MOD',mod),('GAME',game)]:
    for item in obj.get('m_modelInfo',{}).items():print(label,'INFO',item)
    for text in re.findall('m_keyValueText.*',str(obj)):pass
    print(label,'KV',[(x.get('m_name'),x.get('m_keyValueText')) for x in obj.get('m_modelKeyValues',[])])
sk=compiled('models/heroes_wip/familiar/familiar.vnmskel_c')
for m in sk['m_maskDefinitions']:
    if m['m_ID'] in ('Right_Claw','Dragon_Guides','Invoker_Orbs'):
        w=m['m_primaryWeightList'];print('MASK',m['m_ID'],w.keys(),len(w['m_weights']),list(zip(w.get('m_boneIDs',sk['m_boneIDs']),w['m_weights'])))
(ROOT/'reports/v7_model_compare.json').write_text(json.dumps({'mod':mod,'game':game,'skeleton_current':cur},indent=2))
