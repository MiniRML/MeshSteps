# SPDX-License-Identifier: GPL-3.0-or-later
"""Synthetic Studio import fixture. Use a fresh factory-startup Blender process."""
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import meshsteps as ms

if "--" not in sys.argv or not sys.argv[sys.argv.index("--") + 1:]:
    raise SystemExit("Pass -- OUTPUT_DIRECTORY")
root = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32)
src = bpy.context.object
src.name = "AtlasProbe"
for v in src.data.vertices:
    z = v.co.z
    v.co.x *= 1 - 0.22 * z
    v.co.y *= 1 - 0.22 * z
    v.co.z *= 1.35
src.data.update()
# Four quadrants, bottom row first. Pure colors simplify visual checks.
image = bpy.data.images.new("Atlas", width=2, height=2)
image.pixels[:] = [1,0,0,1, 0,1,0,1, 0,0,1,1, 1,1,0,1]
image.update()
levels, report, out = ms.build(bpy.context, src, [3968, 1000, 250], image, root, "CLAMP")
assert report["uv_mode"] == "CLAMP"
for obj, row in zip(levels, report["levels"]):
    corners = obj.data.color_attributes.active_color.data
    actual = {tuple(round(x) for x in c.color[:3]) for c in corners}
    assert actual == {(1,0,0), (0,1,0), (0,0,1), (1,1,0)}
    assert not row["non_manifold_edges"] and not row["zero_area"]
    print(row)
print("Studio fixture:", out)
