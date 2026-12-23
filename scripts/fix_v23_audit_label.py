from pathlib import Path
p=Path('scripts/audit_claw_motion_v23.py');s=p.read_text();s=s.replace("'all_other_2154_test22_resources_byte_identical':True", "'unchanged_test22_resources':len(base-changed_existing)");p.write_text(s)
