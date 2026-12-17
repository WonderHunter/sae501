# Montage de la vidéo attract (20 s, 1920x1080, 30 i/s, sans son) à partir des images tournées dans Unity (Tournage.cs).
# python monter.py <dossier tournage> <dossier sortie images> [apercu]
# Le découpage, les textes, les cartes des persos et les volets sont dans decoupage.py.
import math, os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

T, SORTIE = sys.argv[1], sys.argv[2]
APERCU = len(sys.argv) > 3            # une image sur 10, pour vérifier vite
FPS, W, H = 30, 1920, 1080
PROMO = r"D:/Cours/MMI/S5/SAE501/sae501/web/assets/promo"
POLICE = "C:/Windows/Fonts/seguibl.ttf"   # Segoe UI Black, la police des titres des planches
JAUNE, ORANGE, INDIGO, VIOLET, FRAMBOISE, BLANC = (255, 229, 0), (255, 148, 0), (26, 11, 76), (72, 35, 138), (200, 48, 95), (255, 255, 255)

from decoupage import PLANS, TEXTES, CARTES, ONOS, VOLETS, FLASHS, FIN

def ease_back(x):   # dépasse un peu puis revient : le rebond des pastilles du site
    c = 1.70158; x -= 1
    return 1 + (c + 1) * x ** 3 + c * x ** 2

def ease_out(x): return 1 - (1 - x) ** 3
def borne(x): return max(0.0, min(1.0, x))

# --- les images tournées ; un plan tourné avec du flou de mouvement (flou.txt = n) mélange n images par image finale
cache = {}
def image(plan, i):
    cle = (plan, i)
    if cle not in cache:
        if len(cache) > 12: cache.clear()
        dossier = os.path.join(T, plan)
        n = int(open(os.path.join(dossier, "flou.txt")).read()) if os.path.exists(os.path.join(dossier, "flou.txt")) else 1
        im = Image.open(os.path.join(dossier, f"{i * n:04d}.jpg")).convert("RGB")
        for j in range(1, n):
            im = Image.blend(im, Image.open(os.path.join(dossier, f"{i * n + j:04d}.jpg")).convert("RGB"), 1 / (j + 1))
        cache[cle] = im
    return cache[cle]

def recadrer(im, z, cx=0.5, cy=0.5, w=W, h=H):
    """Zoom z centré en (cx, cy) de l'image source, rendu en w x h."""
    sw, sh = im.size
    cw, ch = sw / z, sw / z * h / w
    x0 = min(max(0, cx * sw - cw / 2), sw - cw); y0 = min(max(0, cy * sh - ch / 2), sh - ch)
    return im.resize((w, h), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))

def cadre(plan, debut, k, n):
    """Image k du plan, avec une poussée à chaque coupe (zoom 1.08 -> 1) puis une lente avancée."""
    if plan.startswith("duo:"):
        a, b = plan[4:].split("|")
        out = Image.new("RGB", (W, H), INDIGO)
        for j, p in enumerate((a, b)):
            out.paste(recadrer(image(p, debut[j] + k), 1.0, w=W, h=537 * 2).crop((0, 268, W, 805)), (0, j * 543))
        return out
    z = 1.08 - 0.08 * ease_out(min(1, k / 7)) + 0.03 * k / n
    return recadrer(image(plan, debut + k), z)

# --- éléments graphiques
def police(t): return ImageFont.truetype(POLICE, t)

def texte_gras(txt, taille, couleur=JAUNE, contour=12):
    f = police(taille)
    l, t, r, b = f.getbbox(txt, stroke_width=contour)
    im = Image.new("RGBA", (r - l + 40, b - t + 60), (0, 0, 0, 0))
    ombre = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(ombre).text((20 - l, 30 - t + 12), txt, font=f, fill=(8, 2, 30, 150), stroke_width=contour, stroke_fill=(8, 2, 30, 150))
    im.alpha_composite(ombre.filter(ImageFilter.GaussianBlur(6)))
    ImageDraw.Draw(im).text((20 - l, 30 - t), txt, font=f, fill=couleur, stroke_width=contour, stroke_fill=INDIGO)
    return im

def fleche(txt, taille=64, fond=FRAMBOISE, dessous=(110, 20, 50)):
    """Bandeau en flèche (pointe à droite, encoche à gauche), texte blanc : les bandeaux des menus de course."""
    f = police(taille)
    l, t, r, b = f.getbbox(txt)
    h = b - t + 40; p = h // 2; w = r - l + 90 + p
    im = Image.new("RGBA", (w + 12, h + 16), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    forme = lambda dy: [(6, 2 + dy), (w - p, 2 + dy), (w, 2 + dy + h // 2), (w - p, 2 + dy + h), (6, 2 + dy + h), (6 + p * 0.6, 2 + dy + h // 2)]
    d.polygon(forme(9), fill=dessous + (255,))
    d.polygon(forme(0), fill=fond + (255,), outline=INDIGO, width=6)
    d.text((6 + p * 0.6 + 30 - l, 2 + 20 - t), txt, font=f, fill=BLANC)
    return im

def bloc(principal, secondaire):
    if not principal: return fleche(secondaire)
    a = texte_gras(principal, 128)
    if not secondaire: return a
    b = fleche(secondaire)
    im = Image.new("RGBA", (max(a.width, b.width), a.height + b.height - 34), (0, 0, 0, 0))
    im.alpha_composite(a, ((im.width - a.width) // 2, 0))
    im.alpha_composite(b, ((im.width - b.width) // 2, a.height - 34))
    return im

persos = {n: Image.open(f"{PROMO}/{n}.webp").convert("RGBA") for n in ["poisson-globe", "poisson-clown", "pieuvre", "blobfish", "crabe", "huitre"]}

def carte(fichier, nom, pouvoir, couleur):
    """Carte de coureur : pastille ronde à la couleur du perso, le perso qui en dépasse, son nom et son pouvoir."""
    n = texte_gras(nom, 74, JAUNE, 9)
    fin = max(700, 282 + n.width + 30)   # la carte s'allonge avec le nom
    im = Image.new("RGBA", (fin + 10, 330), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((150, 120, fin, 300), radius=40, fill=(110, 20, 50, 255))
    d.rounded_rectangle((150, 110, fin, 290), radius=40, fill=VIOLET + (255,), outline=INDIGO, width=7)
    d.ellipse((10, 50, 270, 310), fill=INDIGO + (255,))
    d.ellipse((14, 40, 266, 292), fill=couleur + (255,), outline=INDIGO, width=7)
    p = persos[fichier]; e = 280 / p.height
    p = p.resize((int(p.width * e), 280), Image.LANCZOS)
    im.alpha_composite(p, (140 - p.width // 2, 6))
    im.alpha_composite(n, (282, 92))
    fp = police(44); d.text((300, 212), pouvoir, font=fp, fill=BLANC)
    return im

def poser(fond, calque, cx, cy, echelle=1.0, alpha=1.0, angle=0.0):
    if echelle <= 0.01 or alpha <= 0.01: return
    c = calque if echelle == 1 else calque.resize((max(1, int(calque.width * echelle)), max(1, int(calque.height * echelle))), Image.LANCZOS)
    if angle: c = c.rotate(angle, resample=Image.BICUBIC, expand=True)
    if alpha < 1:
        c = c.copy(); c.putalpha(c.getchannel("A").point(lambda v: int(v * alpha)))
    fond.paste(c, (int(cx - c.width / 2), int(cy - c.height / 2)), c)   # le fond est opaque : coller avec le masque suffit

def pop(t, debut, fin, entree=0.3, sortie=0.15):
    """Échelle et opacité : entrée en rebond, sortie rapide."""
    if t < debut or t >= fin: return 0, 0
    e = min(1, (t - debut) / entree); s = min(1, (fin - t) / sortie)
    return (0.55 + 0.45 * ease_back(e)) * (0.85 + 0.15 * s), min(1, e * 2) * s

def glisse(t, debut, fin, entree=0.22, sortie=0.16):
    """Décalage horizontal (0 = en place) : arrive vite d'un côté, repart de l'autre."""
    if t < debut or t >= fin: return None
    e, s = min(1, (t - debut) / entree), min(1, (fin - t) / sortie)
    return (1 - ease_out(e)) * -1 + (1 - ease_out(s)) * 1

def volet(im, u):
    """Volet de transition : bandes en biais jaune, framboise, indigo qui balaient l'écran de gauche à droite (u de 0 à 1)."""
    bandes = [(JAUNE, 150), (FRAMBOISE, 150), (INDIGO, 2500), (FRAMBOISE, 150), (JAUNE, 150)]
    total = sum(l for _, l in bandes); biais = int(H * math.tan(math.radians(18)))
    x = -total - biais + u * (W + total + biais * 2)
    d = ImageDraw.Draw(im)
    for c, l in bandes:
        d.polygon([(x + biais, 0), (x + l + biais, 0), (x + l, H), (x, H)], fill=c + (255,))
        x += l

blocs = [(d, f, bloc(p, s), x, y, ang) for d, f, p, s, x, y, ang in TEXTES]
cartes = [(d, f, carte(*c)) for d, f, *c in CARTES]
ONO = r"D:/Cours/MMI/S5/SAE501/sae501/sae501-unity-anatidae/Assets/Plouf/Resources/Onomatopees"
def bulle(nom, largeur):
    """Onomatopée du jeu (images 3D de crea/outils/onomatopees.py), à la largeur voulue."""
    im = Image.open(f"{ONO}/{nom}.png").convert("RGBA")
    return im.resize((largeur, int(im.height * largeur / im.width)), Image.LANCZOS)
onos = [(d, f, bulle(nom, largeur), x, y, ang) for d, f, nom, largeur, x, y, ang in ONOS]
titre_fin = texte_gras(FIN["texte"], 150, JAUNE, 14)
fleche_fin = fleche(FIN["pastille"], 70)

os.makedirs(SORTIE, exist_ok=True)
nfin = int(FIN["duree"] * FPS)
total = sum(n for _, _, n in PLANS) + nfin
assert total == 20 * FPS, f"{total} images au lieu de {20 * FPS}"
# volet : 12 images centrées sur la coupe ; au milieu, l'indigo couvre tout l'écran, c'est là qu'on change de plan
DV = 12
def habiller(im, f, t):
    for d, fi, b, x, y, ang in blocs:
        e, a = pop(t, d, fi); poser(im, b, x, y, e, a, ang)
    for d, fi, c in cartes:
        g = glisse(t, d, fi)
        if g is not None: poser(im, c, 60 + c.width / 2 + g * 900, 850)
    for d, fi, o, x, y, ang in onos:
        e, a = pop(t, d, fi, 0.18, 0.12)
        if e: e *= 1 + 0.04 * math.sin((t - d) * 40) * math.exp(-(t - d) * 5)   # tremblote comme de la gelée, comme dans le jeu
        poser(im, o, x, y, e, a, ang)
    for c in FLASHS:
        if 0 <= f - c < 4: im.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(200 * (1 - (f - c) / 4)))))
    for c in VOLETS:
        if -DV // 2 <= f - c < DV // 2: volet(im, (f - c + DV / 2 + 0.5) / DV)
    return im

f = 0
for plan, debut, n in PLANS:
    for k in range(n):
        if not APERCU or f % 10 == 0:
            im = habiller(cadre(plan, debut, k, n).convert("RGBA"), f, f / FPS)
            im.convert("RGB").save(os.path.join(SORTIE, f"{f:04d}.jpg"), quality=95)
        f += 1

# carton de fin : la dernière image floutée sous un voile indigo, les 6 persos qui sautent un par un, le titre
dernier_plan, dernier_debut, dernier_n = PLANS[-1]
fond = cadre(dernier_plan, dernier_debut, dernier_n - 1, dernier_n).filter(ImageFilter.GaussianBlur(14)).convert("RGBA")
voile = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dv = ImageDraw.Draw(voile)
for y in range(H): dv.line((0, y, W, y), fill=(26, 11, 76, int(150 + 80 * y / H)))
fond.alpha_composite(voile)
places = [("crabe", 330, 905, 330), ("pieuvre", 600, 870, 300), ("poisson-globe", 960, 820, 400), ("poisson-clown", 1290, 870, 300), ("huitre", 1580, 905, 290), ("blobfish", 1800, 960, 250)]
ordre = ["poisson-globe", "pieuvre", "poisson-clown", "crabe", "huitre", "blobfish"]
debut_fin = f
for k in range(nfin):
    t = k / FPS
    if not APERCU or f % 10 == 0:
        im = fond.copy()
        for nom, x, y, h in places:
            d = 0.12 + 0.08 * ordre.index(nom)
            e = borne((t - d) / 0.35)
            if e > 0:
                flotte = 6 * math.sin(2 * math.pi * (t * 0.8 + x / 500))
                poser(im, persos[nom], x, y + flotte, (0.4 + 0.6 * ease_back(e)) * h / persos[nom].height, min(1, e * 2))
        e = borne((t - 0.05) / 0.35)
        poser(im, titre_fin, W / 2, 470, 0.5 + 0.5 * ease_back(e), min(1, e * 2), -2)
        g = glisse(t, 0.4, 99)
        if g is not None: poser(im, fleche_fin, W / 2 + g * 1400, 625)
        for c in VOLETS:
            if 0 <= f - c < DV // 2: volet(im, (f - c + DV / 2 + 0.5) / DV)
        im.convert("RGB").save(os.path.join(SORTIE, f"{f:04d}.jpg"), quality=95)
    f += 1
print(f, "images")
