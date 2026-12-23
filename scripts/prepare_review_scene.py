"""Frame and pack the current rigged scene for review in Blender."""
import bpy
from mathutils import Vector


def prepare():
    rig = bpy.data.objects.get('Rem_Rig')
    if rig:
        rig.show_in_front = False
    camera = bpy.data.objects.get('Review camera')
    if camera:
        rotation = camera.rotation_euler.to_quaternion()
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type == 'VIEW_3D':
                    space = area.spaces.active
                    space.shading.type = 'MATERIAL'
                    space.region_3d.view_location = Vector((0, 0, 0.72))
                    space.region_3d.view_distance = 2.4
                    space.region_3d.view_rotation = rotation
                    space.region_3d.view_perspective = 'ORTHO'
    preview = bpy.data.collections.get('Preview lighting and cameras')
    if preview:
        for obj in preview.objects:
            obj.hide_set(True)
    bpy.ops.object.select_all(action='DESELECT')
    body = bpy.data.objects.get('Invoker_Body')
    if body:
        body.select_set(True)
        bpy.context.view_layer.objects.active = body
    bpy.ops.file.pack_all()


if __name__ == '__main__':
    prepare()
    if bpy.data.filepath:
        bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath)
