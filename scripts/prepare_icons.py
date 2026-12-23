"""Fit user-supplied icon art to the installed Rem texture dimensions."""
from pathlib import Path
import json
from PIL import Image,ImageOps
ROOT=Path(__file__).resolve().parents[1]
target=ROOT/'staging/content/panorama/images/heroes'
target.mkdir(parents=True,exist_ok=True)
references=ROOT/'assets/rem/icon_reference/panorama/images/heroes'
sources={'card':'SIZEDkid-invoker-keyart.png','card_critical':'SIZEDkid-invoker-keyart.png',
         'card_gloat':'SIZEDkid-invoker-keyart.png','vertical':'SIZEDkid-invoker-keyart.png',
         'sm':'Acolyte_of_the_Lost_Arts_Invoker_icon.png','mm':'Acolyte_of_the_Lost_Arts_Invoker_minimap_icon.png'}
rows=[]
for slot,filename in sources.items():
    size=Image.open(references/f'familiar_{slot}_psd.png').size
    image=Image.open(ROOT/'Icons'/filename).convert('RGBA')
    if slot=='sm':image=ImageOps.fit(image,size,Image.Resampling.LANCZOS,centering=(.5,.35))
    else:
        image=ImageOps.contain(image,size,Image.Resampling.LANCZOS)
        canvas=Image.new('RGBA',size)
        canvas.alpha_composite(image,((size[0]-image.width)//2,(size[1]-image.height)//2))
        image=canvas
    image.save(target/f'familiar_{slot}.png')
    rows.append({'source':filename,'slot':slot,'size':size,
                 'compiled_source':f'panorama/images/heroes/familiar_{slot}_png.vtex_c',
                 'override':f'panorama/images/heroes/familiar_{slot}_psd.vtex_c'})
header='<!-- kv3 encoding:text:version{e21c7f3c-8a33-41c5-9977-a76d3a32aa0d} format:generic:version{7412167c-06e9-4698-aff2-e63eb59037e7} -->'
(ROOT/'staging/content/panorama/image_compiler.vdata').write_text(header+'\n{\n generic_data_type = "panorama_image_list"\n image_list = [\n'+''.join('  panorama:"file://{images}/heroes/familiar_'+slot+'.png",\n' for slot in sources)+' ]\n}\n')
(ROOT/'config/runtime_icons.json').write_text(json.dumps(rows,indent=2))
print('PREPARED',len(rows),'Rem UI textures; original source images unchanged')
