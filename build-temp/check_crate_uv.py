import json, struct, sys
from PIL import Image, ImageDraw
GLB='asset-pipeline/models/SM_SupplyCrate.glb'
data=open(GLB,'rb').read()
jlen=struct.unpack_from('<I',data,12)[0]
gj=json.loads(data[20:20+jlen].decode('utf-8'))
boff=20+jlen+8
def acc(i):
    a=gj['accessors'][i]; bv=gj['bufferViews'][a['bufferView']]
    comp={5126:'f',5123:'H',5125:'I',5121:'B'}[a['componentType']]
    ncomp={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
    off=boff+bv.get('byteOffset',0)+a.get('byteOffset',0)
    stride=bv.get('byteStride', struct.calcsize(comp)*ncomp)
    out=[]
    for k in range(a['count']):
        vals=struct.unpack_from('<'+comp*ncomp, data, off+k*stride)
        out.append(vals)
    return out
mesh=[m for m in gj['meshes'] if m['name']=='SM_SupplyCrate_LOD0_Mesh'][0]
prim=mesh['primitives'][0]
pos=acc(prim['attributes']['POSITION']); uv=acc(prim['attributes']['TEXCOORD_0']); idx=[i[0] for i in acc(prim['indices'])]
print('verts',len(pos),'uv',len(uv),'tris',len(idx)//3, 'prim attrs', list(prim['attributes'].keys()), 'mat', gj['materials'][prim['material']]['name'])
print('material', json.dumps(gj['materials'][0])[:600])
print('bounds y', min(p[1] for p in pos), max(p[1] for p in pos))
S=1024
mask=Image.new('L',(S,S),0)
d=ImageDraw.Draw(mask)
for t in range(0,len(idx),3):
    pts=[(uv[idx[t+k]][0]*S, (1-uv[idx[t+k]][1])*S) for k in range(3)]
    d.polygon(pts, fill=255)
mask.save('build-temp/crate_uvmask.png')
import os
ao=Image.open('asset-pipeline/textures/SM_SupplyCrate_AO.png').convert('L')
def stats(name):
    im=Image.open(f'asset-pipeline/textures/SM_SupplyCrate_{name}.png').convert('RGB')
    px=im.load(); mp=mask.load()
    import statistics
    inside=[]; outside=[]
    for y in range(0,S,4):
        for x in range(0,S,4):
            v=px[x,y]
            (inside if mp[x,y]>0 else outside).append(v)
    def m(lst):
        if not lst: return None
        n=len(lst)
        return [round(sum(c[i] for c in lst)/n,1) for i in range(3)], [round(min(c[i] for c in lst),1) for i in range(3)], [round(max(c[i] for c in lst),1) for i in range(3)]
    print(name, 'inside n', len(inside), 'mean/min/max', m(inside))
    print(' '*len(name), 'outside n', len(outside), 'mean/min/max', m(outside))
for n in ['BaseColor','Normal','Roughness','Metallic','AO','Curvature','ORM']:
    stats(n)
# overlay: AO grayscale + mask edges? Compose AO RGB with mask in red tint
rgb=Image.open('asset-pipeline/textures/SM_SupplyCrate_AO.png').convert('RGB')
over=Image.composite(Image.new('RGB',(S,S),(255,0,0)), rgb, mask.point(lambda v: 255 if v==0 else 0))
# make the inside normal, outside red -> wait: composite(image1, image2, mask) picks image1 where mask!=0 => outside red
over.save('build-temp/crate_ao_vs_mask.png')
