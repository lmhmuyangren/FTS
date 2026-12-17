"""Configure the live Blender window showing AssetShowcase.blend.

Run after opening the file in the interactive UI:
    blender.exe asset-pipeline/blend/AssetShowcase.blend --python tools/blender/live_showcase_view.py

Puts every 3D viewport into Material Preview / camera view, hides overlays and
zooms into the frame so the 15 asset rows (3 columns, 75 assets) are visible as soon as the window opens.
It does not modify or save the .blend file.
"""
import bpy

touched = 0
for window in bpy.context.window_manager.windows:
    screen = window.screen
    for area in screen.areas:
        if area.type != "VIEW_3D":
            continue
        space = area.spaces.active
        try:
            space.shading.type = "MATERIAL"
        except Exception as exc:  # noqa: BLE001
            print("LIVE_VIEW shading warn", exc)
        space.overlay.show_overlays = False
        space.show_region_ui = False
        space.show_region_toolbar = False
        reg = space.region_3d
        if reg is not None:
            reg.view_perspective = "CAMERA"
            reg.view_camera_zoom = 34.0
            reg.view_camera_offset = (0.0, -0.015)
        area.tag_redraw()
        touched += 1
print("LIVE_VIEW_READY view3d_areas=%d file=%s" % (touched, bpy.data.filepath))
