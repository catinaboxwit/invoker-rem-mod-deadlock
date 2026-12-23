import json
from pathlib import Path
from facial_data import parse_kv3
ROOT=Path(__file__).resolve().parents[1]
HEADER='<!-- kv3 encoding:text:version{e21c7f3c-8a33-41c5-9977-a76d3a32aa0d} format:generic:version{7412167c-06e9-4698-aff2-e63eb59037e7} -->'
def walk(value):
    if isinstance(value,dict):
        yield value
        for child in value.values():yield from walk(child)
    elif isinstance(value,list):
        for child in value:yield from walk(child)
def serialize(value,level=0):
    indent='\t'*level
    if isinstance(value,dict):return '{\n'+'\n'.join('\t'*(level+1)+k+' = '+serialize(v,level+1) for k,v in value.items())+'\n'+indent+'}'
    if isinstance(value,list):return '[\n'+'\n'.join('\t'*(level+1)+serialize(v,level+1)+',' for v in value)+'\n'+indent+']'
    return json.dumps(value,ensure_ascii=False)
def save(path,doc):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(HEADER+'\n'+serialize(doc)+'\n',encoding='utf-8')
