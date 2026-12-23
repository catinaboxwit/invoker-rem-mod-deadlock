from pathlib import Path
p=Path('scripts/stage_claw_motion_v23.py');s=p.read_text().replace('runtime_v23_plan','runtime_v24_plan').replace('v23_compiled','v24_compiled').replace('v23_review','v24_review').replace('v23_staging','v24_staging');Path('scripts/stage_book_idle_v24.py').write_text(s)
