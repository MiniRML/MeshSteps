# MeshSteps

Build several levels of detail (LODs) for a static Roblox prop from one Blender mesh. Each level starts from the same evaluated source, so reductions never compound. Inspect the copies in Blender or export a folder of individual FBX files with a JSON topology report.

**0.2.0** Ã‚Â· Blender 4.5 LTS Ã‚Â· GPL-3.0-or-later

[Download the add-on](https://github.com/MiniRML/MeshSteps/releases/latest/download/meshsteps.py) Â· [Report an import problem](https://github.com/MiniRML/MeshSteps/issues/new)

![Wireframe comparison of AtlasProbe at 3968, 1000 and 250 triangles](atlas.png)

Synthetic test mesh after FBX reimport in Blender. Each triangle shows its average corner color. The wider mixed-color band at 250 triangles shows why thin markings need a visual check.

## Try it in two minutes

1. Download [meshsteps.py](meshsteps.py) using the download button on the file page. In Blender open **Edit Ã¢â€ â€™ Preferences Ã¢â€ â€™ Add-ons Ã¢â€ â€™ Install from Disk**, select the Python file and enable MeshSteps.
2. Add an Ico Sphere and set Subdivisions to 6 in the last operation panel. Or select your own static mesh in Object Mode.
3. In the 3D Viewport press **N Ã¢â€ â€™ MeshSteps Ã¢â€ â€™ Audit active mesh**. The sphere has 20,480 triangles.
4. Keep the defaults or type budgets such as `8000, 2000, 500`. Leave the UV image empty to carry existing color attributes through decimation. To convert a texture, choose a loaded image and use a mesh with an active UV map.
5. Choose an FBX folder for disk output or leave it empty to build in the scene only. Click **Build LODs** or **Build + export FBX**.
6. Hide the source and use the eye icon in the Outliner to reveal one generated copy. To inspect colors, choose Solid shading Ã¢â€ â€™ Color Ã¢â€ â€™ Attribute. Copies start hidden in the viewport and disabled for rendering.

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
- Image mode samples one image per face corner with nearest sampling. **Repeat** tiles a texture, so U=1 reads the first column. **Clamp** reads the last column at U=1 and extends the outer pixels beyond the image. It cannot prevent bleeding between internal atlas tiles. It replaces color layers on copies. Small markings can disappear on sparse geometry. Inspect seams and eyes at every level.
- Targets are upper bounds. Repeated budgets and budgets above the source count collapse to one copy per effective count. A reduction that exceeds its budget stops the build.
- FBX uses -Z forward and Y up. Verify scale, orientation, silhouette and colors in Roblox Studio before production use. Studio import is checked separately below. Runtime LOD switching is outside this add-on.

## Roblox Studio local import results

All three AtlasProbe FBX files from v0.2.0 completed local import in a fresh Windows Studio baseplate. In **Import Preview**, start with Studio Default, turn off **Upload to Roblox** for each file and keep **Add to Workspace** enabled. The queue showed a green check for each file. The previews showed the narrow end up and the four color regions.

| File | Blender triangles | Studio local import | Preview observation |
| --- | ---: | --- | --- |
| LOD0_3968.fbx | 3,968 | Passed | Smoothest outline and narrowest color transition |
| LOD1_1000.fbx | 1,000 | Passed | More visible facets and an uneven color boundary |
| LOD2_250.fbx | 250 | Passed | Broadest color blending and a visibly angular outline |

These counts come from Blender. This check covers local import and visual preview only. Check the model size against your scene before use. Exact stud dimensions, cloud processing and in-game rendering remain unverified.

### Reproduce the check

Download [AtlasProbe.zip](https://github.com/MiniRML/MeshSteps/releases/download/v0.2.0/AtlasProbe.zip) or regenerate the synthetic FBX files with this command.

```sh
blender --background --factory-startup --python-exit-code 1 --python studio_fixture.py -- ./sample
```

In a blank Studio place, preview one FBX at a time in the 3D importer. Rotate each model to check all sides. Look for a narrow top, broad base, blue and yellow above the equator, red and green below. Compare relative sizes and inspect the seam. The Blender source counts are in audit.json. Please include your Studio build, OS, FBX name, settings and observed differences in any report. No upload of your own game files is needed.

## Roadmap

First priorities are measuring imported dimensions in studs and reporting color error across LODs. See [Contributing](CONTRIBUTING.md) for test cases and [Security](SECURITY.md) for private reporting.

Independent community project. Licensed under [GPL version 3 or later](LICENSE).
