# Textures des matières du décor (carrelage, porcelaine, cuivre, briques...) : calculées, sans raccord (elles se répètent).
# Lancer avec le Python de Blender (il a numpy) :
#   blender -b --factory-startup -P outils/textures.py -- <dossier Assets/Plouf>
# Produit :
#   Textures/Matieres_Couleur.png  4 cases de 512 px par ligne (autant de lignes qu'il faut) : RGB = multiplicateur de la couleur des sommets / 2, A = salissure
#   Textures/Matieres_Relief.png   pareil : R = lissé, G = normale y, B = occlusion, A = normale x
#   Textures/Vagues.png            normales des petites vagues (RG), sans raccord
#   Textures/Caustiques.png        deux réseaux de caustiques (R, G) : le jeu prend le minimum des deux, qui glissent
#   Textures/Ecume.png             écume de l'eau qui court (gerbes, bouillons) : R = traînées dans le sens du courant (x),
#                                  G = bouillon (bulles en grappes), B = petit relief ; « -- <dossier> ecume » : elle seule
#   Shaders/Matieres.cginc         le tableau des réglages de chaque matière (échelle, mode, salissure, lissé...)
# Unity les lit comme des Texture2DArray (une case = une tranche). La matière d'une face vient de son matériau Blender
# (propriété "matiere", voir MATIERES et export_unity.cuire).
import math
import os
import sys

import numpy as np

N = 512
COLONNES = 4   # cases par ligne ; il y a autant de lignes qu'il faut (Unity : ConstructeurEclairage.ReglerTextures)

# nom, mode (0 : projection sur les 3 axes, 1 : coordonnées de texture), échelle u, v (m par répétition),
# teinte (0 : couleur de la texture seule, 1 : multiplie la couleur des sommets), salissure (couleur des joints, rouille...),
# lissé (x), relief (force), métal (0..1), reflet (0..1)
MATIERES = [
    ("defaut", 0, 8.0, 8.0, 1.0, "808080", 1.0, 0.6, 0.0, 0.5),
    ("carrelage", 1, 1.0, 1.0, 1.0, "B8B4AC", 1.0, 1.0, 0.0, 1.0),
    ("porcelaine", 0, 24.0, 24.0, 1.0, "C9CED6", 1.0, 0.5, 0.0, 1.0),
    ("cuivre", 1, 6.0, 6.0, 1.0, "6FA897", 1.0, 1.0, 0.85, 0.9),
    ("pvc", 1, 8.0, 8.0, 1.0, "6E87A8", 1.0, 0.6, 0.0, 0.7),
    ("fonte", 1, 6.0, 6.0, 1.0, "7A3F22", 1.0, 1.0, 0.4, 0.45),
    ("brique", 1, 8.0, 4.0, 1.0, "514A58", 1.0, 1.0, 0.0, 0.35),
    ("pierre", 0, 9.0, 9.0, 1.0, "3D3A4A", 1.0, 1.0, 0.0, 0.4),
    ("vase", 0, 7.0, 7.0, 1.0, "1C3B2C", 1.0, 1.0, 0.0, 0.8),
    ("metal", 0, 3.0, 3.0, 1.0, "4A4A55", 1.0, 0.8, 0.65, 0.9),
    ("plastique", 0, 4.0, 4.0, 1.0, "808080", 1.0, 0.5, 0.0, 0.8),
    ("mousse", 0, 3.5, 3.5, 1.0, "B8DFF2", 1.0, 1.0, 0.0, 0.3),
    ("bois", 0, 3.0, 3.0, 1.0, "5C3A1E", 1.0, 0.8, 0.0, 0.3),
    ("tissu", 0, 2.5, 2.5, 1.0, "C06A90", 1.0, 1.0, 0.0, 0.05),
    ("papier", 0, 2.0, 2.0, 1.0, "D8D2C4", 1.0, 1.0, 0.0, 0.1),
    ("lampe", 0, 2.0, 2.0, 1.0, "808080", 1.0, 0.4, 0.0, 0.6),
    # L'aquarium englouti (2026-12-11)
    ("sable", 0, 7.0, 7.0, 1.0, "A8966E", 1.0, 1.0, 0.0, 0.25),
    ("roche", 0, 6.0, 6.0, 1.0, "2E2C33", 1.0, 1.0, 0.0, 0.35),
    ("beton", 0, 6.0, 6.0, 1.0, "3C4048", 1.0, 0.8, 0.0, 0.3),
    ("corail", 0, 1.6, 1.6, 1.0, "6E3A4E", 1.0, 1.0, 0.0, 0.4),
    ("tapis", 1, 2.0, 2.0, 1.0, "1C2028", 1.0, 0.9, 0.55, 0.8),
]
INDEX = {m[0]: i for i, m in enumerate(MATIERES)}

hasard = np.random.default_rng(2026)


# ---------------------------------------------------------------------------
# Outils (tout est périodique : la case se répète sans raccord)
# ---------------------------------------------------------------------------
def bruit(fmin, fmax, pente=1.0, n=N, aniso=(1.0, 1.0)):
    """Bruit fractal périodique : bruit blanc filtré dans les fréquences [fmin, fmax] (cycles par case), normalisé 0..1."""
    blanc = hasard.standard_normal((n, n))
    f = np.fft.fftfreq(n) * n
    fy, fx = np.meshgrid(f * aniso[1], f * aniso[0], indexing="ij")
    r = np.sqrt(fx * fx + fy * fy)
    filtre = np.where((r >= fmin) & (r <= fmax), 1.0 / np.maximum(r, 1.0) ** pente, 0.0)
    v = np.real(np.fft.ifft2(np.fft.fft2(blanc) * filtre))
    v -= v.min()
    return v / max(v.max(), 1e-9)


def worley(nb, n=N, graine_points=None):
    """Distance périodique au point le plus proche (F1) et au 2e (F2), en fractions de case ; et l'indice de la cellule."""
    pts = hasard.random((nb, 2)) if graine_points is None else graine_points
    y, x = np.meshgrid(np.arange(n) / n, np.arange(n) / n, indexing="ij")
    f1 = np.full((n, n), 9.0)
    f2 = np.full((n, n), 9.0)
    cellule = np.zeros((n, n), dtype=np.int32)
    for k, (px, py) in enumerate(pts):
        dx = np.abs(x - px)
        dx = np.minimum(dx, 1 - dx)
        dy = np.abs(y - py)
        dy = np.minimum(dy, 1 - dy)
        d = np.sqrt(dx * dx + dy * dy)
        plus_pres = d < f1
        f2 = np.where(plus_pres, f1, np.minimum(f2, d))
        cellule = np.where(plus_pres, k, cellule)
        f1 = np.where(plus_pres, d, f1)
    return f1, f2, cellule


def lisse_pas(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def normales(hauteur, force):
    """Normales (x, y) depuis une carte de hauteurs (différences centrées, périodiques). force : pente par pixel."""
    dx = (np.roll(hauteur, -1, axis=1) - np.roll(hauteur, 1, axis=1)) * 0.5 * force
    dy = (np.roll(hauteur, -1, axis=0) - np.roll(hauteur, 1, axis=0)) * 0.5 * force
    nz = 1.0 / np.sqrt(dx * dx + dy * dy + 1.0)
    return -dx * nz, -dy * nz


def flou(a, rayon):
    """Flou périodique (dans les fréquences)."""
    n = a.shape[0]
    f = np.fft.fftfreq(n) * n
    fy, fx = np.meshgrid(f, f, indexing="ij")
    g = np.exp(-(fx * fx + fy * fy) * (math.pi * rayon / n) ** 2 * 2)
    return np.real(np.fft.ifft2(np.fft.fft2(a) * g))


class Case:
    def __init__(self):
        self.mult = np.ones((N, N, 3))      # multiplicateur de couleur (1 = neutre)
        self.sale = np.zeros((N, N))         # salissure (joints, rouille, vert-de-gris)
        self.lisse = np.full((N, N), 0.5)
        self.occ = np.ones((N, N))
        self.hauteur = np.zeros((N, N))
        self.force = 1.0

    def gris(self, v):
        self.mult = np.repeat(v[:, :, None], 3, axis=2)


# ---------------------------------------------------------------------------
# Les matières
# ---------------------------------------------------------------------------
def defaut():
    c = Case()
    b = bruit(2, 24, 1.2)
    c.gris(0.95 + 0.08 * b)
    c.hauteur = bruit(8, 64, 1.0) * 1.5
    c.lisse[:] = 0.55
    return c


def carrelage():
    """Un carreau par case (coordonnées 0..1 sur chaque carreau) : émail bombé, joint au bord."""
    c = Case()
    y, x = np.meshgrid(np.arange(N) + 0.5, np.arange(N) + 0.5, indexing="ij")
    bord = np.minimum(np.minimum(x, N - x), np.minimum(y, N - y)) / N      # 0 au bord, 0,5 au milieu
    joint = 0.028
    sale = 1.0 - lisse_pas(joint - 0.004, joint + 0.004, bord)
    bombe = lisse_pas(joint, joint + 0.07, bord)
    ondes = bruit(1, 6, 1.5) * 0.35 + bruit(10, 40, 1.0) * 0.06
    c.hauteur = bombe * 6.0 + ondes * bombe * 1.2 - sale * 0.5 + bruit(40, 160, 0.8) * sale * 1.5
    tache = bruit(2, 12, 1.3)
    corps = 0.97 + 0.05 * tache - 0.05 * (1 - lisse_pas(joint, joint + 0.05, bord))
    c.gris(np.where(sale > 0.5, 0.85 + 0.25 * bruit(30, 160, 0.7), corps))
    c.sale = sale
    c.lisse = np.where(sale > 0.5, 0.12, 0.9 - 0.06 * tache)
    c.occ = 0.55 + 0.45 * lisse_pas(joint - 0.01, joint + 0.05, bord)
    c.force = 1.0
    return c


def porcelaine():
    c = Case()
    b = bruit(1, 6, 1.6)
    c.gris(0.985 + 0.03 * b)
    c.hauteur = bruit(1, 5, 1.8) * 3.0 + bruit(20, 90, 1.0) * 0.08
    c.lisse = 0.95 - 0.04 * bruit(3, 20, 1.0)
    return c


def cuivre():
    """Cuivre brossé dans la longueur (v), petites bosses de martelage, plaques de vert-de-gris."""
    c = Case()
    brosse = bruit(30, 240, 0.6, aniso=(1.0, 0.04))   # traits le long de v
    martele_f1, _f2, _c = worley(70)
    martele = 1 - lisse_pas(0.0, 0.07, martele_f1)
    taches = bruit(2, 10, 1.4)
    patine = lisse_pas(0.9, 1.02, taches + 0.25 * bruit(12, 60, 1.0)) * 0.55     # quelques taches discrètes
    c.gris(0.86 + 0.26 * brosse - 0.06 * martele)
    c.sale = patine
    c.hauteur = martele * 2.2 + brosse * 0.4 + patine * 0.8 + bruit(40, 200, 0.8) * patine * 1.2
    c.lisse = 0.78 + 0.1 * brosse - 0.45 * patine
    c.occ = 1.0 - 0.15 * patine
    return c


def pvc():
    c = Case()
    lignes = bruit(20, 120, 0.8, aniso=(1.0, 0.05))
    c.gris(0.97 + 0.05 * lignes + 0.03 * bruit(2, 8, 1.3))
    c.hauteur = lignes * 0.6 + bruit(2, 8, 1.5) * 0.5
    c.lisse = 0.8 + 0.06 * lignes
    return c


def fonte():
    """Fonte : grain, piqûres, coulures de rouille."""
    c = Case()
    grain = bruit(40, 250, 0.5)
    f1, _f2, _c = worley(140)
    piqures = 1 - lisse_pas(0.0, 0.022, f1)
    coulures = bruit(1, 40, 1.0, aniso=(0.12, 1.0))
    rouille = lisse_pas(0.88, 1.0, bruit(3, 16, 1.3) * 0.8 + 0.35 * coulures) * 0.55
    c.gris(0.84 + 0.22 * grain - 0.1 * piqures)
    c.sale = rouille
    c.hauteur = grain * 1.6 - piqures * 2.5 + rouille * bruit(30, 160, 0.8) * 2.0
    c.lisse = 0.32 + 0.12 * grain - 0.2 * rouille
    c.occ = 1.0 - 0.35 * piqures
    return c


def brique():
    """Appareil en panneresse : 4 briques par rang, 8 rangs par case, joints creux."""
    c = Case()
    y, x = np.meshgrid(np.arange(N) + 0.5, np.arange(N) + 0.5, indexing="ij")
    hb, lb = N / 8, N / 4
    rang = np.floor(y / hb).astype(int)
    xr = (x + (rang % 2) * lb / 2) % N
    col = np.floor(xr / lb).astype(int)
    ux, uy = (xr % lb) / lb, (y % hb) / hb
    # bords un peu irréguliers
    deforme = (bruit(16, 64, 1.0) - 0.5) * 0.06
    dx = np.minimum(ux, 1 - ux) * lb + deforme * lb
    dy = np.minimum(uy, 1 - uy) * hb + deforme * hb
    d = np.minimum(dx, dy)
    joint = 1.0 - lisse_pas(4.0, 6.5, d)
    brique_id = (rang * 7 + col * 13) % 64
    teintes = hasard.random((64, 3))
    base = 0.78 + 0.34 * teintes[brique_id, 0]
    chaud = (teintes[brique_id, 1] - 0.5) * 0.12
    grain = bruit(30, 200, 0.7)
    eclats = lisse_pas(0.72, 0.85, bruit(8, 40, 1.0))
    v = base * (0.9 + 0.2 * grain) * (1 - 0.15 * eclats)
    c.mult = np.stack([v * (1 + chaud), v, v * (1 - chaud)], axis=2)
    c.mult = np.where(joint[:, :, None] > 0.5, (0.8 + 0.3 * bruit(40, 200, 0.6))[:, :, None], c.mult)
    c.sale = joint
    bombe = lisse_pas(3.0, 14.0, d)
    c.hauteur = bombe * 5.0 + grain * 0.9 - eclats * 1.6 - joint * 2.0
    c.lisse = np.where(joint > 0.5, 0.15, 0.32 + 0.15 * bruit(2, 10, 1.2))
    c.occ = 0.5 + 0.5 * lisse_pas(1.0, 8.0, d)
    return c


def pierre():
    """Grandes dalles de quai, joints irréguliers, fissures, usure."""
    c = Case()
    pts = []
    for i in range(3):
        for j in range(3):
            pts.append(((i + 0.5 + hasard.uniform(-0.25, 0.25)) / 3, (j + 0.5 + hasard.uniform(-0.25, 0.25)) / 3))
    f1, f2, cel = worley(len(pts), graine_points=np.array(pts))
    bord = (f2 - f1) * N
    joint = 1.0 - lisse_pas(3.0, 5.5, bord)
    fiss1, fiss2, _c = worley(26)
    fissure = (1 - lisse_pas(0.0, 0.006, fiss2 - fiss1)) * lisse_pas(0.55, 0.7, bruit(3, 12, 1.2))
    teinte = hasard.random(len(pts))[cel]
    grain = bruit(20, 220, 0.6)
    use = bruit(2, 10, 1.3)
    c.gris((0.82 + 0.25 * teinte) * (0.88 + 0.22 * grain) * (1 - 0.3 * fissure))
    c.sale = np.maximum(joint, fissure)
    c.hauteur = lisse_pas(2.0, 18.0, bord) * 4.0 + grain * 1.2 + use * 2.0 - fissure * 2.0
    c.lisse = 0.3 + 0.25 * use - 0.15 * joint
    c.occ = 0.6 + 0.4 * lisse_pas(1.0, 10.0, bord)
    return c


def vase():
    """Vase verte et algues : mouillée, bosselée."""
    c = Case()
    f1, f2, _c = worley(55)
    paquets = lisse_pas(0.0, 0.09, f1)
    b = bruit(3, 30, 1.1)
    c.gris(0.78 + 0.32 * b + 0.1 * (1 - paquets))
    c.sale = lisse_pas(0.55, 0.8, bruit(4, 20, 1.2))
    c.hauteur = (1 - paquets) * 3.0 + b * 2.0 + bruit(40, 160, 0.8) * 0.6
    c.lisse = 0.75 + 0.15 * b
    c.occ = 0.75 + 0.25 * (1 - paquets * 0.5)
    return c


def metal():
    c = Case()
    brosse = bruit(30, 250, 0.6, aniso=(0.04, 1.0))
    rayures = np.zeros((N, N))
    y, x = np.meshgrid(np.arange(N), np.arange(N), indexing="ij")
    for _ in range(40):
        a = hasard.uniform(0, math.pi)
        x0, y0 = hasard.uniform(0, N), hasard.uniform(0, N)
        dist = np.abs((x - x0) * math.sin(a) - (y - y0) * math.cos(a))
        long = np.abs((x - x0) * math.cos(a) + (y - y0) * math.sin(a))
        rayures = np.maximum(rayures, (1 - lisse_pas(0.0, 1.2, dist)) * (1 - lisse_pas(20, 60, long)))
    c.gris(0.9 + 0.18 * brosse + 0.1 * rayures)
    c.hauteur = brosse * 0.5 - rayures * 0.8
    c.lisse = 0.72 + 0.12 * brosse - 0.1 * rayures
    return c


def plastique():
    c = Case()
    c.gris(0.985 + 0.03 * bruit(2, 8, 1.4))
    c.hauteur = bruit(30, 150, 0.9) * 0.35 + bruit(2, 6, 1.5) * 0.3
    c.lisse[:] = 0.86
    return c


def mousse():
    """Mousse de savon : des bulles rondes de toutes tailles, serrées, bombées (calottes de sphères)."""
    c = Case()
    h = np.zeros((N, N))
    y, x = np.meshgrid(np.arange(N), np.arange(N), indexing="ij")
    for nb, rmin, rmax in ((60, 30, 55), (260, 10, 24), (900, 3, 9)):
        for _ in range(nb):
            cx, cy, r = hasard.uniform(0, N), hasard.uniform(0, N), hasard.uniform(rmin, rmax)
            dx = (x - cx + N / 2) % N - N / 2
            dy = (y - cy + N / 2) % N - N / 2
            d2 = (dx * dx + dy * dy) / (r * r)
            calotte = np.sqrt(np.clip(1 - d2, 0, 1)) * r
            h = np.maximum(h, calotte)
    hn = h / h.max()
    c.gris(0.9 + 0.12 * hn)
    c.hauteur = h * 0.35
    c.lisse = 0.4 + 0.35 * hn
    c.occ = 0.6 + 0.4 * lisse_pas(0.0, 0.25, hn)
    return c


def bois():
    c = Case()
    y, x = np.meshgrid(np.arange(N) / N, np.arange(N) / N, indexing="ij")
    deforme = bruit(1, 6, 1.5) * 2.0 + bruit(6, 30, 1.0) * 0.3
    veines = 0.5 + 0.5 * np.sin((x * 10 + deforme) * 2 * math.pi)
    fibres = bruit(60, 250, 0.6, aniso=(1.0, 0.05))
    v = 0.8 + 0.25 * veines + 0.1 * fibres
    c.mult = np.stack([v * 1.04, v, v * 0.94], axis=2)
    c.hauteur = veines * 0.8 + fibres * 0.6
    c.lisse = 0.4 + 0.1 * veines
    return c


def tissu():
    c = Case()
    fibres = bruit(80, 256, 0.4)
    bouclettes = bruit(20, 60, 1.0)
    c.gris(0.85 + 0.2 * fibres + 0.1 * bouclettes)
    c.hauteur = fibres * 2.0 + bouclettes * 2.5
    c.lisse = 0.05 + 0.05 * fibres
    c.occ = 0.75 + 0.25 * bouclettes
    return c


def papier():
    """Papier toilette gaufré en losanges matelassés."""
    c = Case()
    y, x = np.meshgrid(np.arange(N) / N, np.arange(N) / N, indexing="ij")
    k = 6
    a = (x + y) * k
    b = (x - y) * k
    losange = np.minimum(np.abs(a - np.round(a)), np.abs(b - np.round(b)))
    coussin = lisse_pas(0.0, 0.35, losange)
    fibres = bruit(60, 256, 0.5)
    c.gris(0.95 + 0.06 * coussin + 0.04 * fibres)
    c.hauteur = coussin * 4.0 + fibres * 0.8
    c.lisse = 0.08 + 0.05 * coussin
    c.occ = 0.7 + 0.3 * coussin
    return c


def lampe():
    """Verre dépoli des lampes : nid d'abeille léger."""
    c = Case()
    f1, f2, _c = worley(36)
    alveole = lisse_pas(0.0, 0.03, f2 - f1)
    c.gris(0.9 + 0.12 * alveole)
    c.hauteur = alveole * 2.0
    c.lisse = 0.6 + 0.2 * alveole
    return c


def sable():
    """Sable de bassin : longues rides ondulées, grain fin, taches plus sombres (mouillé, débris)."""
    c = Case()
    y, x = np.meshgrid(np.arange(N) / N, np.arange(N) / N, indexing="ij")
    tordu = bruit(1, 4, 1.5)
    rides = 0.5 + 0.5 * np.sin(2 * math.pi * (5 * x + 2 * y) + 5.0 * tordu)
    rides = rides ** 1.6
    grain = bruit(70, 256, 0.3)
    taches = bruit(2, 9, 1.3)
    c.gris(0.92 + 0.1 * taches + 0.09 * grain - 0.07 * rides)
    c.sale = lisse_pas(0.62, 0.85, bruit(3, 14, 1.2)) * 0.35
    c.hauteur = rides * 2.2 + grain * 0.9
    c.lisse = 0.2 + 0.08 * grain
    c.occ = 0.86 + 0.14 * rides
    return c


def roche():
    """Rocaille des aquariums : gros blocs bosselés, fissures sombres, petites cavités, dépôts clairs."""
    c = Case()
    f1, f2, cel = worley(22)
    fissure = 1 - lisse_pas(0.0, 0.018, f2 - f1)
    bloc = lisse_pas(0.0, 0.16, f2 - f1)
    bosses = bruit(2, 18, 1.4)
    grain = bruit(30, 220, 0.7)
    trous1, _t, _c = worley(140)
    trou = 1 - lisse_pas(0.0, 0.012, trous1)
    teinte = hasard.random(22)[cel]
    depot = lisse_pas(0.6, 0.8, bruit(3, 20, 1.1)) * (1 - fissure)
    c.gris((0.8 + 0.22 * teinte) * (0.82 + 0.3 * bosses) * (0.9 + 0.14 * grain) * (1 - 0.45 * fissure) * (1 - 0.3 * trou)
           + 0.15 * depot)
    c.sale = np.maximum(fissure, trou * 0.8)
    c.hauteur = bloc * 4.0 + bosses * 6.0 + grain * 1.0 - trou * 1.5
    c.force = 1.2
    c.lisse = 0.22 + 0.1 * bosses - 0.1 * fissure
    c.occ = 0.55 + 0.45 * bloc * (1 - 0.5 * trou)
    return c


def beton():
    """Béton banché peint : joints des banches, trous des tiges, bullage, coulures."""
    c = Case()
    y, x = np.meshgrid(np.arange(N), np.arange(N), indexing="ij")
    joint = np.maximum(1 - lisse_pas(0.0, 2.0, np.abs((x % (N // 2)) - 0.0)),
                       1 - lisse_pas(0.0, 2.0, np.abs((y % (N // 4)) - 0.0)))
    tiges = np.zeros((N, N))
    for i in range(4):
        for j in range(8):
            cx, cy = (i + 0.5) * N / 4, (j + 0.5) * N / 8
            tiges = np.maximum(tiges, 1 - lisse_pas(3.0, 5.0, np.sqrt((x - cx) ** 2 + (y - cy) ** 2)))
    b1, _b2, _c = worley(400)
    bulle = 1 - lisse_pas(0.0, 0.006, b1)
    nuage = bruit(2, 12, 1.3)
    coulure = lisse_pas(0.7, 0.9, bruit(1, 40, 1.0, aniso=(1.0, 0.08)))
    c.gris((0.9 + 0.12 * nuage) * (1 - 0.25 * joint) * (1 - 0.3 * bulle) * (1 - 0.15 * coulure))
    c.sale = np.maximum(np.maximum(joint * 0.6, tiges * 0.8), coulure * 0.35)
    c.hauteur = nuage * 1.0 - joint * 1.5 - tiges * 1.0 - bulle * 0.6
    c.lisse = 0.3 + 0.1 * nuage
    c.occ = 1 - 0.35 * joint - 0.4 * tiges
    return c


def corail():
    """Surface de corail : petits calices (alvéoles) serrés, bords bombés."""
    c = Case()
    f1, f2, _c = worley(320)
    pore = 1 - lisse_pas(0.0, 0.022, f1)          # le creux de chaque calice
    arete = 1 - lisse_pas(0.0, 0.01, f2 - f1)     # les cloisons entre les calices
    b = bruit(2, 10, 1.3)
    c.gris((0.85 + 0.25 * arete - 0.35 * pore) * (0.9 + 0.15 * b))
    c.sale = pore * 0.7
    c.hauteur = arete * 2.0 - pore * 2.5 + b * 1.5
    c.lisse = 0.35 + 0.15 * arete
    c.occ = 1 - 0.5 * pore
    return c


def tapis():
    """Tapis roulant des tunnels (coordonnées : u en travers, v le long) : lattes d'alu rainurées, joints entre les lattes."""
    c = Case()
    y, x = np.meshgrid(np.arange(N), np.arange(N), indexing="ij")
    rainure = 0.5 + 0.5 * np.cos(2 * math.pi * x * 24 / N)          # 24 rainures par case, dans le sens de la marche
    rainure = rainure ** 3
    pas_latte = N // 6
    latte = 1 - lisse_pas(0.0, 3.0, np.minimum(y % pas_latte, pas_latte - y % pas_latte))
    usure = bruit(2, 10, 1.2, aniso=(1.0, 0.3))
    c.gris((0.85 + 0.2 * rainure) * (1 - 0.6 * latte) * (0.92 + 0.12 * usure))
    c.sale = latte * 0.9
    c.hauteur = rainure * 1.5 - latte * 2.5
    c.lisse = 0.55 + 0.2 * rainure - 0.3 * latte
    c.occ = 1 - 0.5 * latte
    return c


FABRIQUES = {"defaut": defaut, "carrelage": carrelage, "porcelaine": porcelaine, "cuivre": cuivre, "pvc": pvc, "fonte": fonte,
             "brique": brique, "pierre": pierre, "vase": vase, "metal": metal, "plastique": plastique, "mousse": mousse,
             "bois": bois, "tissu": tissu, "papier": papier, "lampe": lampe,
             "sable": sable, "roche": roche, "beton": beton, "corail": corail, "tapis": tapis}


def vagues():
    """Normales des vagues (sans raccord) pour la surface de l'eau : longues ondulations douces et quelques rides.
    Pas de grain fin : un grain de quelques centimètres fait grésiller les reflets (chaque pixel reflète un bout
    différent de la pièce) et l'eau ressemble à de l'herbe. Pente maximale réglée à ~0.7 (le shader la dose)."""
    h = bruit(2, 9, 2.2) + 0.22 * bruit(9, 22, 1.6)
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    force = 0.7 / max(float(np.percentile(np.sqrt(dx * dx + dy * dy), 97)), 1e-9)
    nx, ny = normales(h, force)
    return nx, ny


def caustiques():
    """Réseau lumineux des caustiques : bords des cellules de Worley, fins et brillants, un peu flous."""
    canaux = []
    for nb in (22, 27):
        f1, f2, _c = worley(nb)
        bord = f2 - f1
        v = 1.0 - lisse_pas(0.0, 0.032, bord)
        v = np.clip(flou(v, 1.2), 0, None) ** 1.4
        v = v * 0.9 + 0.1 * (1.0 - lisse_pas(0.0, 0.1, bord))
        canaux.append(np.clip(v / max(v.max(), 1e-6), 0, 1))
    return canaux


def ecume(n=256):
    """Écume sans raccord, en 256 px (elle se répète tous les quelques mètres et défile vite : le détail ne se voit pas).
    R : traînées allongées dans le sens x (l'eau qui court dans une gerbe) ; G : bouillon, des grappes de bulles
    (bords de cellules épais) dans des plaques irrégulières ; B : relief fin pour faire scintiller la surface."""
    tr = bruit(2, 40, 1.3, n=n, aniso=(5.0, 1.0)) * 0.75 + bruit(6, 60, 1.0, n=n, aniso=(3.0, 1.0)) * 0.25
    tr = lisse_pas(0.35, 0.85, tr)
    f1, f2, _c = worley(70, n=n)
    bulles = 1.0 - lisse_pas(0.0, 0.05, f2 - f1)
    plaques = lisse_pas(0.3, 0.75, bruit(2, 10, 1.6, n=n))
    bo = np.clip(bulles * 0.6 + plaques * 0.7 - 0.25 + 0.3 * bruit(8, 50, 1.0, n=n), 0, 1)
    relief = bruit(4, 60, 1.1, n=n)
    v = np.zeros((n, n, 4))
    v[:, :, 0], v[:, :, 1], v[:, :, 2], v[:, :, 3] = tr, bo, relief, 1.0
    return v


# ---------------------------------------------------------------------------
# Écriture (images Blender : lignes de bas en haut, valeurs brutes)
# ---------------------------------------------------------------------------
def ecrire_png(rgba, chemin):
    import bpy
    h, w = rgba.shape[:2]
    img = bpy.data.images.new(os.path.basename(chemin), w, h, alpha=True, float_buffer=False)
    img.colorspace_settings.name = "Non-Color"
    img.alpha_mode = "STRAIGHT"
    img.pixels.foreach_set(np.ascontiguousarray(rgba[::-1].astype(np.float32)).ravel())
    img.filepath_raw = chemin
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    print("ecrit", chemin, flush=True)


def ecrire_cginc(chemin):
    def hexa(h):
        return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    lignes = ["// Généré par crea/outils/textures.py : ne pas modifier à la main.",
              "// Une ligne par matière (même ordre que les cases des textures Matieres_*).",
              "// M0 : mode (0 projection 3 axes, 1 coordonnées), échelle u, échelle v (m par répétition), teinte",
              "// M1 : salissure (couleur sRGB), lissé (x)",
              "// M2 : relief, métal, reflet, (libre)",
              f"#define PLOUF_NB_MATIERES {len(MATIERES)}"]
    for k, nom in enumerate(("M0", "M1", "M2")):
        lignes.append(f"static const float4 PLOUF_{nom}[{len(MATIERES)}] = {{")
        for m in MATIERES:
            _n, mode, eu, ev, teinte, sale, lisse, relief, metal, reflet = m
            if k == 0:
                v = (mode, eu, ev, teinte)
            elif k == 1:
                v = hexa(sale) + (lisse,)
            else:
                v = (relief, metal, reflet, 0.0)
            lignes.append(f"    float4({v[0]:.4f}, {v[1]:.4f}, {v[2]:.4f}, {v[3]:.4f}),   // {m[0]}")
        lignes.append("};")
    for i, m in enumerate(MATIERES):
        lignes.append(f"#define PLOUF_MAT_{m[0].upper()} {i}")
    with open(chemin, "w", encoding="utf-8") as f:
        f.write("\n".join(lignes) + "\n")
    print("ecrit", chemin, flush=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    racine = os.path.abspath(args[0] if args else ".")
    os.makedirs(os.path.join(racine, "Textures"), exist_ok=True)
    if "ecume" in args[1:]:
        ecrire_png(ecume(), os.path.join(racine, "Textures", "Ecume.png"))
        return
    lignes = -(-len(MATIERES) // COLONNES)
    couleur = np.zeros((N * lignes, N * COLONNES, 4))
    relief = np.zeros((N * lignes, N * COLONNES, 4))
    etat = None
    for i, m in enumerate(MATIERES):
        if m[0] == "sable":
            # les matières ajoutées après les 16 premières (l'aquarium) tirent leur hasard à part : les vagues, les caustiques
            # et l'écume qui suivent restent identiques à celles d'avant
            etat = hasard.bit_generator.state
        c = FABRIQUES[m[0]]()
        nx, ny = normales(c.hauteur, c.force)
        x0, y0 = (i % COLONNES) * N, (i // COLONNES) * N
        couleur[y0:y0 + N, x0:x0 + N, :3] = np.clip(c.mult * 0.5, 0, 1)
        couleur[y0:y0 + N, x0:x0 + N, 3] = np.clip(c.sale, 0, 1)
        relief[y0:y0 + N, x0:x0 + N, 0] = np.clip(c.lisse, 0, 1)
        relief[y0:y0 + N, x0:x0 + N, 1] = ny * 0.5 + 0.5
        relief[y0:y0 + N, x0:x0 + N, 2] = np.clip(c.occ, 0, 1)
        relief[y0:y0 + N, x0:x0 + N, 3] = nx * 0.5 + 0.5
        print("case", i, m[0], flush=True)
    # l'ordre des tranches d'Unity (flipbook) : de gauche à droite, de haut en bas -> l'image est écrite telle quelle
    ecrire_png(couleur, os.path.join(racine, "Textures", "Matieres_Couleur.png"))
    ecrire_png(relief, os.path.join(racine, "Textures", "Matieres_Relief.png"))
    if etat is not None:
        hasard.bit_generator.state = etat
    nx, ny = vagues()
    v = np.zeros((N, N, 4))
    v[:, :, 0] = nx * 0.5 + 0.5
    v[:, :, 1] = ny * 0.5 + 0.5
    v[:, :, 2] = 1.0
    v[:, :, 3] = 1.0
    ecrire_png(v, os.path.join(racine, "Textures", "Vagues.png"))
    a, b = caustiques()
    v = np.zeros((N, N, 4))
    v[:, :, 0], v[:, :, 1], v[:, :, 3] = a, b, 1.0
    ecrire_png(v, os.path.join(racine, "Textures", "Caustiques.png"))
    ecrire_cginc(os.path.join(racine, "Shaders", "Matieres.cginc"))
    ecrire_png(ecume(), os.path.join(racine, "Textures", "Ecume.png"))


if __name__ == "__main__":
    main()
