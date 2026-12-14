# MeshSteps

Build several levels of detail (LODs) for a static Roblox prop from one Blender mesh. Each level starts from the same evaluated source, so reductions never compound. Inspect the copies in Blender or export a folder of individual FBX files with a JSON topology report.

**0.1.0** · Blender 4.5 LTS · GPL-3.0-or-later

## Try it in two minutes

1. Download [meshsteps.py](meshsteps.py) using the download button on the file page. In Blender open **Edit → Preferences → Add-ons → Install from Disk**, select the Python file and enable MeshSteps.
2. Add an Ico Sphere and set Subdivisions to 6 in the last operation panel. Or select your own static mesh in Object Mode.
3. In the 3D Viewport press **N → MeshSteps → Audit active mesh**. The sphere has 20,480 triangles.
4. Keep the defaults or type budgets such as `8000, 2000, 500`. Leave the UV image empty to carry existing color attributes through decimation. To convert a texture, choose a loaded image and use a mesh with an active UV map.
5. Choose an FBX folder for disk output or leave it empty to build in the scene only. Click **Build LODs** or **Build + export FBX**.
6. Hide the source and use the eye icon in the Outliner to reveal one generated copy. To inspect colors, choose Solid shading → Color → Attribute. Copies start hidden in the viewport and disabled for rendering.

Each export creates a fresh MeshSteps subfolder. Match each FBX to its record in `audit.json`. Check boundaries, non-manifold edges, loose vertices and zero-area triangles. Open surfaces intentionally have boundaries. Undo affects scene edits only. A failed export can leave partial files in its own folder.

## Reproducible example

Blender 4.5.10 on Windows, 20,480-triangle Ico Sphere, two-color UV image. The test exports and reimports each file into Blender.

| Target | Reimported triangles | Non-manifold edges before export | Both colors reimported |
| ---: | ---: | ---: | :---: |
| 10,000 | 10,000 | 0 | Yes |
| 6,000 | 6,000 | 0 | Yes |
| 3,000 | 3,000 | 0 | Yes |
| 750 | 750 | 0 | Yes |

Run from the repository root with Blender on your PATH.

```sh
blender --background --factory-startup --python-exit-code 1 --python test_meshsteps.py
```

## Before importing into Studio

- Exported copies are static snapshots of the current evaluated mesh. Materials are removed. Rigging, animation and shader baking are outside this version.
- Image mode samples one image per face corner with nearest sampling and repeating UVs. It replaces color layers on copies. Small markings can disappear on sparse geometry. Inspect seams and eyes at every level.
- Targets are upper bounds. Repeated budgets and budgets above the source count collapse to one copy per effective count. A reduction that exceeds its budget stops the build.
- FBX uses -Z forward and Y up. Verify scale, orientation, silhouette and colors in Roblox Studio before production use. Studio import and automatic runtime LOD switching are outside the Blender test.

## Roadmap

First priorities are a reproducible Studio import comparison, clamp sampling for atlas edges and color error reporting across LODs. See [Contributing](CONTRIBUTING.md) for test cases and [Security](SECURITY.md) for private reporting.

Independent community project. Licensed under [GPL version 3 or later](LICENSE).
