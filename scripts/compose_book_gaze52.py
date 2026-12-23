from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path('assets/rigged/previews');w=570;bookh=630;orbw=380;orbh=308;im=Image.new('RGB',(1140,1046),(33,33,33));d=ImageDraw.Draw(im);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',25);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17)
for i,(file,label) in enumerate([('v52_before_book_carry.png','Previous book'),('v52_after_book_carry.png','Build 52 - book at 80% size')]):
 source=Image.open(root/file).convert('RGB').resize((w,bookh),Image.Resampling.LANCZOS);im.paste(source,(i*w,42));d.text((i*w+14,9),label,font=font,fill='white')
for i,(file,label) in enumerate([('v52_orb_camera_lag_00.png','Camera turns'),('v52_orb_camera_lag_07.png','After 0.12 s'),('v52_orb_camera_lag_30.png','After 0.50 s')]):
 source=Image.open(root/file).convert('RGB').resize((orbw,orbh),Image.Resampling.LANCZOS);im.paste(source,(i*orbw,714));d.text((i*orbw+14,682),label,font=font,fill='white')
d.text((14,1026),'Blender reconstructions; camera binding and final floor clearance need in-game confirmation.',font=small,fill=(215,215,215));im.save(root/'v52_book_camera_comparison.png')
