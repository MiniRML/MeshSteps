# SPDX-License-Identifier: GPL-3.0-or-later
"""Run in a factory-startup Blender process. Uses only synthetic geometry."""
import json
import sys
import tempfile
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import meshsteps as ms

ms.register()
ctx = bpy.context
assert ms.targets("750,3000,750") == [3000, 750]
for bad in ("", "200,a", "-1", "3"):
    try:
        ms.targets(bad)
        raise AssertionError(bad)
    except ValueError:
        pass

bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=6)
src = ctx.object
assert len(src.data.loop_triangles) == 20480
image = bpy.data.images.new("Two tones", width=2, height=1)
image.pixels[:] = [1, 0, 0, 1, 0, 1, 0, 1]
image.update()
assert bpy.ops.meshsteps.run(check_only=True) == {"FINISHED"}
with tempfile.TemporaryDirectory() as folder:
    levels, data, out = ms.build(ctx, src, ms.targets(ctx.scene.ms_targets), image, folder)
    assert len(levels) == 4
    assert ctx.object == src and ctx.selected_objects == [src]
    assert len(src.data.loop_triangles) == 20480 and not src.data.color_attributes
    assert json.loads((out / "audit.json").read_text()) == data
    for obj, row in zip(levels, data["levels"]):
        print(row)
        assert obj.hide_get() and not row["non_manifold_edges"] and not row["zero_area"]
        assert bpy.ops.import_scene.fbx(filepath=str(out / row["file"])) == {"FINISHED"}
        imported = ctx.selected_objects
        assert len(imported) == 1
        mesh = imported[0].data
        assert len(mesh.loop_triangles) == row["triangles"] <= row["budget"]
        colors = mesh.color_attributes.active_color.data
        assert {tuple(round(x) for x in c.color[:3]) for c in colors} == {(1,0,0),(0,1,0)}

bpy.ops.mesh.primitive_plane_add()
plane = ctx.object
assert ms.audit(plane.data)["boundary_edges"] == 4
plane.data.uv_layers.remove(plane.data.uv_layers.active)
plane.data.update()
assert not plane.data.uv_layers.active
try:
    ms.build(ctx, plane, [100], image)
    raise AssertionError("Missing UVs accepted")
except ValueError as exc:
    assert "UV" in str(exc)
assert ctx.object == plane
assert bpy.ops.meshsteps.run() == {"FINISHED"}
assert ctx.scene.ms_result == "Triangles: 2"
ms.unregister()
print("MeshSteps checks passed")

