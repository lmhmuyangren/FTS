"""Copy the current game / pipeline GLBs into the Godot import-verification project.

Sources:
  src/renderer/assets/models/**.glb          -> assets/models/**.glb   (characters, props, legacy, buildings, vehicles, weapons, fx)
  asset-pipeline/models/SM_SupplyCrate.glb   -> assets/pipeline/SM_SupplyCrate.glb
  asset-pipeline/models/characters/*.glb     -> assets/pipeline/characters/*.glb (LOD1 / LOD2 / Collision)

Run: python tools/godot_verify/sync_assets.py
     godot --headless --path tools/godot_verify --import
     python tools/godot_verify/verify_glb_report.py
"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
ASSETS = os.path.join(HERE, 'assets')
RUNTIME_MODELS = os.path.join(ROOT, 'src', 'renderer', 'assets', 'models')
PIPELINE_MODELS = os.path.join(ROOT, 'asset-pipeline', 'models')


def collect_copies():
    copies = []
    for root, _dirs, files in os.walk(RUNTIME_MODELS):
        for fn in sorted(files):
            if not fn.lower().endswith('.glb'):
                continue
            src = os.path.join(root, fn)
            rel = os.path.relpath(src, RUNTIME_MODELS).replace(os.sep, '/')
            copies.append((src, 'models/' + rel))
    # Every pipeline GLB (SM_SupplyCrate, characters + classes LOD/FBX-side GLBs,
    # fortifications, buildings, vehicles, weapons, fx_support) -> assets/pipeline/**
    for root, _dirs, files in os.walk(PIPELINE_MODELS):
        for fn in sorted(files):
            if not fn.lower().endswith('.glb'):
                continue
            src = os.path.join(root, fn)
            rel = os.path.relpath(src, PIPELINE_MODELS).replace(os.sep, '/')
            copies.append((src, 'pipeline/' + rel))
    return copies


def main():
    changed = 0
    copies = [(s, r) for s, r in collect_copies() if os.path.isfile(s)]
    for src, rel in copies:
        dst = os.path.join(ASSETS, rel.replace('/', os.sep))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        differs = True
        if os.path.isfile(dst) and os.path.getsize(dst) == os.path.getsize(src):
            with open(src, 'rb') as a, open(dst, 'rb') as b:
                differs = a.read() != b.read()
        if differs:
            shutil.copy2(src, dst)
            changed += 1
        print(('SYNCED ' if differs else 'CURRENT') + ' ' + rel + ' ' + str(os.path.getsize(dst)))
    print('SYNC_SUMMARY total=%d changed=%d unchanged=%d' % (len(copies), changed, len(copies) - changed))


if __name__ == '__main__':
    main()
