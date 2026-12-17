# planche contact : une vignette toutes les N images de chaque plan d'un dossier de tournage
import sys, os
from PIL import Image, ImageDraw
racine, sortie, pas = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 30
plans = sorted(d for d in os.listdir(racine) if os.path.isdir(os.path.join(racine, d)))
W, H, col = 320, 180, 8
lignes = []
for p in plans:
    imgs = sorted(f for f in os.listdir(os.path.join(racine, p)) if f.endswith(".jpg"))[::pas]
    lignes.append((p, imgs))
haut = sum(((len(i) + col - 1) // col) * (H + 4) + 22 for _, i in lignes)
planche = Image.new("RGB", (col * (W + 4), max(haut, 10)), "black")
d = ImageDraw.Draw(planche); y = 0
for p, imgs in lignes:
    d.text((4, y + 4), p, fill="yellow"); y += 22
    for k, f in enumerate(imgs):
        im = Image.open(os.path.join(racine, p, f)).resize((W, H))
        planche.paste(im, ((k % col) * (W + 4), y + (k // col) * (H + 4)))
        d.text(((k % col) * (W + 4) + 4, y + (k // col) * (H + 4) + 4), f[:4], fill="white")
    y += ((len(imgs) + col - 1) // col) * (H + 4)
planche.save(sortie, quality=85); print(sortie, planche.size)
