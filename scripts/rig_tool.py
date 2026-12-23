"""Blender CLI: inventory armatures and mesh weights, or apply a reviewed map."""
import argparse
import json
import sys
from pathlib import Path

import bpy


def args():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    inv = sub.add_parser("inventory")
    inv.add_argument("--output", required=True)
    apply = sub.add_parser("apply")
    apply.add_argument("--map", required=True)
    apply.add_argument("--output", required=True)
    apply.add_argument("--report", required=True)
    return parser.parse_args(sys.argv[sys.argv.index("--") + 1:])


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def inventory(path):
    result = {"file": bpy.data.filepath, "armatures": [], "meshes": []}
    for arm in sorted((o for o in bpy.data.objects if o.type == "ARMATURE"), key=lambda o: o.name):
        result["armatures"].append({
            "name": arm.name,
            "bones": [{
                "name": b.name,
                "parent": b.parent.name if b.parent else None,
                "head": list(arm.matrix_world @ b.head_local),
                "tail": list(arm.matrix_world @ b.tail_local),
            } for b in arm.data.bones],
        })
    for mesh in sorted((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: o.name):
        counts = {g.index: 0 for g in mesh.vertex_groups}
        for vertex in mesh.data.vertices:
            for assignment in vertex.groups:
                if assignment.weight > 0:
                    counts[assignment.group] = counts.get(assignment.group, 0) + 1
        result["meshes"].append({
            "name": mesh.name,
            "vertices": len(mesh.data.vertices),
            "groups": [{"name": g.name, "weighted_vertices": counts[g.index]} for g in mesh.vertex_groups],
            "armature_modifiers": [m.object.name for m in mesh.modifiers if m.type == "ARMATURE" and m.object],
        })
    write_json(path, result)
    print(f"Wrote inventory: {path}")


def apply_map(map_path, output, report_path):
    config = json.loads(Path(map_path).read_text(encoding="utf-8"))
    source = bpy.data.objects.get(config["source_armature"])
    target = bpy.data.objects.get(config["target_armature"])
    if not source or source.type != "ARMATURE" or not target or target.type != "ARMATURE":
        raise ValueError("Source and target armature object names must exist in the scene")
    mapping = config["mapping"]
    target_bones = set(target.data.bones.keys())
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and (
        o.parent == source or any(m.type == "ARMATURE" and m.object == source for m in o.modifiers)
    )]
    if not meshes:
        raise ValueError("No meshes are parented or armature-modified to the source armature")
    errors = []
    for mesh in meshes:
        weighted = {g.index for v in mesh.data.vertices for g in v.groups if g.weight > 0}
        for group in mesh.vertex_groups:
            if group.index in weighted and (group.name not in mapping or mapping[group.name] is None):
                errors.append(f"{mesh.name}: unmapped weighted group {group.name}")
            elif group.index in weighted and mapping[group.name] not in target_bones:
                errors.append(f"{mesh.name}: target bone missing for {group.name}: {mapping[group.name]}")
    if errors:
        write_json(report_path, {"errors": errors})
        raise ValueError("Mapping incomplete; see report")
    report = {"meshes": [], "source_armature": source.name, "target_armature": target.name}
    for mesh in meshes:
        # Snapshot assignments before modifying vertex group indices.
        weights = []
        group_names = {g.index: g.name for g in mesh.vertex_groups}
        for vertex in mesh.data.vertices:
            merged = {}
            for assignment in vertex.groups:
                if assignment.weight <= 0:
                    continue
                bone = mapping[group_names[assignment.group]]
                merged[bone] = merged.get(bone, 0.0) + assignment.weight
            total = sum(merged.values())
            weights.append({bone: value / total for bone, value in merged.items()} if total else {})
        for group in list(mesh.vertex_groups):
            mesh.vertex_groups.remove(group)
        groups = {name: mesh.vertex_groups.new(name=name) for name in sorted({k for v in weights for k in v})}
        for index, vertex_weights in enumerate(weights):
            for bone, weight in vertex_weights.items():
                groups[bone].add([index], weight, "REPLACE")
        for modifier in mesh.modifiers:
            if modifier.type == "ARMATURE" and modifier.object == source:
                modifier.object = target
        if not any(m.type == "ARMATURE" and m.object == target for m in mesh.modifiers):
            modifier = mesh.modifiers.new("Rem armature", "ARMATURE")
            modifier.object = target
        if mesh.parent == source:
            world = mesh.matrix_world.copy()
            mesh.parent = target
            mesh.matrix_world = world
        report["meshes"].append({"name": mesh.name, "vertices": len(weights), "unweighted_vertices": sum(not w for w in weights), "target_groups": sorted(groups)})
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output.resolve()))
    write_json(report_path, report)
    print(f"Saved {output} and {report_path}")


if __name__ == "__main__":
    options = args()
    if options.command == "inventory":
        inventory(options.output)
    else:
        apply_map(options.map, options.output, options.report)
