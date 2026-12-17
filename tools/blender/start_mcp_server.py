"""Boot Blender 5.3 with the MCP for Blender server (port 9876).

Asset-pipeline helper: the MCP client (mcp-for-blender) calls
``execute_blender_code`` over the socket to model / UV / bake / rig / export.
The Blender window stays open with the models visible; this script only
initializes the environment and never quits the app.

Run with the installed Blender 5.3:
  "D:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" ^
      "asset-pipeline/blend/AssetShowcase.blend" --python tools/blender/start_mcp_server.py
"""
import os
import tempfile

import addon_utils
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, '..', '..'))
TEMP = os.path.join(PROJECT, 'build-temp', 'blender-temp')
os.makedirs(TEMP, exist_ok=True)

# The system temp dir is not writable under some Windows policies; keep
# Blender's temp files inside the project folder instead.
tempfile.tempdir = TEMP
os.environ['TEMP'] = TEMP
os.environ['TMP'] = TEMP
prefs = bpy.context.preferences
try:
    prefs.filepaths.temporary_directory = TEMP
    prefs.filepaths.use_auto_save_temporary_files = False
except Exception as exc:  # noqa: BLE001
    print('Temp preference warning:', exc)

# Blender 5.3 ships the addon module as ``blender_mcp`` (v2.x); keep the old
# ``mcp_for_blender`` name as a fallback for legacy installs.
enabled = None
for module in ('blender_mcp', 'mcp_for_blender'):
    try:
        addon_utils.enable(module, default_set=True, persistent=True)
        loaded = addon_utils.check(module)[1]
        print('Addon', module, 'loaded:', loaded)
        if loaded:
            enabled = module
            break
    except Exception as exc:  # noqa: BLE001
        print('Addon enable failed for', module, ':', exc)
print('Addon module:', enabled)

try:
    bpy.ops.wm.save_userpref()
except Exception as exc:  # noqa: BLE001
    print('Save preferences warning:', exc)

try:
    bpy.ops.blendermcp.start_server()
except Exception as exc:  # noqa: BLE001
    print('BlenderMCP start error:', exc)

server = getattr(bpy.types, 'blendermcp_server', None)
print('BlenderMCP running:', bool(server and server.running),
      'port:', bpy.context.scene.blendermcp_port)
print('Blender version:', bpy.app.version_string, 'exe:', bpy.app.binary_path)
