from pathlib import Path
root=Path(__file__).resolve().parents[1]
t=(root/'scripts/probe_reading_forward97.py').read_text().replace("('invoker_kid_book','case_straps22','case_buckles22')","('invoker_kid_book',)").replace('[0,10,20,30]','[0,20]').replace('[24,30,36]','[30,36]')
t=t.replace("baseline={name:native_pose(name).copy() for name in names};row=","baseline={name:native_pose(name).copy() for name in names};pivot=baseline['iv_book27_root'].translation.copy();axis=Vector((1,0,0));row=")
start=t.index('  for mm in (10,15,20,25,30):');end=t.index('  for name,m in baseline.items():',start)
t=t[:start]+'''  for mm,angle in ((10,0),(15,0),(20,0),(0,5),(0,10),(10,5)):
   delta=parent.to_3x3()@direction*(mm/1000);rot=Matrix.Rotation(math.radians(angle),4,axis)
   for name,mat in baseline.items():
    m=rot@mat;m.translation=pivot+rot.to_3x3()@(mat.translation-pivot)+delta;put(name,m)
   row['trials'].append({'offset_mm':mm,'tilt_degrees':angle,'intersections':measure()})
'''+t[end:]
t=t.replace('reading_forward_probe.json','reading_core_probe.json');(root/'scripts/probe_reading_core97.py').write_text(t)
