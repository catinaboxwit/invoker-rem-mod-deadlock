from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path('assets/rigged/previews');items=[('v50_before_belt_front.png','Previous fit - Build 49'),('v50_after_belt_front.png','Build 50 - separate belt'),('v50_after_belt_only.png','Belt and buckle isolated')]
w,h=570,600;canvas=Image.new('RGB',(w*3,h+78),(33,33,33));draw=ImageDraw.Draw(canvas);font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',25);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',18)
for i,(filename,title) in enumerate(items):
 im=Image.open(root/filename).convert('RGB').resize((w,h),Image.Resampling.LANCZOS);canvas.paste(im,(i*w,48));draw.text((i*w+15,12),title,font=font,fill='white')
draw.text((15,h+56),'Compiled model / Blender preview. Cape uses offline settling; native in-game validation pending.',font=small,fill=(210,210,210));canvas.save(root/'v50_separate_belt_comparison.png')
