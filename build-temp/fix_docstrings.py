import re
p = r'tools/blender/generate_supply_crate.py'
lines = open(p, encoding='utf-8').read().splitlines()
fixed = []
for line in lines:
    m = re.match(r'^(\s*)#(.*?)\?\?\s{4,}(\S.*)$', line)
    if m:
        indent, comment, code = m.groups()
        fixed.append(indent + '#' + comment + '??')
        fixed.append(indent + code)
    else:
        fixed.append(line)
open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(fixed) + '\n')
print('split', len(fixed) - len(lines), 'merged comments')
try:
    compile(open(p, encoding='utf-8').read(), p, 'exec')
    print('compiles')
except SyntaxError as e:
    print('ERR', e.lineno, e.offset, e.msg)
    print(repr(open(p, encoding='utf-8').read().splitlines()[e.lineno - 1]))
