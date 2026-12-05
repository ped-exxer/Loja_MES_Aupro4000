import io, re, sys
t = io.open(sys.argv[1], encoding='utf-8-sig').read()
body = t.split('STRUCT',1)[1].split('BEGIN')[0]
sizes = {'Int':2,'Word':2,'Real':4,'DWord':4,'DInt':4,'Byte':1,'UInt':2}
bit = 0  # in bits
path = []
out = []
def align_even():
    global bit
    if bit % 8: bit += 8 - bit % 8
    if (bit//8) % 2: bit += 8
for line in body.splitlines():
    s = line.split('//')[0].strip()
    if not s: continue
    m = re.match(r'(\w+)\s*:\s*Struct', s)
    if m:
        align_even(); path.append(m.group(1)); out.append(('%d.0' % (bit//8), '.'.join(path), 'Struct')); continue
    if s.startswith('END_STRUCT'):
        if path: align_even(); path.pop()
        continue
    m = re.match(r'(\w+)\s*:\s*(\w+)', s)
    if not m: continue
    n, ty = m.groups()
    if ty == 'Bool':
        out.append(('%d.%d' % (bit//8, bit%8), '.'.join(path+[n]), ty)); bit += 1
    elif ty == 'Byte':
        if bit % 8: bit += 8 - bit % 8
        out.append(('%d.0' % (bit//8), '.'.join(path+[n]), ty)); bit += 8
    else:
        align_even(); out.append(('%d.0' % (bit//8), '.'.join(path+[n]), ty)); bit += sizes[ty]*8
align_even()
for o in out: print('\t'.join(o))
print('TOTAL', bit//8)
