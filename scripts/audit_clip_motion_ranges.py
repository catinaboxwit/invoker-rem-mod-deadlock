"""Measure local joint rotation ranges from compiled glTF clips, without interpolation."""
import itertools,json,math,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BONES=['pelvis','spine_0','spine_1','spine_2','spine_3','neck_0','head','arm_upper_L','arm_upper_R','arm_lower_L','arm_lower_R','leg_upper_L','leg_upper_R','leg_lower_L','leg_lower_R','ankle_L','ankle_R']

def inspect(tag,filename):
    path=ROOT/'assets/compiled_review'/filename;doc=json.loads(path.read_text())
    buffers=[(path.parent/b['uri']).read_bytes() for b in doc['buffers']]
    def accessor(index):
        a=doc['accessors'][index];v=doc['bufferViews'][a['bufferView']]
        count={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
        assert a['componentType']==5126
        start=v.get('byteOffset',0)+a.get('byteOffset',0);stride=v.get('byteStride',4*count)
        return [struct.unpack_from('<'+'f'*count,buffers[v['buffer']],start+i*stride) for i in range(a['count'])]
    result={}
    for animation in doc.get('animations',[]):
        name=animation['name'].replace('\\','/').split('/')[-1]
        if not any(n in name for n in ('weapon_run_n','weapon_stand_idle','double_jump','jump_ground','shoot_idle','ranged_01')):continue
        joints={};duration=0
        for channel in animation['channels']:
            target=channel['target'];bone=doc['nodes'][target['node']].get('name')
            sampler=animation['samplers'][channel['sampler']]
            duration=max(duration,max(x[0] for x in accessor(sampler['input'])))
            if bone not in BONES or target['path']!='rotation':continue
            values=accessor(sampler['output']);values=[tuple(x/math.sqrt(sum(y*y for y in q)) for x in q) for q in values]
            worst=max(2*math.acos(min(1,abs(sum(x*y for x,y in zip(a,b))))) for a,b in itertools.combinations(values,2)) if len(values)>1 else 0
            joints[bone]=round(math.degrees(worst),3)
        result[name]={'duration_s':duration,'local_rotation_range_degrees':joints}
    return result

if __name__=='__main__':
    result={tag:inspect(tag,name) for tag,name in [('stock','v8_stock_motion.gltf'),('v9','v9_persona_motion.gltf'),('v10','v10_persona_motion.gltf')]}
    (ROOT/'reports/clip_motion_ranges.json').write_text(json.dumps(result,indent=2))
    print(json.dumps(result,indent=2))
