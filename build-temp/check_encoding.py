import re
p = r'tools/blender/generate_supply_crate.py'
lines = open(p, encoding='utf-8').read().splitlines()
for n in [106, 233, 271, 304, 327, 373, 557, 567, 706]:
    print(n, repr(lines[n-1]))
