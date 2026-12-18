# Planche du HUD de course : toutes les pièces de l'atlas (Resources/Hud), montées comme dans le jeu.
# Les positions, tailles et couleurs sont recopiées de Scripts/Interface/Hud.cs, Texte3D.cs et Ui.cs :
# si le HUD change dans Unity, changer ici aussi.
#   python outils/planche_hud.py            (depuis crea/)  ->  hud/planche.png
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

CREA = Path(__file__).resolve().parents[1]
PLOUF = CREA.parent / "sae501-unity-anatidae" / "Assets" / "Plouf"
SORTIE = Path(sys.argv[1]) if len(sys.argv) > 1 else CREA / "hud" / "planche.png"

ATLAS = Image.open(PLOUF / "Resources" / "Hud" / "Hud.png").convert("RGBA")
INFO = json.load(open(PLOUF / "Resources" / "Hud" / "Hud.json", encoding="utf-8"))
CAP, ESPACE = INFO["cap"], INFO["espace"]
PIECES = {p["n"]: p for p in INFO["pieces"]}


def hexa(h, a=1.0):
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


def alpha(c, a):
    return (c[0], c[1], c[2], a)


INDIGO, VIOLET_FONCE = hexa("1A0B4C"), hexa("48238A")
JAUNE, CYAN, CYAN_CLAIR, ROSE = hexa("FFE500"), hexa("0FCFFE"), hexa("C5FAFE"), hexa("FF6F91")
BLANC, GRIS = (1, 1, 1, 1), (0.5, 0.5, 0.5, 1)
VIOLET_CARTE, TURQUOISE = hexa("8E6BFF"), hexa("2EE6E0")

POLICE_TITRE = "C:/Windows/Fonts/seguibl.ttf"
POLICE_TEXTE = "C:/Windows/Fonts/seguisb.ttf"


# ---------- petites briques d'image (alpha prémultiplié pour redimensionner et tourner) ----------

def poser(cv, im, x, y):
    x, y = int(round(x)), int(round(y))
    g, h = max(0, -x), max(0, -y)
    d, b = min(im.width, cv.width - x), min(im.height, cv.height - y)
    if d > g and b > h:
        cv.alpha_composite(im.crop((g, h, d, b)), (x + g, y + h))


def redim(im, w, h):
    return im.convert("RGBa").resize((max(1, round(w)), max(1, round(h))), Image.LANCZOS).convert("RGBA")


def teinter(im, c):
    a = np.asarray(im).astype(np.float32) / 255
    a *= np.array(c, np.float32)
    return Image.fromarray((a * 255 + 0.5).clip(0, 255).astype(np.uint8))


def piece(nom):
    """La pièce de l'atlas et son pivot (en pixels depuis le haut à gauche ; Unity compte depuis le bas)."""
    p = PIECES[nom]
    haut = ATLAS.height - p["y"] - p["h"]
    return ATLAS.crop((p["x"], haut, p["x"] + p["w"], haut + p["h"])), (p["px"], p["h"] - p["py"])


def poser_piece(cv, nom, hauteur, x, y, pivot=(0.5, 0.5), couleur=BLANC):
    """Comme Hud.Piece : la pièce à la hauteur voulue, son pivot (fraction, Unity : y vers le haut) en (x, y)."""
    im, _ = piece(nom)
    k = hauteur / im.height
    im = redim(teinter(im, couleur), im.width * k, hauteur)
    poser(cv, im, x - pivot[0] * im.width, y - (1 - pivot[1]) * im.height)
    return im.size


def disque(cv, cx, cy, diametre, couleur, remplissage=1.0):
    """Ui.Rond en Image (rempli de bas en haut si remplissage < 1)."""
    s, D = 4, int(math.ceil(diametre)) + 2
    m = Image.new("L", (D * s, D * s), 0)
    o = (D * s - diametre * s) / 2
    ImageDraw.Draw(m).ellipse((o, o, o + diametre * s, o + diametre * s), fill=255)
    if remplissage < 1:
        ImageDraw.Draw(m).rectangle((0, 0, D * s, o + (1 - remplissage) * diametre * s), fill=0)
    m = m.resize((D, D), Image.LANCZOS)
    im = Image.new("RGBA", (D, D), tuple(round(v * 255) for v in couleur[:3]) + (0,))
    im.putalpha(m.point(lambda v: round(v * couleur[3])))
    poser(cv, im, cx - D / 2, cy - D / 2)


# ---------- Texte3D ----------

def mise_en_page(texte, taille, fixes=False):
    k = taille / CAP
    chasse = max(PIECES[str(d)]["av"] for d in range(10)) if fixes else 0
    x, lettres = 0.0, []
    for i, c in enumerate(texte):
        nom = "x" if c in "x×" else c.upper()
        if c == " " or nom not in PIECES:
            x += ESPACE * k
            continue
        av, dx = PIECES[nom]["av"] * k * 0.9, 0.0
        if fixes and c.isdigit():
            dx = (chasse * k * 0.9 - av) / 2
            av = chasse * k * 0.9
        lettres.append((nom, x + dx, ((i * 7 + ord(c) * 13) % 7 - 3) * 1.4))   # un peu de travers, comme Texte3D
        x += av + 0.03 * taille
    return lettres, x


def largeur(texte, taille, fixes=False):
    return mise_en_page(texte, taille, fixes)[1]


def ecrire(cv, texte, taille, couleur, x, y, alignement="g", fixes=False):
    """(x, y) = début (ou milieu, ou fin) de la ligne de base, comme l'ancre d'un Texte3D."""
    lettres, l = mise_en_page(texte, taille, fixes)
    x += {"g": 0, "c": -l / 2, "d": -l}[alignement]
    k = taille / CAP
    for nom, lx, angle in lettres:
        im, (px, py) = piece(nom)
        im = redim(teinter(im, couleur), im.width * k, im.height * k)
        px, py = px * k, py * k
        m = int(max(im.size) * 0.3) + 2
        grand = Image.new("RGBa", (im.width + 2 * m, im.height + 2 * m))
        grand.paste(im.convert("RGBa"), (m, m))
        grand = grand.rotate(angle, resample=Image.BICUBIC, center=(m + px, m + py)).convert("RGBA")
        poser(cv, grand, x + lx - (m + px), y - (m + py))
    return l


# ---------- les morceaux du HUD ----------

def jauge(cv, cx, cy, e, anneau, bouton, nom, couleur, valeur, active=True, compte=None):
    """Hud.CreerJauge + MajJauge : (cx, cy) = centre de la bulle."""
    d = 150 * e
    c = couleur if active else GRIS
    pleine = active and valeur >= 1
    dl = d * 0.63
    disque(cv, cx, cy, dl, alpha(INDIGO, 0.6))
    if valeur > 0:
        liquide = tuple(c[i] + (1 - c[i]) * 0.25 for i in range(3)) + (1,) if pleine else alpha(c, 0.85)
        disque(cv, cx, cy, dl, liquide, min(1, valeur))
    poser_piece(cv, "reflet", d, cx, cy)
    poser_piece(cv, anneau, d, cx, cy)
    ecrire(cv, bouton, 42 * e, BLANC if pleine else alpha(BLANC, 0.7), cx, cy + 16 * e, "c")
    ecrire(cv, nom, 22 * max(e, 0.75), c if pleine else alpha(c, 0.6), cx, cy + d / 2 + 30 * e, "c")
    if compte is not None:
        ecrire(cv, compte, 30 * e, ROSE, cx + 50 * e, cy + 62 * e)


def donnees(nom):
    return json.load(open(PLOUF / "Donnees" / f"{nom}.json", encoding="utf-8"))


class Carte:
    """Hud.DessinerCarte : la mini-carte (texture de 512), et où tombe un point de la piste dessus."""

    def __init__(self, d):
        n = 512
        pts = np.array(d["points"], float).reshape(-1, 3)
        P = np.stack([-pts[:, 0], -pts[:, 1]], 1)      # Piste.Convertir : (x, z) de Unity
        Y = pts[:, 2]
        mn, mx = P.min(0), P.max(0)
        cote = (mx - mn).max() * 1.12 + 24
        centre = (mn + mx) / 2
        self.cmin, self.cmax = centre - cote / 2, centre + cote / 2
        self.P = P
        px = (P - self.cmin) / (self.cmax - self.cmin) * n
        surf = d.get("surfaces") or [0.0]
        N = len(pts)
        sous = [surf[i % len(surf)] - Y[i] > 2 for i in range(N)]
        couleurs = np.zeros((n, n, 4), np.float32)     # ligne 0 = en bas, comme une texture Unity

        def couche(rayon, decalage, fcol):
            a_max = np.zeros((n, n), np.float32)
            teinte = np.zeros((n, n, 4), np.float32)
            for i in range(0, N, 2):
                cx, cy = px[i] + decalage
                x0, x1 = max(0, math.floor(cx - rayon - 1)), min(n - 1, math.ceil(cx + rayon + 1))
                y0, y1 = max(0, math.floor(cy - rayon - 1)), min(n - 1, math.ceil(cy + rayon + 1))
                xs = np.arange(x0, x1 + 1) + 0.5
                ys = np.arange(y0, y1 + 1) + 0.5
                a = np.clip(rayon - np.hypot(xs[None, :] - cx, ys[:, None] - cy) + 0.5, 0, 1)
                sa, st = a_max[y0:y1 + 1, x0:x1 + 1], teinte[y0:y1 + 1, x0:x1 + 1]
                plus = a > sa
                sa[plus] = a[plus]
                st[plus] = fcol(i)
            a = a_max * teinte[..., 3]
            ok = a > 0
            sortie = a + couleurs[..., 3] * (1 - a)
            for k in range(3):
                couleurs[..., k][ok] = ((teinte[..., k] * a + couleurs[..., k] * couleurs[..., 3] * (1 - a))[ok] / sortie[ok])
            couleurs[..., 3][ok] = sortie[ok]

        couche(15, np.array([6, -9]), lambda i: alpha(INDIGO, 0.5))
        couche(14, np.zeros(2), lambda i: INDIGO)
        couche(11.5, np.zeros(2), lambda i: BLANC)
        couche(8, np.zeros(2), lambda i: VIOLET_CARTE if sous[i] else TURQUOISE)
        couche(2.4, np.array([-2.5, 3]), lambda i: alpha(BLANC, 0.55))
        # la ligne d'arrivée en damier
        a = px[0]
        dr = (px[2] - a) / np.linalg.norm(px[2] - a)
        nr = np.array([-dr[1], dr[0]])
        for cy in range(-2, 2):
            for cx in range(2):
                col = BLANC if (cx + cy) % 2 == 0 else INDIGO
                coin = a + nr * (cy * 4) + dr * (cx * 4 - 4)
                for v in range(4):
                    for u in range(4):
                        p = coin + nr * (v + 0.5) + dr * (u + 0.5)
                        x, y = int(round(p[0])), int(round(p[1]))
                        if 0 <= x < n and 0 <= y < n:
                            couleurs[y, x] = col
        self.image = Image.fromarray((np.flipud(couleurs) * 255 + 0.5).clip(0, 255).astype(np.uint8), "RGBA")

    def vers(self, i, taille):
        """Point i de la piste sur la carte affichée en taille x taille (depuis le bas à gauche, y vers le haut)."""
        return (self.P[i] - self.cmin) / (self.cmax - self.cmin) * taille


def tete(cv, perso, x, y, h, moi=False):
    if moi:
        poser_piece(cv, "tete_" + perso, h * 1.25, x, y, couleur=alpha(JAUNE, 0.8))   # le halo qui bat
    poser_piece(cv, "tete_" + perso, h, x, y)


def ecran(cv, zx, zy, zw, zh, e, joueur, carte, coureurs, moi, capa, ulti, place, message=None):
    """Hud.Construire + Update dans la zone (zx, zy, zw, zh) de l'image (y vers le bas)."""
    bas, droite = zy + zh, zx + zw
    # les jauges
    nc = largeur(capa[0], 22 * max(e, 0.75))
    nu = largeur(ulti[0], 22 * max(e, 0.75))
    jauge(cv, zx + 108 * e, zy + 104 * e, e, "bulle_capacite", "B5", capa[0], JAUNE, capa[1])
    xu = max(322 * e, 108 * e + (nc + nu) / 2 + 18 * e)
    jauge(cv, zx + xu, zy + 104 * e, e, "bulle_ulti", "B6", ulti[0], ROSE, ulti[1], ulti[2] > 0, f"x{ulti[2]}")
    # le chrono
    ecrire(cv, "01:12,48", 46 * e, CYAN_CLAIR, droite - 40 * e, zy + 78 * e, "d", fixes=True)
    # le tour et les perles
    l = ecrire(cv, "TOUR", 30 * e, CYAN_CLAIR, zx + 44 * e, bas - 148 * e)
    ecrire(cv, "2/3", 66 * e, JAUNE, zx + 44 * e + l + 12 * e, bas - 148 * e)
    poser_piece(cv, "perle", 86 * e, zx + 40 * e, bas - 30 * e, (0, 0))
    ecrire(cv, "x12", 60 * e, BLANC, zx + 136 * e, bas - 50 * e)
    # la place et J1 / J2
    poser_piece(cv, f"rang_{place}", 200 * e, droite - 30 * e, bas - 22 * e, (1, 0))
    ecrire(cv, f"J{joueur + 1}", 34 * e, JAUNE if joueur == 0 else CYAN, droite - 48 * e, bas - 240 * e, "d")
    # la mini-carte et les têtes
    T = 330 * e
    gx, by = droite - 40 * e - T, zy + zh / 2 - 70 * e + T / 2
    poser(cv, redim(carte.image, T, T), gx, by - T)
    for k, (perso, i) in enumerate(coureurs):     # du dernier au premier, puis soi-même par-dessus
        if k == moi:
            continue
        p = carte.vers(i, T)
        tete(cv, perso, gx + p[0], by - p[1], 56 * e)
    perso, i = coureurs[moi]
    p = carte.vers(i, T)
    tete(cv, perso, gx + p[0], by - p[1], 76 * e, moi=True)
    if message:
        ecrire(cv, message, 100 * e, JAUNE, zx + zw / 2, zy + zh / 2 - 110 * e, "c")


def fond(chemin, w, h):
    im = Image.open(chemin).convert("RGBA")
    k = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    g, t = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((g, t, g + w, t + h))


def maquette_plein(carte):
    cv = fond(CREA / "niveaux" / "tout-a-l-egout" / "vue_chute.png", 1920, 1080)
    # 6 coureurs, du dernier au premier ; on est 3e
    coureurs = [("huitre", 150), ("blobfish", 175), ("crabe", 200), ("globe", 222), ("pieuvre", 240), ("clown", 262)]
    ecran(cv, 0, 0, 1920, 1080, 1.0, 0, carte, coureurs, 3,
          ("GONFLÉ", 0.55), ("PIQUANTS", 1.0, 3), 3, "TOUR 2")
    return cv


def maquette_partage(carte):
    cv = Image.new("RGBA", (1920, 1080))
    cv.alpha_composite(fond(CREA / "niveaux" / "tout-a-l-egout" / "vue_cuvette.png", 1920, 540), (0, 0))
    cv.alpha_composite(fond(CREA / "niveaux" / "tout-a-l-egout" / "vue_tuyau.png", 1920, 540), (0, 540))
    coureurs = [("huitre", 150), ("pieuvre", 175), ("crabe", 200), ("globe", 222), ("blobfish", 240), ("clown", 262)]
    ecran(cv, 0, 0, 1920, 540, 0.6, 0, carte, coureurs, 3, ("GONFLÉ", 1.0), ("PIQUANTS", 0.4, 3), 3)
    ecran(cv, 0, 540, 1920, 540, 0.6, 1, carte, coureurs, 1, ("CLAQUES", 0.3), ("INVISIBLE", 0.0, 0), 5)
    return cv


# ---------- la planche ----------

def main():
    W = 2400
    cv = Image.new("RGBA", (W, 4200))
    dessin = ImageDraw.Draw(cv)
    titre = ImageFont.truetype(POLICE_TITRE, 46)
    gros_titre = ImageFont.truetype(POLICE_TITRE, 84)
    legende = ImageFont.truetype(POLICE_TEXTE, 26)
    jaune = tuple(round(v * 255) for v in JAUNE[:3])
    clair = tuple(round(v * 255) for v in CYAN_CLAIR[:3])
    M = 80

    def section(y, texte, sous_titre=None):
        dessin.text((M, y), texte, font=titre, fill=jaune)
        if sous_titre:
            x = M + dessin.textlength(texte, font=titre) + 24
            dessin.text((x, y + 18), sous_titre, font=legende, fill=clair)
        return y + 80

    def note(x, y, texte, centre=True):
        l = dessin.textlength(texte, font=legende)
        dessin.text((x - l / 2 if centre else x, y), texte, font=legende, fill=clair)

    def rangee(mots, taille, couleur, y, ecart, interligne):
        """Des mots à la suite, avec retour à la ligne quand ça dépasse ; renvoie le bas de la dernière ligne."""
        x = M
        for mot in mots:
            l = largeur(mot, taille)
            if x > M and x + l > W - M:
                x, y = M, y + interligne
            ecrire(cv, mot, taille, couleur, x, y + taille + 12)
            x += l + ecart
        return y + interligne

    y = 60
    dessin.text((M, y), "LE HUD DE COURSE", font=gros_titre, fill=jaune)
    note(M + 6, y + 110, "Bloub Bloub Racing : toutes les pièces du HUD, à la taille du jeu en 1920 x 1080 "
         "(atlas rendu dans Blender par outils/hud.py, monté par code dans Unity)", centre=False)
    y += 190

    # 1. les deux écrans
    egout = Carte(donnees("tout_a_l_egout"))
    y = section(y, "À L'ÉCRAN", "plein écran, et écran partagé (tout à 60 %)")
    lv = (W - 2 * M - 40) // 2
    hv = round(lv * 9 / 16)
    for k, im in enumerate((maquette_plein(egout), maquette_partage(egout))):
        x = M + k * (lv + 40)
        petit = redim(im, lv, hv)
        masque = Image.new("L", (lv, hv), 0)
        ImageDraw.Draw(masque).rounded_rectangle((0, 0, lv - 1, hv - 1), 18, fill=255)
        petit.putalpha(Image.fromarray(np.minimum(np.asarray(petit.getchannel("A")), np.asarray(masque))))
        dessin.rounded_rectangle((x - 4, y - 4, x + lv + 3, y + hv + 3), 22, fill=(255, 255, 255, 255))
        poser(cv, petit, x, y)
        note(x + lv / 2, y + hv + 14, ("Plein écran (Tout à l'égout)", "Écran partagé : J1 en haut, J2 en bas")[k])
    y += hv + 90

    # 2. les jauges
    y = section(y, "LES JAUGES", "en haut à gauche : B5 compétence (anneau jaune), B6 ulti (anneau rose)")
    etats = [
        ("bulle_capacite", "B5", "GIFLES", JAUNE, 0.0, True, None, "vide (15 s au départ)"),
        ("bulle_capacite", "B5", "PINCE", JAUNE, 0.55, True, None, "se recharge"),
        ("bulle_capacite", "B5", "GONFLÉ", JAUNE, 1.0, True, None, "prête : gonfle et bat"),
        ("bulle_ulti", "B6", "PIQUANTS", ROSE, 0.4, True, "x4", "se remplit (8 perles)"),
        ("bulle_ulti", "B6", "BOOMERANG", ROSE, 1.0, True, "x2", "prête, 2 ultis restants"),
        ("bulle_ulti", "B6", "SMACK", ROSE, 0.0, False, "x0", "grise : plus d'ulti"),
    ]
    pas = (W - 2 * M) / len(etats)
    for k, (an, b, nom, c, v, act, cpt, texte) in enumerate(etats):
        cx = M + pas * (k + 0.5)
        jauge(cv, cx, y + 95, 1.0, an, b, nom, c, v, act, cpt)
        note(cx, y + 230, texte)
    y += 310

    # 3. les places
    y = section(y, "LA PLACE", "en bas à droite ; elle saute et s'écrase quand elle change")
    couleurs = ["or", "argent", "orange", "cyan", "violet", "rose"]
    pas = (W - 2 * M) / 6
    for r in range(1, 7):
        cx = M + pas * (r - 0.5)
        poser_piece(cv, f"rang_{r}", 200, cx, y + 210, (0.5, 0))
        note(cx, y + 225, couleurs[r - 1])
    y += 310

    # 4. les têtes
    y = section(y, "LES TÊTES", "sur la mini-carte ; la tienne est plus grosse, avec un halo jaune qui bat")
    persos = [("globe", "poisson-globe"), ("clown", "poisson-clown"), ("pieuvre", "pieuvre"),
              ("crabe", "crabe"), ("blobfish", "blobfish"), ("huitre", "huître")]
    pas = (W - 2 * M) / 7
    for k, (p, nom) in enumerate(persos):
        cx = M + pas * (k + 0.5)
        tete(cv, p, cx, y + 95, 140)
        note(cx, y + 210, nom)
    cx = M + pas * 6.5
    tete(cv, "globe", cx, y + 95, 140 * 76 / 56, moi=True)
    note(cx, y + 210, "toi")
    y += 280

    # 5. les mini-cartes
    y = section(y, "LA MINI-CARTE", "à droite ; violet = sous l'eau, turquoise = à la surface, damier = ligne d'arrivée")
    circuits = [("volcan_plouf", "Volcan Plouf"), ("tout_a_l_egout", "Tout à l'égout"),
                ("aquarium_englouti", "L'aquarium englouti"), ("grand_plongeon", "Le grand plongeon")]
    pas = (W - 2 * M) / 4
    for k, (f, nom) in enumerate(circuits):
        cx = M + pas * (k + 0.5)
        poser(cv, redim(Carte(donnees(f)).image, 400, 400), cx - 200, y - 10)
        note(cx, y + 395, nom)
    y += 470

    # 6. chrono, tour, perles, joueur
    y = section(y, "LES COMPTEURS", "chrono en haut à droite, tour et perles en bas à gauche, J1 / J2 au-dessus de la place")
    base = y + 110
    x = M
    x += ecrire(cv, "01:12,48", 46, CYAN_CLAIR, x, base, fixes=True) + 120
    l = ecrire(cv, "TOUR", 30, CYAN_CLAIR, x, base)
    x += l + 12 + ecrire(cv, "2/3", 66, JAUNE, x + l + 12, base) + 120
    poser_piece(cv, "perle", 86, x, base + 20, (0, 0))
    x += ecrire(cv, "x12", 60, BLANC, x + 96, base) + 96 + 120
    x += ecrire(cv, "J1", 34, JAUNE, x, base) + 40
    ecrire(cv, "J2", 34, CYAN, x, base)
    y += 190

    # 7. les messages
    y = section(y, "LES MESSAGES", "au milieu, en jaune, les lettres tombent une à une (100 px en jeu, ici réduits)")
    y = rangee(["3", "2", "1", "PLOUF !", "TOUR 2", "DERNIER TOUR !", "VICTOIRE !", "ARRIVÉE !", "CHASSE D'EAU !",
                "LA BALEINE SOUFFLE !", "LA VAGUE !", "SUPER SAUT !", "GEYSER !"], 60, JAUNE, y, 70, 100) + 30

    # 8. les alertes
    y = section(y, "LES ALERTES", "au milieu, en rose, elles ondulent")
    y = rangee(["REPÊCHÉ !", "MAUVAIS SENS !", "HORS PISTE"], 56, ROSE, y, 90, 100) + 30

    # 9. l'alphabet
    y = section(y, "LES LETTRES", "blanches dans l'atlas, teintées par le jeu")
    lettres = [p["n"] for p in INFO["pieces"] if len(p["n"]) == 1]
    ordre = "ABCDEFGHIJKLMNOPQRSTUVWXYZ ÀÂÇÉÈÊÎÔÛ 0123456789 x:,.'-!?/()"
    lettres = [c for c in ordre if c in lettres or c == " "]
    x = M
    for c in lettres:
        if c == " ":
            x += 50
            continue
        l = largeur(c, 56)
        if x + l > W - M:
            x, y = M, y + 90
        ecrire(cv, c, 56, BLANC, x, y + 70)
        x += l + 14
    y += 140

    # le fond : dégradé indigo -> violet foncé
    H = y
    a, b = np.array(INDIGO[:3]), np.array(VIOLET_FONCE[:3])
    t = np.linspace(0, 1, H)[:, None]
    deg = ((a * (1 - t) + b * t) * 255).astype(np.uint8)
    planche = Image.fromarray(np.repeat(deg[:, None, :], W, 1), "RGB").convert("RGBA")
    planche.alpha_composite(cv.crop((0, 0, W, H)))
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    planche.convert("RGB").save(SORTIE, optimize=True)
    print(SORTIE, planche.size)


if __name__ == "__main__":
    main()
