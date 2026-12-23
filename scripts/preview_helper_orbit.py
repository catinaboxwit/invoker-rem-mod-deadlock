"""Assemble the rendered mathematical orbit review; this is not a live game capture."""
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
frames = [Image.open(file).convert('RGB') for file in sorted((ROOT/'assets/rigged/previews/orbit').glob('*.png'))]
assert len(frames)==15
frames[0].save(ROOT/'assets/rigged/previews/helper_orbit.gif',save_all=True,append_images=frames[1:],duration=[330,330,340]*5,loop=0)
print('Saved five-second orbit review GIF')
