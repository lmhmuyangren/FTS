"""把所有士兵截图拼成一张总览图（contact sheet）。"""
import os
from PIL import Image, ImageDraw, ImageFont

src = 'screenshots/soldier'
out = 'screenshots/soldier/00_contact_sheet.png'
files = sorted(f for f in os.listdir(src) if f.endswith('.png') and f != '00_contact_sheet.png')
thumb_w, thumb_h = 240, 300
cols = 4
rows = (len(files) + cols - 1) // cols
label_h = 24
sheet = Image.new('RGB', (cols * thumb_w, rows * (thumb_h + label_h)), (28, 32, 38))
draw = ImageDraw.Draw(sheet)
for i, f in enumerate(files):
    img = Image.open(os.path.join(src, f)).convert('RGB')
    img.thumbnail((thumb_w, thumb_h))
    x = (i % cols) * thumb_w
    y = (i // cols) * (thumb_h + label_h)
    sheet.paste(img, (x + (thumb_w - img.width) // 2, y))
    draw.text((x + 6, y + thumb_h + 4), f, fill=(200, 210, 220))
sheet.save(out)
print('SAVED', out, sheet.size)
