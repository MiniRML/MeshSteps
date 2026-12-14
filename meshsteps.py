# SPDX-License-Identifier: GPL-3.0-or-later
bl_info = {
    "name": "MeshSteps", "author": "MiniRML", "version": (0, 2, 0),
    "blender": (4, 5, 0), "location": "3D View > Sidebar > MeshSteps",
    "description": "Build static mesh LODs, sample UV colors and audit FBX exports",
    "category": "Import-Export",
}

import json
from pathlib import Path
from tempfile import mkdtemp

import bmesh
import bpy
import numpy as np


def targets(raw):
    try:
        values = sorted({int(x.strip()) for x in raw.split(",")}, reverse=True)
    except ValueError:
        raise ValueError("Separate whole triangle counts with commas") from None
    if min(values) < 4 or len(values) > 12:
        raise ValueError("Choose up to 12 targets, each at least 4 triangles")
    return values


def audit(mesh):
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        return dict(triangles=len(mesh.loop_triangles), vertices=len(mesh.vertices),
                    boundary_edges=sum(e.is_boundary for e in bm.edges),
                    non_manifold_edges=sum(not e.is_manifold for e in bm.edges),
                    loose_vertices=sum(not v.link_edges for v in bm.verts),
                    zero_area=sum(t.area == 0 for t in mesh.loop_triangles),
                    colors=[a.name for a in mesh.color_attributes])
    finally:
        bm.free()


def sample(mesh, image, mode="REPEAT"):
    uv = mesh.uv_layers.active
    if not uv:
        raise ValueError("Sampling requires an active UV map")
    w, h = image.size
    if not w or not h or len(image.pixels) != w * h * 4:
        raise ValueError("Choose a loaded RGBA image")
    coords = np.empty(len(mesh.loops) * 2, dtype=np.float32)
    uv.data.foreach_get("uv", coords)
    coords = coords.reshape(-1, 2)
    if not np.isfinite(coords).all():
        raise ValueError("UV map contains non-finite coordinates")
    if mode == "REPEAT":
        coords = np.remainder(coords, 1.0)
    elif mode == "CLAMP":
        coords = np.clip(coords, 0.0, 1.0)
    else:
        raise ValueError("Unknown UV mode")
    # UV 1.0 on a clamped edge belongs to the last texel.
    xy = np.minimum((coords * [w, h]).astype(int), [w - 1, h - 1])
    pixels = np.empty(w * h * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    rgba = pixels.reshape(h, w, 4)[xy[:, 1], xy[:, 0]]
    attrs = mesh.color_attributes
    for a in list(attrs):
        attrs.remove(a)
    color = attrs.new(name="MeshSteps", type="BYTE_COLOR", domain="CORNER")
    color.data.foreach_set("color", rgba.ravel())
    attrs.active_color_index = 0
    mesh.update()


def snapshot(ctx, obj):
    graph = ctx.evaluated_depsgraph_get()
    return bpy.data.meshes.new_from_object(obj.evaluated_get(graph),
                                           preserve_all_data_layers=True, depsgraph=graph)


def build(ctx, source, budgets, image=None, folder=None, mode="REPEAT"):
    if source is None or source.type != "MESH" or ctx.mode != "OBJECT":
        raise ValueError("Select an active mesh in Object Mode")
    selected = list(ctx.selected_objects)
    original = snapshot(ctx, source)
    results = []
    objects = []
    collection = None
    out = None
    try:
        count = len(original.loop_triangles)
        if not count:
            raise ValueError("Source has no faces")
        if image and not original.uv_layers.active:
            raise ValueError("Select a mesh with UVs or clear the image")
        if folder:
            root = Path(bpy.path.abspath(str(folder)))
            root.mkdir(parents=True, exist_ok=True)
            out = Path(mkdtemp(prefix="MeshSteps-", dir=root))
        collection = bpy.data.collections.new("MeshSteps " + source.name)
        ctx.scene.collection.children.link(collection)
        for i, limit in enumerate(sorted({min(count, n) for n in budgets}, reverse=True)):
            name = f"LOD{i}_{limit}_" + source.name[:32]
            obj = bpy.data.objects.new(name, original)
            objects.append(obj)
            collection.objects.link(obj)
            obj.matrix_world = source.matrix_world.copy()
            obj.modifiers.new("Triangles", "TRIANGULATE")
            if limit < count:
                mod = obj.modifiers.new("Reduce", "DECIMATE")
                mod.ratio = limit / count
                mod.use_collapse_triangulate = True
            ctx.view_layer.update()
            mesh = snapshot(ctx, obj)
            obj.modifiers.clear()
            obj.data = mesh
            mesh.name = obj.name
            if image:
                sample(mesh, image, mode)
            mesh.materials.clear()
            report = audit(mesh)
            if not 0 < report["triangles"] <= limit:
                raise ValueError(f"{name} could not meet its budget. Inspect source topology.")
            report.update(name=obj.name, budget=limit)
            results.append(report)
            obj["meshsteps_audit"] = json.dumps(report)
            if out:
                for other in ctx.selected_objects:
                    other.select_set(False)
                obj.select_set(True)
                ctx.view_layer.objects.active = obj
                path = out / f"LOD{i}_{limit}.fbx"
                status = bpy.ops.export_scene.fbx(
                    filepath=str(path), use_selection=True, object_types={"MESH"},
                    bake_anim=False, colors_type="SRGB", prioritize_active_color=True,
                    axis_forward="-Z", axis_up="Y", use_custom_props=False)
                if "FINISHED" not in status or not path.is_file():
                    raise RuntimeError("FBX export failed")
                report["file"] = path.name
                obj.select_set(False)
            obj.hide_render = True
            obj.hide_set(True)
        data = dict(source=source.name, original=audit(original), levels=results,
                    uv_mode=mode if image else None, blender=bpy.app.version_string)
        if out:
            (out / "audit.json").write_text(json.dumps(data, indent=2), encoding="utf8")
        return objects, data, out
    except Exception:
        for obj in objects:
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            if mesh != original and not mesh.users:
                bpy.data.meshes.remove(mesh)
        if collection is not None:
            bpy.data.collections.remove(collection)
        if out:
            print("MeshSteps incomplete export:", out)
        raise
    finally:
        if not original.users:
            bpy.data.meshes.remove(original)
        for obj in selected:
            obj.select_set(True)
        ctx.view_layer.objects.active = source


class MESHSTEPS_OT_run(bpy.types.Operator):
    bl_idname = "meshsteps.run"
    bl_label = "Build LODs"
    bl_options = {"REGISTER", "UNDO"}
    check_only: bpy.props.BoolProperty(default=False)

    def execute(self, ctx):
        scene = ctx.scene
        try:
            if self.check_only:
                mesh = snapshot(ctx, ctx.object)
                try:
                    row = audit(mesh)
                finally:
                    bpy.data.meshes.remove(mesh)
                msg = (f"{row['triangles']:,} tris | {row['non_manifold_edges']} "
                       f"non-manifold edges | {row['zero_area']} zero-area tris")
            else:
                _, info, out = build(ctx, ctx.object, targets(scene.ms_targets),
                                     scene.ms_image, scene.ms_folder, scene.ms_uv_mode)
                msg = "Triangles: " + ", ".join(str(r["triangles"]) for r in info["levels"])
                if out:
                    msg += " | " + out.name
                if any(r["non_manifold_edges"] or r["zero_area"] for r in info["levels"]):
                    self.report({"WARNING"}, "Check output topology in the audit")
            scene.ms_result = msg
            self.report({"INFO"}, msg)
            return {"FINISHED"}
        except Exception as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}


class MESHSTEPS_PT_tools(bpy.types.Panel):
    bl_label = "MeshSteps"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "MeshSteps"

    def draw(self, ctx):
        ui = self.layout
        s = ctx.scene
        if ctx.mode != "OBJECT" or not ctx.object or ctx.object.type != "MESH":
            ui.label(text="Select a mesh in Object Mode")
            return
        ui.label(text=ctx.object.name, icon="MESH_DATA")
        ui.operator("meshsteps.run", text="Audit active mesh", icon="VIEWZOOM").check_only = True
        ui.prop(s, "ms_targets")
        ui.label(text="Optional UV image (replaces colors)")
        ui.template_ID(s, "ms_image", open="image.open")
        if s.ms_image:
            ui.prop(s, "ms_uv_mode")
        ui.prop(s, "ms_folder")
        ui.operator("meshsteps.run", text="Build + export FBX" if s.ms_folder else "Build LODs",
                    icon="MOD_DECIM").check_only = False
        ui.label(text="Unhide one LOD in the Outliner")
        for part in s.ms_result.split(" | "):
            if part:
                ui.label(text=part)


classes = (MESHSTEPS_OT_run, MESHSTEPS_PT_tools)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    scene = bpy.types.Scene
    scene.ms_targets = bpy.props.StringProperty(name="Triangles", default="10000,6000,3000,750")
    scene.ms_image = bpy.props.PointerProperty(type=bpy.types.Image)
    scene.ms_uv_mode = bpy.props.EnumProperty(
        name="UV edges", default="REPEAT",
        items=[("REPEAT", "Repeat", "Tile the image at each integer UV"),
               ("CLAMP", "Clamp", "Extend the nearest outer edge pixel")])
    scene.ms_folder = bpy.props.StringProperty(name="FBX folder", subtype="DIR_PATH")
    scene.ms_result = bpy.props.StringProperty(options={"SKIP_SAVE"})


def unregister():
    for key in ("ms_targets", "ms_image", "ms_folder", "ms_uv_mode", "ms_result"):
        delattr(bpy.types.Scene, key)
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()

