# Aggiunge l'ombra alle icone renderizzate da icone-3d.py e crea il foglio di anteprima (serve Pillow).
# Uso: python3 scripts/icone-3d-foglio.py CARTELLA_RENDER CARTELLA_ICONE anteprima.jpg
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

src, out, sheet_path = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
out.mkdir(exist_ok=True)
names = sorted(p.stem for p in src.glob('*.png'))
for n in names:
    a = Image.open(src / (n + '.png')).convert('RGBA').resize((244, 244), Image.Resampling.LANCZOS)
    img = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    shadow = Image.new('RGBA', (256, 256), (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 255), (8, 11), a.getchannel('A').point(lambda v: int(v * .55)))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(5)))
    img.alpha_composite(a, (6, 4))
    img.save(out / (n + '.png'))
cols = 6
rows = (len(names) + cols - 1) // cols
sheet = Image.new('RGB', (cols * 200, rows * 200 + 2 * 70), (14, 18, 30))
for i, n in enumerate(names):
    a = Image.open(out / (n + '.png')).resize((180, 180), Image.Resampling.LANCZOS)
    sheet.paste(a, ((i % cols) * 200 + 10, (i // cols) * 200 + 10), a)
for i, n in enumerate(names):
    a = Image.open(out / (n + '.png')).resize((48, 48), Image.Resampling.LANCZOS)
    sheet.paste(a, ((i % 20) * 60 + 6, rows * 200 + 10 + (i // 20) * 65), a)
sheet.save(sheet_path, quality=92)
print(len(names))
