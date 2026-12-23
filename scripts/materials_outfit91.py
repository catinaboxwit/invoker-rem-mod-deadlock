"""Use explicit mask pixels for the new leather/gold materials."""
import re,json
from pathlib import Path
from PIL import Image
from outfit91_common import loadplan
def finish(content,p):
    folder=content/'materials/models/invoker_rem/outfit91';folder.mkdir(exist_ok=True)
    Image.new('L',(8,8),255).save(folder/'white.png')
    Image.new('L',(8,8),89).save(folder/'gold_roughness.png')
    for name in ('gold','leather'):
        path=content/p['buckle_material' if name=='gold' else 'belt_leather_material'];values=dict(re.findall(r'"([^"\n]+)"\s+"([^"\n]*)"',path.read_text()));values['TextureAmbientOcclusion1']='materials/models/invoker_rem/outfit91/white.png'
        if name=='gold':values.update(TextureMetalness1='materials/models/invoker_rem/outfit91/white.png',TextureRoughness1='materials/models/invoker_rem/outfit91/gold_roughness.png')
        path.write_text('"Layer0"\n{\n'+''.join('\t'+json.dumps(k)+'\t'+json.dumps(v)+'\n' for k,v in values.items())+'}\n')
if __name__=='__main__':
    p=loadplan(91);finish(Path(p['content']),p)
