import bpy, os
ROOT = r'C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\rts-game'
for fn in ('helmet_normal.png','uniform_camo_albedo.png'):
    img = bpy.data.images.load(os.path.join(ROOT, 'src', 'renderer', 'assets', 'textures', 'character', fn))
    w,h = img.size
    px = list(img.pixels)
    def at(x,y):
        i = ((h-1-y)*w + x)*4
        return [round(v,3) for v in px[i:i+3]]
    print('BPY', fn, 'cs', img.colorspace_settings.name, 'depth', img.depth, 'float', img.is_float, [at(100,100), at(10,10)])
