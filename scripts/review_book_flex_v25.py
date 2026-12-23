"""Sample the compiled native translation driver and preview the same book idle."""
import bpy,json,math,sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'scripts/review_open_book_v24.py').read_text();prefix=source.split('checks=[]')[0].replace('v24_open_book','v25_open_book').replace('v24_named_open_book','v25_named_open_book');exec(prefix,globals())
old_apply=apply
def apply():
 old_apply();local=native_pose('tail_7').inverted()@native_pose('tail_8');z=local.translation.z/.0254;weights=[max(0.,min(1.,z-(40+i))) for i in range(8)]
 for name,w in zip(opening['morphs'],weights):book.data.shape_keys.key_blocks[name].value=w
 bpy.context.view_layer.update();return z,weights
suffix='checks=[]'+source.split('checks=[]',1)[1];suffix=suffix.replace('v24_pose_review.json','v25_pose_review.json').replace('v24_book_','v25_book_').replace('v24_upward_claw','v25_upward_claw').replace("'guide_angle'","'guide_local_z_source_units'").replace("'passed':True,","'passed':True,'control_route':'native_ModelBoneFlexDriver_TZ',")
suffix=suffix.replace('config/v25_upward_claw.json','config/v24_upward_claw.json')
exec(suffix,globals())
