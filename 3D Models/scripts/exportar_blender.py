"""Aplica una captura resuelta a una copia del rig de Blender."""

import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


def add_props(props, collection):
    mesh = bpy.data.meshes.new(props.get("name", "Equipo"))
    mesh.from_pydata(props["vertices"], [], props["triangles"])
    obj = bpy.data.objects.new(mesh.name, mesh)
    collection.objects.link(obj)
    for label, color, metallic in (
        ("Estructura", (0.18, 0.20, 0.22, 1), 0.45),
        ("Tapizado", (0.025, 0.027, 0.031, 1), 0),
        ("Acero", (0.45, 0.49, 0.55, 1), 0.65),
    ):
        material = bpy.data.materials.new(label)
        material.use_nodes = True
        shader = material.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = color
        shader.inputs["Metallic"].default_value = metallic
        mesh.materials.append(material)
    for face, material in zip(mesh.polygons, props["materials"]):
        face.material_index = {4: 1, 3: 2}.get(material, 0)

    obj.shape_key_add(name="Base")
    for slot, motion in props["motion"].items():
        vertices = [i for i, vertex_slot in enumerate(props["slots"]) if vertex_slot == int(slot)]

        def add_channel(label, axis, offsets, values):
            channel = obj.shape_key_add(name=f"Parte {slot} · {label}", from_mix=False)
            channel.slider_min = -10
            channel.slider_max = 10
            for i, offset in zip(vertices, offsets):
                channel.data[i].co[axis] += offset
            for i, value in enumerate(values + values[:1], 1):
                channel.value = value
                channel.keyframe_insert(data_path="value", frame=i)

        for axis in range(3):
            add_channel(f"T{axis}", axis, [1] * len(vertices), [f["shift"][axis] for f in motion])
            for source in range(3):
                values = [f["rotation"][axis][source] - int(axis == source) for f in motion]
                if any(abs(v) > 1e-7 for v in values):
                    add_channel(f"R{axis}{source}", axis,
                                [mesh.vertices[i].co[source] for i in vertices], values)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pista", type=Path)
    parser.add_argument("salida", type=Path)
    parser.add_argument("--previa", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    doc = json.loads(args.pista.read_text(encoding="utf8"))
    scene = bpy.context.scene
    rig, = [o for o in scene.objects if o.type == "ARMATURE"]
    rig.animation_data.action = None
    motions = dict(zip(doc["names"], zip(*doc["frames"])))
    pose = [bone for bone in rig.pose.bones if bone.name in motions]
    if len(pose) != len(motions):
        raise ValueError("Los huesos de la pista y el rig no coinciden.")

    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    driven = {ancestor.name for bone in pose for ancestor in (bone, *bone.parent_recursive)}
    for bone in (rig.pose.bones[name] for name in driven):
        for constraint in bone.constraints:
            constraint.mute = True
        bone.rotation_mode = "QUATERNION"

    drivers = rig.animation_data.drivers
    paths = tuple(rig.pose.bones[name].path_from_id() + "." for name in driven)
    for driver in drivers:
        if driver.data_path.startswith(paths):
            driver.mute = True

    targets = {
        bone.name: [Matrix(transform) @ bone.bone.matrix_local for transform in motions[bone.name]]
        for bone in pose
    }
    def parent_pose(bone, frame):
        if bone.name in targets:
            return targets[bone.name][frame]
        if not bone.parent:
            return bone.bone.matrix_local
        return bone.bone.convert_local_to_pose(
            Matrix.Identity(4), bone.bone.matrix_local,
            parent_matrix=parent_pose(bone.parent, frame),
            parent_matrix_local=bone.parent.bone.matrix_local,
        )

    count = len(doc["frames"])
    previous = {}
    for frame in range(count + 1):
        for bone in pose:
            parent = bone.parent
            parent_matrix = (
                parent_pose(parent, frame % count) if parent else Matrix.Identity(4)
            )
            bone.matrix_basis = bone.bone.convert_local_to_pose(
                targets[bone.name][frame % count], bone.bone.matrix_local,
                parent_matrix=parent_matrix,
                parent_matrix_local=parent.bone.matrix_local if parent else Matrix.Identity(4),
                invert=True,
            )
            if bone.name in previous:
                rotation = bone.rotation_quaternion.copy()
                rotation.make_compatible(previous[bone.name])
                bone.rotation_quaternion = rotation
            previous[bone.name] = bone.rotation_quaternion.copy()
            bone.keyframe_insert("location", frame=frame + 1, group=bone.name)
            bone.keyframe_insert("rotation_quaternion", frame=frame + 1, group=bone.name)
    rig.animation_data.action.name = f'{doc["id"]} · {doc["title"]}'
    scene.render.fps = doc["fps"]
    scene.frame_start, scene.frame_end = 1, count
    scene.timeline_markers.clear()
    scene.timeline_markers.new(doc["title"], frame=1)
    if doc.get("props"):
        add_props(doc["props"], scene.collection)
    # La simulación de tela de la escena original pertenece a otra acción.
    for obj in scene.objects:
        for modifier in obj.modifiers:
            if modifier.type == "CLOTH":
                modifier.show_viewport = modifier.show_render = False

    room = bpy.data.collections.get("Sala DO · arquitectura e iluminación")
    if room:
        for obj in room.objects:
            if obj.type == "MESH":
                obj.hide_viewport = obj.hide_render = True

    cam = doc["camera"]
    center = Vector(cam["center"])
    scene.camera.location = center + 5 * Vector(cam["eye"])
    scene.camera.rotation_euler = (center - scene.camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera.data.type = "ORTHO"
    scene.camera.data.ortho_scale = 2 * max(cam["extent"])
    scene.render.resolution_x, scene.render.resolution_y = 765, 720
    scene.render.resolution_percentage = 100
    scene.frame_set(1)
    bpy.context.view_layer.update()
    for i in (0, count // 2):
        scene.frame_set(i + 1)
        evaluated = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
        errors = {
            bone.name: max(
                abs(actual - target)
                for row, expected in zip(evaluated.pose.bones[bone.name].matrix, targets[bone.name][i])
                for actual, target in zip(row, expected)
            )
            for bone in pose
        }
        worst = sorted(errors.items(), key=lambda item: item[1], reverse=True)[:8]
        err = worst[0][1]
        if err > 0.002:
            raise ValueError(f"El rig se desvía de la captura en {err:.4f} (fotograma {i + 1}; {worst})")
    scene.frame_set(1)
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.salida.resolve()), compress=True)
    if args.previa:
        scene.frame_set(count // 2)
        scene.render.engine = "CYCLES"
        scene.cycles.samples = 8
        scene.render.resolution_percentage = 65
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = str(args.previa.resolve())
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
