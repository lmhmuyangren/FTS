# -*- coding: utf-8 -*-
import os
import time
import zipfile

SRC = r"C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\tools"
OUT = r"C:\Users\lmh12\Desktop\DeepSeek Harness\dsh\rts-game\build-temp\tools-upload"
os.makedirs(OUT, exist_ok=True)


def zip_dir(src_dir, out_zip, arc_root):
    t0 = time.time()
    n = 0
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=6, allowZip64=True) as z:
        for dp, dns, fns in os.walk(src_dir):
            for fn in sorted(fns):
                p = os.path.join(dp, fn)
                rel = os.path.relpath(p, src_dir)
                arc = (arc_root + "/" + rel.replace(os.sep, "/"))
                z.write(p, arc)
                n += 1
                if n % 2000 == 0:
                    print("  ...", n, "files", round(time.time() - t0), "s", flush=True)
    print(out_zip, "files", n, "size %.1f MB" % (os.path.getsize(out_zip) / 1048576), "time %.0fs" % (time.time() - t0), flush=True)


zip_dir(os.path.join(SRC, "godot"), os.path.join(OUT, "godot-4.5.1-stable-win64.zip"), "godot-4.5.1-stable-win64")
zip_dir(os.path.join(SRC, "blender", "blender-4.5.5-windows-x64"), os.path.join(OUT, "blender-4.5.5-windows-x64-with-mpfb.zip"), "blender-4.5.5-windows-x64")
