from pathlib import Path
import json
p=Path('scripts/review_orbit_fx_v22.py');p.write_text(p.read_text().replace('radius 0.045 m circles','radius 0.048 m circles'))
p=Path('reports/v22_orb_pose_review.json');d=json.loads(p.read_text());d['orbit_math']=d['orbit_math'].replace('radius 0.045 m circles','radius 0.048 m circles');p.write_text(json.dumps(d,indent=2))
