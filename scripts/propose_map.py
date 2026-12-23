"""Conservatively propose exact, case-insensitive bone-name matches."""
import json
import sys
from pathlib import Path


def main(source_path, target_path, output_path):
    source = json.loads(Path(source_path).read_text(encoding="utf-8"))
    target = json.loads(Path(target_path).read_text(encoding="utf-8"))
    if len(source["armatures"]) != 1 or len(target["armatures"]) != 1:
        raise ValueError("Each inventory must contain exactly one armature")
    source_arm = source["armatures"][0]
    target_arm = target["armatures"][0]
    names = {b["name"].casefold(): b["name"] for b in target_arm["bones"]}
    groups = sorted({g["name"] for m in source["meshes"] for g in m["groups"] if g["weighted_vertices"]})
    mapping = {name: names.get(name.casefold()) for name in groups}
    output = {
        "source_armature": source_arm["name"],
        "target_armature": target_arm["name"],
        "mapping": mapping,
    }
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(f"Wrote {path}: {sum(v is None for v in mapping.values())} unresolved of {len(mapping)} weighted groups")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("Usage: python propose_map.py SOURCE.json TARGET.json OUTPUT.json")
    main(*sys.argv[1:])
