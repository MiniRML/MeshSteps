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
# The same vertex has different UVs on either side of a seam.
seam = bpy.data.meshes.new("Seam")
seam.from_pydata([(0,0,0), (1,0,0), (1,1,0), (0,1,0)], [], [(0,1,2), (0,2,3)])
uv = seam.uv_layers.new()
for corner, u in zip(uv.data, [0, -0.25, 0.75, 1, 1.25, 0.25]):
    corner.uv = (u, 0.5)
for mode, expected in [("CLAMP", [0,0,1,1,1,0]), ("REPEAT", [0,1,1,0,0,0])]:
    ms.sample(seam, image, mode)
    col = seam.color_attributes.active_color
    assert col.domain == "CORNER"
    assert [round(c.color[1]) for c in col.data] == expected
# A one-column image isolates V sampling and catches width/height mixups.
vertical = bpy.data.images.new("BottomRedTopBlue", width=1, height=2)
vertical.pixels[:] = [1, 0, 0, 1, 0, 0, 1, 1]
vertical.update()
for corner, v in zip(seam.uv_layers.active.data, [0, -0.25, 0.5, 1, 1.25, 0.25]):
    corner.uv = (0.5, v)
for mode, expected_blue in [
    ("CLAMP", [0, 0, 1, 1, 1, 0]),
    ("REPEAT", [0, 1, 1, 0, 0, 0]),
]:
    ms.sample(seam, vertical, mode)
    col = seam.color_attributes.active_color
    assert col.domain == "CORNER"
    actual = [tuple(round(x) for x in c.color) for c in col.data]
    expected = [(1 - b, 0, b, 1) for b in expected_blue]
    assert actual == expected, (mode, actual, expected)
bpy.data.images.remove(vertical)
assert ctx.scene.ms_uv_mode == "REPEAT"
bpy.data.meshes.remove(seam)
ms.unregister()
assert not hasattr(ctx.scene, "ms_uv_mode")
print("MeshSteps checks passed")

