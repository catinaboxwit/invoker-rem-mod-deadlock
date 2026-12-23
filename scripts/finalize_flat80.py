"""Attach the actual flat-mesh and guard validation to the package audit input."""
import json
from pathlib import Path
import numpy as np
from runtime_common import ROOT
validation=json.loads((ROOT/'reports/build80/guard_changes_validation.json').read_text());audit=json.loads((ROOT/'reports/v80_content_audit.json').read_text());fe=json.loads((ROOT/'reports/v80_physics.json').read_text())['m_pFeModel'];plane=json.loads((ROOT/'reports/build80/layer_fit.json').read_text())['flat_short_plane'];points=np.array([fe['m_InitPose'][i][:3] for i,n in enumerate(fe['m_CtrlName']) if n.startswith('$cloth_m1p') and 10<=int(n.split('p')[-1])<=25])*.0254;error=float(abs(points[:,0]-plane['anchor_x_m']-plane['slope_x_per_z']*(points[:,2]-(plane['anchor_z_m']-.02))).max());assert error<1e-6
validation['compiled_short_cage_flat_error_m']=error;audit.update(flat_short_mesh_and_cage=True,depth_only_cape_changes=False,short_rigid_downward_translation_cm=2,guard_changes_validation=validation)
(ROOT/'reports/v80_content_audit.json').write_text(json.dumps(audit,indent=2));(ROOT/'reports/build80/guard_changes_validation.json').write_text(json.dumps(validation,indent=2))
