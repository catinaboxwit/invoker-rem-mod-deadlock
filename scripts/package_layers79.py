"""Prepare the established integrity-checked packaging workflow for Build79."""
from pathlib import Path
root=Path(__file__).resolve().parents[1]
s=(root/'scripts/package_cape_lengths78.py').read_text().replace('v78','v79').replace('build78','build79').replace('Build78','Build79').replace('BUILD78','BUILD79')
s=s.replace("assert audit['cape_and_guards_exact77']\nassert audit['upper_back_fit_improved']","assert audit['shirt_source_and_morphs_exact78']\nassert audit['depth_only_cape_changes']\nassert all(x['reversed_samples']==0 for x in audit['layer_order_dense_grid'].values())")
s=s.replace("'base_build': 77","'base_build': 78").replace('unchanged_build77_resources','unchanged_build78_resources')
a=s.index("readme = ");b=s.index("site = ROOT",a)
s=s[:a]+'''readme = ('YOUNG INVOKER FOR REM - BUILD79: ORDERED CAPE GUARDS\\n'
 'Based on78. Body outward order: short, long, rear yellow ribbon.\\n'
 'Local depth corrections preserve Y/Z, topology, UV and skin weights.\\n'
 'Attachment corrections <=1.6cm; deeply reversed curls need up to\\n'
 '10cm short and17cm long local corrections. The shirt78 recess is intact.\\n'
 'Replaces six old reversed barriers with59 torso-mounted rounded\\n'
 'capsule separators. Rear ribbon has its own collision mask.\\n'
 'Basis: stock Pocket, Warden, Geist, Lash, Yamato, Mirage, Infernus,\\n'
 'Kelvin use body-mounted rounded cloth guards. The ordered pair masks\\n'
 'are a custom adaptation, not stock fabric self-collision.\\n'
 'Rest overlap grid and189 skeletal poses checked. Native moving cloth\\n'
 'has not been tested here; complete clipping prevention is not guaranteed.\\n'
 'Close Deadlock, disable older versions, import this ZIP and restart.\\n'
 'Use young_invoker_rem_build79.vpk if asked. Disable/restart to uninstall.\\n'
 'No automatic installation/publication. Assets: Valve; book strap\\n'
 'adapted from Rem & Relaxation.\\n').replace('\\n','\\r\\n').encode('utf8')
'''+s[b:]
(root/'scripts/package_cape_lengths79.py').write_text(s)
