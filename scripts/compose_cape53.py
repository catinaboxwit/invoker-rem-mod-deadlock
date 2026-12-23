from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path('assets/rigged/previews');w,h=540,600;im=Image.new('RGB',(1080,1300),(30,30,30));draw=ImageDraw.Draw(im);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',25);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
for row,label in enumerate(('back','run')):
 for col,phase in enumerate(('before','after')):
  src=Image.open(root/f'v53_{phase}_{label}.png').convert('RGB').resize((w,h),Image.Resampling.LANCZOS);im.paste(src,(col*w,36+row*632));draw.text((col*w+12,7+row*632),('Build 52' if phase=='before' else 'Build 53')+(' - standing' if row==0 else ' - running'),fill='white',font=font)
draw.text((12,1274),'Compiled geometry in Blender; offline cloth approximation. In-game testing still needed.',fill=(215,215,215),font=small);im.save(root/'v53_cape_ribbon_comparison.png')
