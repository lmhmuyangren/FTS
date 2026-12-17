"""Boot a controllable Blender for the asset pipeline (keeps the model visible).

ASCII-only on purpose. Works with the installed Blender 5.3 (addon module
``blender_mcp``) and falls back to the old ``mcp_for_blender`` name. Enables
the MCP for Blender addon, points Blender's temp dir into the project, and
starts the socket server on 9876. The Blender window stays open; this script
never quits the app.
"""
import os
import tempfile

import addon_utils
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, '..', '..'))
TEMP = os.path.join(PROJECT, 'build-temp', 'blender-temp')
os.makedirs(TEMP, exist_ok=True)

tempfile.tempdir = TEMP
os.environ['TEMP'] = TEMP
os.environ['TMP'] = TEMP
prefs = bpy.context.preferences
try:
    prefs.filepaths.temporary_directory = TEMP
    prefs.filepaths.use_auto_save_temporary_files = False
except Exception as exc:  # noqa: BLE001
    print('Temp preference warning:', exc)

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
    bpy.ops.blendermcp.start_server()
except Exception as exc:  # noqa: BLE001
    print('BlenderMCP start error:', exc)

server = getattr(bpy.types, 'blendermcp_server', None)
print('BlenderMCP running:', bool(server and server.running),
      'port:', bpy.context.scene.blendermcp_port)
print('Blender version:', bpy.app.version_string, 'exe:', bpy.app.binary_path)
