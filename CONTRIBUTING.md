# Contributing

Start with the Ico Sphere walkthrough in the README. For bugs, include Blender version, OS, triangle targets, expected result and observed output. Share a minimal synthetic mesh or reproduction script. Keep private game assets, paths and credentials out of reports.

Small contributions welcome. A useful first change would add a clamp option alongside repeat sampling and test UVs at 0, 1 and outside that interval. Another would check a UV seam where two corners share a vertex but use different colors.

Run the headless test in the README. Include a regression test for behavior changes and summarize the result in your pull request. Keep the add-on installable as one Python file using only Blender-bundled dependencies. Contributions use GPL-3.0-or-later.
