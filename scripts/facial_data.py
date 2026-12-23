"""Read exported KV3 facial references and evaluate the persona's flex rules."""
import bisect
import json
import re
import struct
from pathlib import Path


def parse_kv3(text):
    if '<!--' in text:
        text=text.split('-->',1)[1]
    tokens=[t for t in re.findall(r'"(?:\\.|[^"\\])*"|//[^\n]*|[{}\[\]=,]|[^\s{}\[\]=,]+',text)
            if not t.startswith('//')]
    index=0

    def value():
        nonlocal index
        token=tokens[index]
        index+=1
        if token=='{':
            result={}
            while tokens[index]!='}':
                if tokens[index]==',':
                    index+=1
                    continue
                key=tokens[index]
                index+=1
                if key.startswith('"'):key=json.loads(key,strict=False)
                assert tokens[index]=='=',(key,tokens[index])
                index+=1
                result[key]=value()
            index+=1
            return result
        if token=='[':
            result=[]
            while tokens[index]!=']':
                if tokens[index]==',':index+=1
                else:result.append(value())
            index+=1
            return result
        if token.endswith(':'):
            return value()
        if ':' in token and token.split(':',1)[1].startswith('"'):
            # KV3 typed strings can have no whitespace after their type tag.
            return json.loads(token.split(':',1)[1],strict=False)
        if token.startswith('"'):return json.loads(token,strict=False)
        if token in ('true','false'):return token=='true'
        if token=='null':return None
        try:return float(token) if any(c in token for c in '.eE') else int(token)
        except ValueError:return token

    return value()


def scene_tracks(document):
    result={}
    for actor in document.get('actors',[]):
        for channel in actor.get('channels',[]):
            for event in channel.get('events',[]):
                if event.get('type')=='flexanimation':
                    for track in event.get('flexanimations',[]):
                        result[track['name']]=track
    return result


def sample_track(samples,time):
    if isinstance(samples,dict):samples=samples.get('samples',[])
    if not samples:return 0.0
    times=[s['time'] for s in samples]
    i=bisect.bisect_right(times,time)-1
    if i<0:return samples[0]['value']
    if i>=len(samples)-1:return samples[-1]['value']
    a,b=samples[i],samples[i+1]
    x=(time-a['time'])/(b['time']-a['time'])
    # The source facial scenes use ease-in/ease-out sample curves. Smoothstep
    # is used here as a bounded approximation, rather than claiming the exact
    # Source choreography spline implementation.
    if 'ease' in a.get('curvetype',''):
        x=x*x*(3-2*x)
    return a['value']+(b['value']-a['value'])*x


def load_references(root):
    metadata=root/'assets/invoker_persona/expressions/morph_metadata.json'
    morph=json.loads(metadata.read_text()) if metadata.exists() else parse_kv3((root/'reports/invoker_morph_block.txt').read_text(encoding='utf-8-sig'))
    scenes={}
    for p in (root/'assets/invoker_persona/expressions/sources/scenes/invoker').glob('*.vcd'):
        name=p.stem.replace('invoker_kidvoker_exp_','').replace('_01','')
        scenes[name]=scene_tracks(parse_kv3(p.read_text(encoding='utf-8-sig')))
    return morph,scenes


def neutral_controls(morph):
    return {c['m_szName']:(0-c['min'])/(c['max']-c['min']) for c in morph['m_FlexControllers']}


def controls_at(morph,scenes,scene,time=0,base=None):
    result=neutral_controls(morph) if base is None else dict(base)
    controllers={c['m_szName']:c for c in morph['m_FlexControllers']}
    for n,track in scenes[scene].items():
        c=controllers[n]
        physical=track.get('min',0)+(track.get('max',1)-track.get('min',0))*sample_track(track,time)
        result[n]=(physical-c['min'])/(c['max']-c['min'])
    return result


def flex_weights(morph,normalized):
    controllers=[c['min']+(c['max']-c['min'])*normalized.get(c['m_szName'],(0-c['min'])/(c['max']-c['min'])) for c in morph['m_FlexControllers']]
    output=[0.0]*len(morph['m_morphDatas'])
    for rule in morph['m_FlexRules']:
        stack=[]
        for operation in rule['m_FlexOps']:
            code,data=operation['m_OpCode'],operation['m_Data']
            if code=='FLEX_OP_FETCH1':stack.append(controllers[data])
            elif code=='FLEX_OP_CONST':stack.append(struct.unpack('<f',struct.pack('<I',data&0xffffffff))[0])
            else:
                b,a=stack.pop(),stack.pop()
                functions={'FLEX_OP_ADD':lambda:a+b,'FLEX_OP_SUB':lambda:a-b,
                           'FLEX_OP_MUL':lambda:a*b,'FLEX_OP_MAX':lambda:max(a,b),'FLEX_OP_MIN':lambda:min(a,b)}
                if code not in functions:raise ValueError(f'Unsupported source flex opcode {code}')
                stack.append(functions[code]())
        if len(stack)!=1:raise ValueError(f'Invalid flex stack: {stack}')
        output[rule['m_nFlex']]=stack[0]
    return {entry['m_name']:output[i] for i,entry in enumerate(morph['m_morphDatas']) if entry['m_name']}


def flex_expressions(morph,physical=False):
    """Create driver expressions using the exact operations found in this model."""
    outputs={}
    for rule in morph['m_FlexRules']:
        stack=[]
        for operation in rule['m_FlexOps']:
            code,data=operation['m_OpCode'],operation['m_Data']
            if code=='FLEX_OP_FETCH1':
                c=morph['m_FlexControllers'][data]
                stack.append(f'c{data}' if physical else f"({c['min']}+{c['max']-c['min']}*c{data})")
            elif code=='FLEX_OP_CONST':stack.append(str(struct.unpack('<f',struct.pack('<I',data&0xffffffff))[0]))
            else:
                b,a=stack.pop(),stack.pop()
                if code=='FLEX_OP_MAX':stack.append(f'max({a},{b})')
                elif code=='FLEX_OP_MIN':stack.append(f'min({a},{b})')
                else:stack.append(f"({a}{ {'FLEX_OP_ADD':'+','FLEX_OP_SUB':'-','FLEX_OP_MUL':'*'}[code]}{b})")
        outputs[rule['m_nFlex']]=stack[0]
    return {entry['m_name']:outputs[i] for i,entry in enumerate(morph['m_morphDatas']) if entry['m_name']}


if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    morph,scenes=load_references(root)
    print('MORPHS',len(morph['m_morphDatas']),sum(bool(x['m_name']) for x in morph['m_morphDatas']))
    print('OPS',sorted({o['m_OpCode'] for r in morph['m_FlexRules'] for o in r['m_FlexOps']}))
    print('CONTROLLERS',[(c['m_szName'],c['min'],c['max']) for c in morph['m_FlexControllers']])
    for name,tracks in scenes.items():
        print(name,'tracks',len(tracks),'start',{n:sample_track(s,0) for n,s in tracks.items() if sample_track(s,0)!=0})
