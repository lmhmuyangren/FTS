import os
import re

p = os.path.join(os.environ['APPDATA'], 'Blender Foundation', 'Blender', '5.3', 'scripts', 'addons', 'blender_mcp.py')
s = open(p, encoding='utf-8', errors='replace').read()
print('len', len(s))
print(s[:1800])
print('--- matches ---')
for m in re.finditer(r'^(def |class |bl_info|register|unregister)[^\n]*', s, re.M):
    line = m.group(0)
    if any(k in line for k in ('bl_info', 'register', 'start_server', 'class ', 'def register', 'def unregister', 'BlenderMCPServer', 'MCP')):
        print(line[:160])
