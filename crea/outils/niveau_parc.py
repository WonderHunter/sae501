# Circuit « Le grand plongeon » : course dans un parc aquatique en plein air (tracé fait à l'élastique :
# Tracé/IMG_9644.jpg). Décor inspiré des vrais parcs aquatiques : dalles claires, pelouses, palmiers, transats,
# toboggans en fibre de verre sur pieds d'acier, tour des toboggans, piscine à vagues avec plage en pente douce.
#   1. la piscine à vagues (départ) : un grand lagon autour d'une île à palmiers ; toutes les 22 s la machine à vagues
#      pousse tout le monde (« LA VAGUE ! ») ;
#   2. la rivière lente : on passe sous une passerelle près d'une cascade, puis on fait le tour de l'île des enfants ;
#   3. la remontée : un toboggan vert qui monte, poussé par des jets, jusqu'au bassin perché ;
#   4. le bassin perché : il fait le tour de la tour des toboggans, 14 m au-dessus du parc ;
#   5. le grand toboggan jaune : il redescend et finit par un saut dans un cerceau au-dessus de la piscine à vagues.
#   blender.exe -b -P niveau_parc.py -- <dossier de sortie> [plan,aerienne,depart,riviere,remontee,bassin,toboggan,saut] [rapide]
#   blender.exe -b -P niveau_parc.py -- <dossier> verif          (tracé et repères seulement)
#   blender.exe -b -P niveau_parc.py -- <Assets/Plouf du projet Unity> export
# Repère Blender (z vers le haut) : eau de la piscine à vagues et de la rivière z = 0, dalles du parc z = 0,5.
import json
import math
import os
import random
import sys
import time

import bpy
from mathutils import Quaternion, Vector, geometry, kdtree, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atelier as A  # noqa: E402
import decor as D  # noqa: E402
import niveau_aquarium as AQ  # noqa: E402
import niveau_egouts as E  # noqa: E402
import niveau_lagon as NL  # noqa: E402

NOM = "LE GRAND PLONGEON"
FICHIER = "grand_plongeon"
LARGEUR = 16.0
W2 = LARGEUR / 2
K = 0.115                    # mètres par pixel de la photo (2160 x 2880)
# tracé relevé sur la photo (pixels, dans l'ordre du tour). Retouches : le crochet (13 à 18) et le bout du pied (73 à 79)
# sont élargis pour que les virages fassent au moins 10 m de rayon.
TRACE_PX = [(946, 679), (991, 681), (1036, 689), (1078, 705), (1118, 725), (1156, 750), (1190, 779), (1218, 815), (1239, 855),
            (1249, 899), (1250, 944), (1242, 988), (1226, 1030), (1190, 1090), (1176, 1134), (1185, 1180), (1215, 1217),
            (1258, 1234), (1305, 1229), (1350, 1207), (1400, 1185), (1450, 1170), (1495, 1166), (1539, 1176), (1582, 1192),
            (1623, 1211), (1661, 1234), (1697, 1261), (1729, 1293), (1755, 1330), (1773, 1371), (1781, 1416), (1774, 1460),
            (1752, 1499), (1718, 1528), (1676, 1545), (1632, 1552), (1586, 1553), (1541, 1549), (1497, 1544), (1452, 1538),
            (1407, 1531), (1362, 1526), (1317, 1524), (1272, 1526), (1229, 1538), (1190, 1562), (1161, 1596), (1144, 1638),
            (1137, 1682), (1138, 1727), (1145, 1772), (1157, 1816), (1171, 1859), (1184, 1902), (1196, 1945), (1206, 1989),
            (1213, 2034), (1216, 2079), (1217, 2124), (1215, 2169), (1209, 2214), (1198, 2258), (1179, 2299), (1152, 2335),
            (1119, 2365), (1080, 2389), (1039, 2408), (996, 2421), (952, 2430), (907, 2433), (862, 2435), (816, 2435),
            (768, 2438), (722, 2426), (688, 2392), (676, 2346), (688, 2300), (722, 2266), (768, 2254), (843, 2227), (878, 2197),
            (907, 2163), (930, 2124), (947, 2082), (957, 2038), (962, 1993), (962, 1948), (960, 1903), (953, 1859), (944, 1814),
            (932, 1771), (918, 1728), (903, 1685), (886, 1643), (868, 1602), (849, 1561), (829, 1520), (809, 1480), (788, 1440),
            (767, 1400), (745, 1360), (724, 1321), (703, 1281), (683, 1240), (663, 1199), (646, 1158), (633, 1114), (623, 1070),
            (618, 1026), (617, 980), (622, 936), (634, 892), (650, 850), (672, 811), (701, 776), (734, 746), (772, 721),
            (814, 703), (857, 689), (901, 682)]
DEPART = 117                 # la ligne de départ est dans la piscine à vagues (en haut à gauche de la grande boucle)

SOL = 0.5                    # dalles du parc
PROF = 2.6                   # profondeur d'eau dans les toboggans
NAGE = 1.6                   # la ligne de la piste passe 1,6 m sous la surface (les coureurs nagent juste sous l'eau)
FOND_LAGON = -4.0            # fond de la piscine à vagues
FOND_RIVIERE = -3.0          # fond de la rivière lente
H_BASSIN = 14.0              # eau du bassin perché
H_LEVRE = 6.5                # eau au bout du grand toboggan (on saute de là)
REBORD = 1.2                 # les bords des toboggans dépassent de l'eau
EP = 0.35                    # épaisseur des toboggans
R_COIN = 2.4                 # arrondi du fond des toboggans
COULOIRS = 7                 # le fond des toboggans est peint en couloirs
TOIT_TOUR = 22.0             # toit de la tour des toboggans
MARGE = 26.0                 # dalles autour du tracé

# palette « vrai parc aquatique »
DALLES = ["E4D2B4", "DBC7A6"]                     # béton clair antidérapant
PELOUSE = ["6FAE52", "66A54B", "78B85A"]
MARGELLE = "F7F5EE"
FAIENCE = ["45B2E2", "3CA8DA"]                    # carrelage bleu des bassins
ROCAILLE = ["C9AE86", "B9996F", "D6BE98"]         # faux rochers de la rivière
VERT_TOBOGGAN = ("7FDD7A", "2FAE4B", "B5F0A8")    # intérieur, extérieur, un couloir sur deux
JAUNE_TOBOGGAN = ("FFD43B", "FF8A1F", "FFF0A0")
SERVIETTES = ["FF5A5A", "FFD43B", "2FB6E8", "FF8FC8", "7C5CFF", "3DDC84", "FF9F1C"]
MAILLOTS = ["E63946", "1D3557", "FFD43B", "2FB6E8", "FF8FC8", "3DDC84", "7C5CFF", "FF9F1C", "1A1A1A", "F2F2F2"]
ETAGE = 18.6                 # étage ouvert de la tour, sous le toit

DEBUT = time.time()
EXPORT = False


def info(*texte):
    print(f"[{time.time() - DEBUT:6.1f} s]", *texte, flush=True)


def controles():
    cx = sum(p[0] for p in TRACE_PX) / len(TRACE_PX)
    cy = sum(p[1] for p in TRACE_PX) / len(TRACE_PX)
    n = len(TRACE_PX)
    return [((TRACE_PX[k][0] - cx) * K, -(TRACE_PX[k][1] - cy) * K, 0.0) for k in list(range(DEPART, n)) + list(range(DEPART))]


def plat(c, s):
    t = c.tangente(s)
    return Vector((t.x, t.y, 0)).normalized()


def cap_de(v):
    return math.atan2(v.y, v.x)


# ---------------------------------------------------------------------------
# Coupes des toboggans : intérieur (de droite à gauche : faces vers l'eau) et extérieur, point par point
# ---------------------------------------------------------------------------
def coupe_toboggan(ep=EP, rebord=REBORD):
    """(intérieur, extérieur) : listes de (u, z) par rapport à la surface de l'eau, qui se correspondent point à point."""
    F, R = -PROF, R_COIN

    def contour(e):
        pts = [(-W2 - e, rebord), (-W2 - e, F + R)]
        for k in range(1, 6):
            a = math.pi + (math.pi / 2) * k / 5
            pts.append((-W2 + R + (R + e) * math.cos(a), F + R + (R + e) * math.sin(a)))
        for k in range(1, COULOIRS):
            pts.append((-W2 + R + (2 * (W2 - R)) * k / COULOIRS, F - e))
        for k in range(0, 6):
            a = 1.5 * math.pi + (math.pi / 2) * k / 5
            pts.append((W2 - R + (R + e) * math.cos(a), F + R + (R + e) * math.sin(a)))
        pts.append((W2 + e, rebord))
        return pts

    return contour(0.0), contour(ep)


def coupe_bassin():
    """Bassin perché (z absolus) : côté droit = la tour, côté gauche = le vide."""
    F, B, Dz = H_BASSIN - 3.2, H_BASSIN + 1.0, H_BASSIN - 3.8
    interieur = [(-W2, B), (-W2, F), (-W2 / 2, F), (0.0, F), (W2 / 2, F), (W2, F), (W2, B)]
    exterieur = [(-W2 - 0.45, B), (-W2 - 0.45, Dz), (-W2 / 2, Dz), (0.0, Dz), (W2 / 2, Dz), (W2 + 0.9, Dz), (W2 + 0.9, B)]
    return interieur, exterieur


def boucle(interieur, exterieur):
    """Coupe fermée pour E.bande : intérieur, rebord gauche, extérieur à l'envers, rebord droit."""
    return interieur + exterieur[::-1] + [interieur[0]]


# ---------------------------------------------------------------------------
# Où est l'eau : bandes le long de la piste (entre u = droite(s) et u = gauche(s), u > 0 à gauche)
# ---------------------------------------------------------------------------
class Bande:
    def __init__(self, nom, c, debut, fin, droite, gauche, pas=0.5):
        n = max(2, int((fin - debut) / pas) + 1)
        self.nom = nom
        self.s = [debut + (fin - debut) * k / (n - 1) for k in range(n)]
        self.o, self.t, self.nm, self.umin, self.umax = [], [], [], [], []
        self.arbre = kdtree.KDTree(n)
        for k, s in enumerate(self.s):
            p, t = c.centre(s), plat(c, s)
            self.o.append(Vector((p.x, p.y)))
            self.t.append(Vector((t.x, t.y)))
            self.nm.append(Vector((-t.y, t.x)))
            self.umin.append(droite(s))
            self.umax.append(gauche(s))
            self.arbre.insert((p.x, p.y, 0), k)
        self.arbre.balance()

    def lire(self, x, y):
        """(champ : négatif dedans, s, u)."""
        _co, k, _d = self.arbre.find((x, y, 0))
        v = Vector((x, y)) - self.o[k]
        u, a = v.dot(self.nm[k]), v.dot(self.t[k])
        f = max(self.umin[k] - u, u - self.umax[k])
        if k == 0 and a < 0:
            f = max(f, -a)
        if k == len(self.s) - 1 and a > 0:
            f = max(f, a)
        return f, self.s[k] + a, u


def cases(champ, x0, y0, pas):
    """Marching squares : morceaux de cases là où champ <= 0 (polygones convexes) et bords orientés (la zone à gauche)."""
    nx, ny = len(champ) - 1, len(champ[0]) - 1
    morceaux, bords = [], []
    for i in range(nx):
        for j in range(ny):
            vals = [champ[i][j], champ[i + 1][j], champ[i + 1][j + 1], champ[i][j + 1]]
            if min(vals) > 0:
                continue
            coins = [Vector((x0 + i * pas, y0 + j * pas, 0)), Vector((x0 + (i + 1) * pas, y0 + j * pas, 0)),
                     Vector((x0 + (i + 1) * pas, y0 + (j + 1) * pas, 0)), Vector((x0 + i * pas, y0 + (j + 1) * pas, 0))]
            if max(vals) <= 0:
                morceaux.append(coins)
                continue
            pts, croise = [], []
            for k in range(4):
                a, b, va, vb = coins[k], coins[(k + 1) % 4], vals[k], vals[(k + 1) % 4]
                if va <= 0:
                    pts.append(a)
                    croise.append(False)
                if (va <= 0) != (vb <= 0):
                    pts.append(a.lerp(b, va / (va - vb)))
                    croise.append(True)
            if len(pts) >= 3:
                morceaux.append(pts)
            q = len(pts)
            for k in range(q):
                if croise[k] and croise[(k + 1) % q] and (pts[(k + 1) % q] - pts[k]).length > 1e-4:
                    bords.append((pts[k], pts[(k + 1) % q]))
    return morceaux, bords


# ---------------------------------------------------------------------------
# Petits objets du parc
# ---------------------------------------------------------------------------
def transat(lot, p, cap, couleur):
    """Transat blanc en plastique avec une serviette ; 'cap' : direction des pieds."""
    p = Vector(p)
    d, s = Vector((math.cos(cap), math.sin(cap), 0)), Vector((-math.sin(cap), math.cos(cap), 0))
    rot = Quaternion((0, 0, 1), cap)
    blanc = D.mat("F8F8F6", 0.35, 0.3)
    lot.boite(blanc, p + Vector((0, 0, 0.36)) + d * 0.15, (1.5, 0.68, 0.1), rotation=rot)
    for a in (-0.55, 0.85):
        for b in (-0.28, 0.28):
            q = p + d * a + s * b
            lot.cone(blanc, q, q + Vector((0, 0, 0.36)), 0.035, 0.035, segments=5)
    dos = rot @ Quaternion((0, 1, 0), math.radians(-50))
    lot.boite(blanc, p - d * 0.82 + Vector((0, 0, 0.62)), (0.72, 0.68, 0.09), rotation=dos)
    lot.boite(D.mat(couleur, 0.85, 0.0), p + d * 0.2 + Vector((0, 0, 0.42)), (1.25, 0.6, 0.03), rotation=rot)


def chaise_surveillant(lot, p, cap):
    """Chaise haute de maître-nageur (blanche, parasol rouge) tournée vers 'cap'."""
    p = Vector(p)
    d, s = Vector((math.cos(cap), math.sin(cap), 0)), Vector((-math.sin(cap), math.cos(cap), 0))
    rot = Quaternion((0, 0, 1), cap)
    blanc, rouge = D.mat("FAFAFA", 0.35, 0.3), D.mat("E63946", 0.4, 0.3)
    h = 2.4
    for a in (-0.7, 0.7):
        for b in (-0.6, 0.6):
            q = p + d * a + s * b
            lot.cone(blanc, q, p + d * a * 0.45 + s * b * 0.6 + Vector((0, 0, h)), 0.07, 0.06, segments=6)
    for k in range(1, 5):
        z = h * k / 5
        lot.boite(blanc, p + d * 0.62 * (1 - 0.55 * k / 5) + Vector((0, 0, z)), (0.08, 1.2, 0.07), rotation=rot)
    lot.boite(blanc, p + Vector((0, 0, h + 0.05)), (0.9, 1.3, 0.1), rotation=rot)
    lot.boite(blanc, p - d * 0.42 + Vector((0, 0, h + 0.55)), (0.08, 1.3, 1.0), rotation=rot)
    lot.boite(rouge, p - d * 0.47 + Vector((0, 0, h + 0.5)), (0.04, 0.5, 0.5), rotation=rot)
    lot.boite(blanc, p - d * 0.475 + Vector((0, 0, h + 0.5)), (0.04, 0.14, 0.38), rotation=rot)
    lot.boite(blanc, p - d * 0.475 + Vector((0, 0, h + 0.5)), (0.04, 0.38, 0.14), rotation=rot)
    mat_ = p - d * 0.3 + Vector((0, 0, h))
    lot.cone(blanc, mat_, mat_ + Vector((0, 0, 2.2)), 0.04, 0.04, segments=6)
    lot.cone(rouge, mat_ + Vector((0, 0, 1.75)), mat_ + Vector((0, 0, 2.35)), 1.25, 0.05, segments=12)


def arbre(lot, pied, hauteur, hasard):
    """Arbre feuillu bien rond (hors du parc)."""
    pied = Vector(pied)
    lot.cone(D.mat("7A5434", 0.7, 0.1), pied - Vector((0, 0, 0.3)), pied + Vector((0, 0, hauteur * 0.55)), hauteur * 0.05,
             hauteur * 0.035, segments=7)
    verts = ["4E9B47", "5BAE50", "3F8A3E", "6BBE5A"]
    for _ in range(hasard.randint(2, 4)):
        q = pied + Vector((hasard.uniform(-0.25, 0.25) * hauteur, hasard.uniform(-0.25, 0.25) * hauteur,
                           hauteur * hasard.uniform(0.6, 0.85)))
        lot.ico(D.mat(hasard.choice(verts), 0.75, 0.05), q, hauteur * hasard.uniform(0.25, 0.36), subdivisions=1,
                bosses=0.2, graine=hasard.uniform(0, 50))


def baigneur(lot, pied, cap, taille, h, allonge=False):
    """Baigneur en maillot, debout (pied = sol) ou allongé sur un transat (pied = milieu du transat, tête vers -cap)."""
    H = taille
    f = Vector((math.cos(cap), math.sin(cap), 0))
    l = Vector((-math.sin(cap), math.cos(cap), 0))
    z = Vector((0, 0, 1))
    rot = Quaternion((0, 0, 1), cap)
    peau = D.mat(h.choice(AQ.PEAUX), 0.55, 0.15)
    maillot = D.mat(h.choice(MAILLOTS), 0.5, 0.2)
    cheveux = D.mat(h.choice(AQ.CHEVEUX), 0.6, 0.1)
    haut = maillot if h.random() < 0.45 else peau
    pied = Vector(pied)
    if allonge:
        hanche = pied + f * (0.05 * H) + z * 0.52
        for s in (-1, 1):
            lot.cone(peau, hanche + l * (s * 0.07 * H), pied + f * (0.5 * H) + l * (s * 0.08 * H) + z * 0.5, 0.06 * H, 0.042 * H, segments=8)
        epaules = pied - f * (0.27 * H) + z * (0.52 + 0.2 * H)
        lot.sphere(maillot, hanche, 0.12 * H, echelle=(1, 1, 0.75), segments=10, anneaux=6)
        lot.cone(haut, hanche, epaules, 0.12 * H, 0.145 * H, segments=10)
        tete = epaules - f * (0.07 * H) + z * (0.1 * H)
        for s in (-1, 1):
            lot.cone(peau, epaules + l * (s * 0.15 * H), hanche + l * (s * 0.21 * H) + z * 0.04, 0.04 * H, 0.033 * H, segments=6)
    else:
        bassin = pied + z * (0.47 * H)

        def P(av, lat, ht):
            return bassin + f * (av * H) + l * (lat * H) + z * (ht * H)

        for s in (-1, 1):
            lot.cone(peau, P(0, s * 0.06, 0.0), P(0, s * 0.065, -0.47), 0.065 * H, 0.045 * H, segments=8)
        lot.sphere(maillot, P(0, 0, 0.0), 0.13 * H, echelle=(0.8, 1.0, 0.65), rotation=rot, segments=10, anneaux=6)
        lot.cone(haut, P(0, 0, 0.0), P(0, 0, 0.31), 0.12 * H, 0.15 * H, segments=10)
        lot.sphere(haut, P(0, 0, 0.31), 0.15 * H, echelle=(0.7, 1.0, 0.42), rotation=rot, segments=10, anneaux=6)
        tete = P(0, 0, 0.415)
        for s in (-1, 1):
            lot.cone(peau, P(0, s * 0.15, 0.29), P(0.03, s * 0.18, -0.03), 0.045 * H, 0.035 * H, segments=6)
    lot.sphere(peau, tete, 0.075 * H, echelle=(1.0, 0.92, 1.1), segments=12, anneaux=8)
    lot.sphere(cheveux, tete - f * (0.025 * H) + z * (0.025 * H), 0.074 * H, echelle=(1.0, 0.98, 0.9), segments=12, anneaux=8)


def tube(lot, m, chemin, rayon, n=12, bandes=None, demi=False):
    """Tube rond le long d'un chemin (toboggans de décor) ; bandes(i) -> matériau de l'anneau i ; demi : goulotte ouverte."""
    rangs = []
    for i, p in enumerate(chemin):
        a, b = chemin[max(0, i - 1)], chemin[min(len(chemin) - 1, i + 1)]
        t = (b - a).normalized()
        cote = t.cross(Vector((0, 0, 1)))
        cote = cote.normalized() if cote.length > 1e-3 else Vector((1, 0, 0))
        haut = cote.cross(t).normalized()
        rangs.append([p + (cote * math.cos(2 * math.pi * k / n) + haut * math.sin(2 * math.pi * k / n)) * rayon for k in range(n + 1)])
    for i in range(len(rangs) - 1):
        for k in range(n // 2, n) if demi else range(n):
            q = [rangs[i][k], rangs[i][k + 1], rangs[i + 1][k + 1], rangs[i + 1][k]]
            lot.face(bandes(i) if bandes else m, q if not demi else q[::-1])


# ---------------------------------------------------------------------------
# Le niveau
# ---------------------------------------------------------------------------
class Niveau:
    def __init__(self, hasard):
        self.hasard = hasard
        c = self.c = E.Trace(controles(), largeur=LARGEUR, flou_xy=4.0, flou_z=1.0)
        n, L = len(TRACE_PX), c.longueur
        self.so = lambda k: c.s_points[(k - DEPART) % n]
        so = self.so
        self.s_levre = so(103) + 2          # bout du grand toboggan : on saute
        self.s_l0 = self.s_levre - 16       # début de la piscine à vagues (sous le bout du toboggan)
        self.s_l1 = so(12) + 4              # la piscine se resserre en rivière
        self.s_c0 = so(40)                  # fin de la rivière : la remontée commence
        self.s_p0 = so(63)                  # haut de la remontée : bassin perché
        self.s_p1 = so(82)                  # départ du grand toboggan
        self.s_chute0, self.s_chute1 = so(87) + 2, so(93)   # la grande pente du toboggan
        # hauteur de l'eau tous les 0,5 m (lissée, sauf au saut)
        self.pas_surface = 0.5
        m = int(L / self.pas_surface)
        brut = [self.surface_brute(k * self.pas_surface) for k in range(m)]
        lisse = list(brut)
        r = int(7 / self.pas_surface)
        for k in range(m):
            s = k * self.pas_surface
            if self.dans(s, self.s_c0 - 8, self.s_levre - 8):
                lisse[k] = sum(brut[(k + j) % m] for j in range(-r, r + 1)) / (2 * r + 1)
        self.table_surface = lisse
        for i, p in enumerate(c.points):
            p.z = self.z_piste(i * c.pas)
        self.zones = [("vagues", 0.0), ("riviere", self.s_l1), ("remontee", self.s_c0), ("bassin", self.s_p0),
                      ("toboggan", self.s_p1), ("vagues", self.s_levre)]
        c.zones = self.zones
        # fin de la tranchée : le dessous de la remontée sort des dalles
        s = self.s_c0
        while self.surface(s) - PROF - EP < SOL + 0.15:
            s += 0.25
        self.s_tr = s
        # de quel côté sont l'île (grande boucle) et la tour (pied) ?
        self.ile = self.barycentre(self.s_levre + 10, self.s_l1 + L - 10)
        s_m = so(116)
        self.cote_ile = 1 if (self.ile - c.centre(s_m)).to_2d().dot(c.normale(s_m).to_2d()) > 0 else -1
        assert self.cote_ile == -1, "l'île devait être à droite de la piste"
        info(f"CIRCUIT {L:.0f} m ; piscine {self.s_l0:.0f} -> {self.s_l1:.0f} ; riviere -> {self.s_c0:.0f} ; "
             f"remontee -> {self.s_p0:.0f} (tranchee -> {self.s_tr:.0f}) ; bassin -> {self.s_p1:.0f} ; toboggan -> {self.s_levre:.0f}")
        pente = max(abs(self.surface(s + 2) - self.surface(s - 2)) / 4 for s in range(int(self.s_c0), int(self.s_levre) - 3))
        info(f"pente max des toboggans : {math.degrees(math.atan(pente)):.1f} deg")
        rmin = min((c.rayon_virage(s), s) for s in range(0, int(L), 2))
        info(f"virage le plus serre : {rmin[0]:.1f} m a s = {rmin[1]}")

    # --- où est-on sur la piste ? --------------------------------------------------------------
    def dans(self, s, debut, fin):
        L = self.c.longueur
        s, debut, fin = s % L, debut % L, fin % L
        return debut <= s < fin if debut <= fin else (s >= debut or s < fin)

    def barycentre(self, debut, fin, u=0.0):
        n = int(fin - debut)
        return sum((self.c.position(debut + k, u) for k in range(n)), Vector()) / n

    def surface_brute(self, s):
        if self.dans(s, self.s_c0, self.s_p0):
            t = ((s - self.s_c0) % self.c.longueur) / (self.s_p0 - self.s_c0)
            return H_BASSIN * t
        if self.dans(s, self.s_p0, self.s_p1):
            return H_BASSIN
        if self.dans(s, self.s_p1, self.s_levre):
            return E.interpoler([(self.s_p1, H_BASSIN), (self.s_chute0, 13.0), (self.s_chute1, 7.6), (self.s_levre, H_LEVRE)],
                                s % self.c.longueur)
        return 0.0

    def surface(self, s):
        f = (s % self.c.longueur) / self.pas_surface
        k = int(f)
        t = self.table_surface
        return t[k % len(t)] * (1 - (f - k)) + t[(k + 1) % len(t)] * (f - k)

    def z_piste(self, s):
        d = (s - self.s_levre) % self.c.longueur
        if d < 25:   # le saut : la piste suit à peu près la chute
            return max(-NAGE, H_LEVRE - NAGE - 10.0 * (d / 24.0) ** 2)
        return self.surface(s) - NAGE

    def milieu(self, s):
        """0 piscine à vagues, 1 rivière, 2 remontée, 3 bassin perché, 4 grand toboggan."""
        for k, (a, b) in enumerate(((self.s_levre, self.s_l1), (self.s_l1, self.s_c0), (self.s_c0, self.s_p0),
                                    (self.s_p0, self.s_p1), (self.s_p1, self.s_levre))):
            if self.dans(s, a, b):
                return k
        return 0

    def sur_toboggan(self, s):
        return self.dans(s, self.s_c0, self.s_levre)

    # --- largeur de l'eau -------------------------------------------------------------------------
    def lagon_largeurs(self, s):
        """(côté île, côté extérieur) dans la piscine à vagues."""
        L = self.c.longueur
        a = ((s - self.s_l0) % L)
        b = ((self.s_l1 + 3 - s) % L)
        k = min(NL.lisse(a / 22.0), NL.lisse(b / 18.0))
        ile = W2 + 1.0 + 9.0 * k
        ext = W2 + 1.0 + 7.0 * k * (0.6 + 0.4 * self.poids_plage(s))
        return -ile, ext

    def poids_plage(self, s):
        """1 là où la piscine à vagues finit en plage (côté extérieur, en haut de la grande boucle)."""
        so, L = self.so, self.c.longueur
        a, b = so(112), so(6)
        d = min(((s - a) % L), ((b - s) % L))
        if not self.dans(s, a, b):
            return 0.0
        return NL.lisse(d / 12.0)

    def riviere_largeurs(self, s):
        so, L = self.so, self.c.longueur
        gauche = droite = W2 + 1.0
        if self.dans(s, so(12), so(18)):          # le crochet tourne à gauche : on resserre l'intérieur
            gauche = W2 + 0.3
        fin = NL.lisse(((self.s_c0 - s) % L) / 12.0)
        gauche = W2 + 0.3 + (gauche - W2 - 0.3) * fin
        droite = W2 + 0.3 + (droite - W2 - 0.3) * fin
        return -droite, gauche

    def preparer_eau(self):
        c, L = self.c, self.c.longueur
        self.lagon = Bande("lagon", c, self.s_l0 - L, self.s_l1 + 3, lambda s: self.lagon_largeurs(s)[0],
                           lambda s: self.lagon_largeurs(s)[1])
        self.riviere = Bande("riviere", c, self.s_l1 - 3, self.s_c0, lambda s: self.riviere_largeurs(s)[0],
                             lambda s: self.riviere_largeurs(s)[1])
        self.tranchee = Bande("tranchee", c, self.s_c0 - 0.5, self.s_tr, lambda s: -(W2 + EP - 0.08), lambda s: W2 + EP - 0.08)
        self.bandes_eau = [self.lagon, self.riviere]
        # là où passent les toboggans et le bassin perché (pour ne rien poser dessous)
        pts = []
        s = self.s_c0
        while s < self.s_levre:
            p = c.centre(s)
            pts.append((p.x, p.y))
            s += 1.0
        self.arbre_toboggans = kdtree.KDTree(len(pts))
        for k, (x, y) in enumerate(pts):
            self.arbre_toboggans.insert((x, y, 0), k)
        self.arbre_toboggans.balance()

    def lire_eau(self, x, y):
        best = None
        for b in self.bandes_eau:
            f, s, u = b.lire(x, y)
            if best is None or f < best[0]:
                best = (f, b.nom, s, u)
        return best

    def f_eau(self, x, y):
        return self.lire_eau(x, y)[0]

    def f_trou(self, x, y):
        return min(self.f_eau(x, y), self.tranchee.lire(x, y)[0])

    def fond(self, x, y):
        f, nom, s, u = self.lire_eau(x, y)
        if nom == "riviere":
            # le fond remonte au niveau de celui de la remontée sur les 10 derniers mètres
            return FOND_RIVIERE + (-PROF - FOND_RIVIERE) * NL.lisse(1 - ((self.s_c0 - s) % self.c.longueur) / 10.0)
        _ile, ext = self.lagon_largeurs(s)
        if u > W2 + 1.0:
            t = min(1.0, max(0.0, (u - W2 - 1.0) / max(0.5, ext - W2 - 1.0)))
            return FOND_LAGON + (SOL - FOND_LAGON) * t ** 1.3 * self.poids_plage(s)
        return FOND_LAGON

    def sol_z(self, x, y):
        return self.fond(x, y) if self.f_eau(x, y) < 0 else SOL

    def sous_toboggan(self, x, y, marge=0.0):
        _co, _k, d = self.arbre_toboggans.find((x, y, 0))
        return d < W2 + 1.5 + marge

    # --- verif ----------------------------------------------------------------------------------
    def verifier(self):
        c = self.c
        # écart entre la remontée et le toboggan (les deux jambes du tracé)
        pire = (1e9, 0, 0)
        s = self.s_c0 + 20
        while s < self.s_p0:
            p = c.centre(s)
            for _co, k, d in self.arbre_toboggans.find_range((p.x, p.y, 0), 40):
                s2 = self.s_c0 + k
                if self.dans(s2, self.s_p1, self.s_levre) and d < pire[0]:
                    pire = (d, s, s2)
            s += 2
        info(f"remontee <-> toboggan : {pire[0]:.1f} m (s = {pire[1]:.0f} / {pire[2]:.0f})")
        info("points de la photo :", " ".join(f"{k}:{self.so(k):.0f}/{self.surface(self.so(k)):.1f}" for k in range(0, len(TRACE_PX), 4)))

    # --- le sol du parc : dalles, pelouses, bassins creusés ---------------------------------------
    def sols(self, collision):
        c, pas = self.c, (3.0 if EXPORT else 2.0)
        xs = [p.x for p in c.points]
        ys = [p.y for p in c.points]
        self.x0, self.y0 = math.floor((min(xs) - MARGE) / pas) * pas, math.floor((min(ys) - MARGE) / pas) * pas
        nx, ny = int(math.ceil((max(xs) + MARGE - self.x0) / pas)), int(math.ceil((max(ys) + MARGE - self.y0) / pas))
        self.x1, self.y1 = self.x0 + nx * pas, self.y0 + ny * pas
        eau, trou, herbe, dalle = [], [], [], []
        for i in range(nx + 1):
            ce, ct, ch, cd = [], [], [], []
            for j in range(ny + 1):
                x, y = self.x0 + i * pas, self.y0 + j * pas
                fe = self.f_eau(x, y)
                ft = min(fe, self.tranchee.lire(x, y)[0])
                ce.append(fe)
                ct.append(-ft)
                # pelouse : loin de l'eau (6 à 10 m) et à côté des toboggans (allées dallées dessous)
                _co, _k, d_tob = self.arbre_toboggans.find((x, y, 0))
                g = min(ft - 8.0 - 2.5 * noise.noise(Vector((x * 0.03, y * 0.03, 2.2))), d_tob - W2 - 4.0)
                ch.append(-g)
                cd.append(max(-ft, g))
            eau.append(ce)
            trou.append(ct)
            herbe.append(ch)
            dalle.append(cd)
        info(f"sol : {self.x1 - self.x0:.0f} x {self.y1 - self.y0:.0f} m, cases de {pas} m")
        terrain = D.Lot("Terrain", [])
        dalles = [D.mat(x, 0.8, 0.05) for x in DALLES]
        pelouse = [D.mat(x, 0.9, 0.0) for x in PELOUSE]
        n_dalles = 0
        for champ, est_herbe in ((herbe, True), (dalle, False)):
            morceaux, _bords = cases(champ, self.x0, self.y0, pas)
            for pts in morceaux:
                m = sum(pts, Vector()) / len(pts)
                if est_herbe:
                    mat_ = pelouse[int((noise.noise(Vector((m.x * 0.08, m.y * 0.08, 5.0))) + 1) * 1.5) % 3]
                else:
                    mat_ = dalles[(int(math.floor(m.x / 4)) + int(math.floor(m.y / 4))) % 2]
                E.face_vers(terrain, mat_, [Vector((p.x, p.y, SOL)) for p in pts], (0, 0, 1))
            n_dalles += len(morceaux)
        info("dalles et pelouse", n_dalles)
        # fonds et murs des bassins, eau
        morceaux, bords = cases(eau, self.x0, self.y0, pas)
        self.morceaux_eau, self.bords_eau = morceaux, bords
        prof = [D.mat(x, 0.5, 0.2) for x in ("D8F4F8", "AEE6F3", "8DD8EE", "7ACFEA")]
        riv = [D.mat(x, 0.7, 0.1) for x in ("7FC7D2", "6FBCC9")]
        eau_lot = D.Lot("Eau parc", [E.mat_eau("Eau parc", "2FC4E6", 0.55, "B4F2FF")])
        for pts in morceaux:
            q = [Vector((p.x, p.y, self.fond(p.x, p.y))) for p in pts]
            m = sum(q, Vector()) / len(q)
            if self.lire_eau(m.x, m.y)[1] == "riviere":
                mat_ = riv[int((noise.noise(Vector((m.x * 0.15, m.y * 0.15, 1.0))) + 1) * 1.0) % 2]
            else:
                mat_ = prof[0 if m.z > -0.8 else 1 if m.z > -2.0 else 2 if m.z > -3.5 else 3]
            E.face_vers(terrain, mat_, q, (0, 0, 1))
            E.face_vers(eau_lot, eau_lot.materiaux[0], [Vector((p.x, p.y, 0.0)) for p in pts], (0, 0, 1))
        o = eau_lot.fin(lisse=False)
        o.visible_shadow = False
        self.objets_eau.append(o)
        blanc, faience = D.mat(MARGELLE, 0.4, 0.3), [D.mat(x, 0.25, 0.5) for x in FAIENCE]
        roche = [D.mat(x, 0.85, 0.0) for x in ROCAILLE]
        roche_mouillee = D.mat("8F7A5C", 0.6, 0.2)
        n_murs = 0
        for a, b in bords:
            mid = (a + b) / 2
            if self.tranchee.lire(mid.x, mid.y)[0] < 0.6:
                continue
            za, zb = self.fond(a.x, a.y), self.fond(b.x, b.y)
            if min(za, zb) > SOL - 0.02:     # plage : le fond rejoint les dalles
                continue
            d = b - a
            vers_eau = Vector((-d.y, d.x, 0))
            riviere = self.lire_eau(mid.x, mid.y)[1] == "riviere"
            ha, hb = max(SOL - 0.4, za), max(SOL - 0.4, zb)
            if riviere:
                k = int((noise.noise(Vector((mid.x * 0.3, mid.y * 0.3, 3.0))) + 1) * 1.5) % 3
                E.face_vers(terrain, roche[k], [Vector((a.x, a.y, SOL)), Vector((b.x, b.y, SOL)), Vector((b.x, b.y, -0.25)),
                                                Vector((a.x, a.y, -0.25))], vers_eau)
                E.face_vers(terrain, roche_mouillee, [Vector((a.x, a.y, -0.25)), Vector((b.x, b.y, -0.25)), Vector((b.x, b.y, zb)),
                                                      Vector((a.x, a.y, za))], vers_eau)
            else:
                E.face_vers(terrain, blanc, [Vector((a.x, a.y, SOL)), Vector((b.x, b.y, SOL)), Vector((b.x, b.y, hb)),
                                             Vector((a.x, a.y, ha))], vers_eau)
                if min(za, zb) < SOL - 0.42:
                    E.face_vers(terrain, faience[n_murs % 2], [Vector((a.x, a.y, ha)), Vector((b.x, b.y, hb)), Vector((b.x, b.y, zb)),
                                                               Vector((a.x, a.y, za))], vers_eau)
            n_murs += 1
        self.terrain = terrain.fin(lisse=False)
        info("bassins", len(morceaux), "cases,", n_murs, "murs")
        self.margelles()
        # au-delà des dalles : la pelouse jusqu'à l'horizon
        loin = D.Lot("Fond lointain", [D.mat("6BAA4F", 0.9, 0.0)])
        x0, y0, x1, y1, R = self.x0, self.y0, self.x1, self.y1, 2500.0
        anneau = [(Vector((x0, y0, SOL - 0.02)), Vector((-R, -R, SOL - 0.02))), (Vector((x1, y0, SOL - 0.02)), Vector((R, -R, SOL - 0.02))),
                  (Vector((x1, y1, SOL - 0.02)), Vector((R, R, SOL - 0.02))), (Vector((x0, y1, SOL - 0.02)), Vector((-R, R, SOL - 0.02)))]
        for k in range(4):
            (a, a2), (b, b2) = anneau[k], anneau[(k + 1) % 4]
            E.face_vers(loin, loin.materiaux[0], [a, b, b2, a2], (0, 0, 1))
        loin.fin(lisse=False)

    def margelles(self):
        """Margelle blanche autour des bassins, rochers au bord de la rivière."""
        lot = D.Lot("Margelles", [])
        blanc, pierre = D.mat(MARGELLE, 0.45, 0.25), D.mat("DCCBA8", 0.8, 0.05)
        rochers = D.Lot("Rochers de la riviere", [])
        h = self.hasard
        for chaine in AQ.chainer(self.bords_eau):
            n = len(chaine)
            if n < 3:
                continue
            ferme = (chaine[0] - chaine[-1]).length < 1e-3
            normales = []
            for k in range(n):
                a, b = chaine[max(0, k - 1)], chaine[min(n - 1, k + 1)]
                if ferme:
                    a, b = chaine[(k - 1) % (n - 1)], chaine[(k + 1) % (n - 1)]
                d = (b - a)
                normales.append(Vector((d.y, -d.x, 0)).normalized() if d.length > 1e-6 else Vector((0, 0, 0)))
            for k in range(n - 1):
                a, b = chaine[k], chaine[k + 1]
                mid = (a + b) / 2
                if self.tranchee.lire(mid.x, mid.y)[0] < 0.6 or self.fond(mid.x, mid.y) > SOL - 0.35:
                    continue
                riviere = self.lire_eau(mid.x, mid.y)[1] == "riviere"
                largeur = 0.9 if riviere else 0.7
                q = [Vector((a.x, a.y, SOL + 0.05)), Vector((b.x, b.y, SOL + 0.05)),
                     Vector((b.x, b.y, SOL + 0.05)) + normales[k + 1] * largeur, Vector((a.x, a.y, SOL + 0.05)) + normales[k] * largeur]
                E.face_vers(lot, pierre if riviere else blanc, q, (0, 0, 1))
                if riviere and h.random() < 0.22 and not self.sous_toboggan(mid.x, mid.y, 0.0):
                    p = Vector((mid.x, mid.y, SOL)) + normales[k] * h.uniform(1.0, 2.2)
                    r = h.uniform(0.6, 1.5)
                    rochers.ico(D.mat(h.choice(ROCAILLE), 0.85, 0.0), p, r, echelle=(1.0, 1.0, 0.7), subdivisions=1,
                                bosses=0.3, graine=h.uniform(0, 50))
        lot.fin(lisse=False)
        rochers.fin(lisse=False)

    # --- toboggans et bassin perché -----------------------------------------------------------------
    def rangee(self, s, coupe, relatif=True):
        p, nh = self.c.centre(s), self.c.normale(s)
        z0 = self.surface(s) if relatif else 0.0
        return [Vector((p.x + nh.x * u, p.y + nh.y * u, z0 + z)) for u, z in coupe]

    def abscisses(self, debut, fin, pas):
        n = max(1, int(round((fin - debut) / pas)))
        return [debut + (fin - debut) * i / n for i in range(n + 1)]

    def toboggan(self, nom, debut, fin, couleurs, collision, eau_lot):
        interieur, exterieur = coupe_toboggan()
        profil = boucle(interieur, exterieur)
        ni = len(interieur)
        dedans, dehors = D.mat(couleurs[0], 0.15, 0.75), D.mat(couleurs[1], 0.25, 0.6)
        couloir = D.mat(couleurs[2], 0.15, 0.75)
        bord = D.mat("FFF8E8", 0.2, 0.6)
        abs_ = self.abscisses(debut, fin, 2.0 if EXPORT else 1.0)
        rangs = [self.rangee(s, profil) for s in abs_]
        lot = D.Lot(nom, [])

        def couleur(i, j):
            if 6 <= j < 6 + COULOIRS:
                return couloir if j % 2 else dedans
            if j < ni - 1:
                return dedans
            if j == ni - 1 or j == 2 * ni - 1:
                return bord
            return dehors

        E.bande(lot, rangs, couleur)
        # bout ouvert : on referme l'épaisseur
        for s, sens in ((debut, -1), (fin, 1)):
            a, b = self.rangee(s, interieur), self.rangee(s, exterieur)
            t = plat(self.c, s) * sens
            for j in range(ni - 1):
                E.face_vers(lot, dehors, [a[j], a[j + 1], b[j + 1], b[j]], t)
        # brides tous les 4 m (les toboggans en fibre sont faits de tronçons boulonnés)
        _i2, ext2 = coupe_toboggan(EP + 0.1, REBORD + 0.08)
        bride = D.mat(couleurs[1], 0.3, 0.5)
        s = debut + 2.0
        while s < fin - 1.0:
            r1, r2 = self.rangee(s - 0.15, ext2[::-1]), self.rangee(s + 0.15, ext2[::-1])
            E.bande(lot, [r1, r2], lambda i, j: bride)
            s += 4.0
        lot.fin(lisse=True)
        # eau
        rangs_eau = [self.rangee(s, [(-W2, 0.0), (0.0, 0.0), (W2, 0.0)]) for s in abs_]
        E.bande(eau_lot, rangs_eau, lambda i, j: eau_lot.materiaux[0])
        # collision : l'intérieur et les rebords
        abs_c = self.abscisses(debut, fin, 2.0)
        E.bande(collision, [self.rangee(s, interieur + [(W2 + EP, REBORD)]) for s in abs_c], lambda i, j: collision.materiaux[0])
        E.bande(collision, [self.rangee(s, [(-W2 - EP, REBORD), (-W2, REBORD)]) for s in abs_c], lambda i, j: collision.materiaux[0])

    def piliers(self, debut, fin, pas, couleur):
        """Pieds d'acier sous un toboggan : deux poteaux et une traverse."""
        lot = D.Lot("Piliers", [])
        acier, socle = D.mat(couleur, 0.35, 0.6), D.mat("BDBDB8", 0.8, 0.0)
        s = debut + pas / 2
        while s < fin:
            bas = self.surface(s) - PROF - EP
            if bas > SOL + 0.8:
                pieds = []
                for u in (-(W2 - R_COIN), W2 - R_COIN):
                    p = self.c.position(s, u)
                    z0 = self.sol_z(p.x, p.y)
                    pieds.append(Vector((p.x, p.y, bas + 0.05)))
                    lot.cone(acier, Vector((p.x, p.y, z0 - 0.3)), Vector((p.x, p.y, bas + 0.1)), 0.32, 0.32, segments=10)
                    if z0 >= SOL - 0.01:
                        lot.cone(socle, Vector((p.x, p.y, z0 - 0.1)), Vector((p.x, p.y, z0 + 0.35)), 0.6, 0.55, segments=10)
                lot.cone(acier, pieds[0] - Vector((0, 0, 0.35)), pieds[1] - Vector((0, 0, 0.35)), 0.25, 0.25, segments=8)
            s += pas
        lot.fin()

    def bassin_perche(self, collision, eau_lot):
        c = self.c
        interieur, exterieur = coupe_bassin()
        profil = boucle(interieur, exterieur)
        ni = len(interieur)
        abs_ = self.abscisses(self.s_p0 - 0.5, self.s_p1 + 0.5, 2.0 if EXPORT else 1.0)
        rangs = [self.rangee(s, profil, relatif=False) for s in abs_]
        faience = [D.mat(x, 0.2, 0.55) for x in FAIENCE]
        fond = D.mat("8FDCF2", 0.3, 0.4)
        blanc = D.mat(MARGELLE, 0.4, 0.3)
        facade, dessous = D.mat("FF7A59", 0.5, 0.2), D.mat("D8D4CC", 0.8, 0.0)
        lot = D.Lot("Bassin perche", [])

        def couleur(i, j):
            if j in (0, ni - 2):
                return faience[int(abs_[i] / 2) % 2]
            if j < ni - 1:
                return fond
            if j in (ni - 1, 2 * ni - 1):
                return blanc
            if j == ni:
                return facade
            return dessous

        E.bande(lot, rangs, couleur)
        lot.fin(lisse=False)
        rangs_eau = [self.rangee(s, [(-W2, H_BASSIN), (0.0, H_BASSIN), (W2, H_BASSIN)], relatif=False) for s in abs_]
        E.bande(eau_lot, rangs_eau, lambda i, j: eau_lot.materiaux[0])
        abs_c = self.abscisses(self.s_p0 - 0.5, self.s_p1 + 0.5, 2.0)
        E.bande(collision, [self.rangee(s, interieur + [(W2 + 0.9, H_BASSIN + 1.0)], relatif=False) for s in abs_c],
                lambda i, j: collision.materiaux[0])
        # colonnes sous le bassin
        poteaux = D.Lot("Colonnes du bassin", [])
        m = D.mat("F4F1EA", 0.6, 0.1)
        s = self.s_p0 + 3
        while s < self.s_p1 - 2:
            for u in (0.0, W2 + 0.3):
                p = c.position(s, u)
                poteaux.cone(m, Vector((p.x, p.y, SOL - 0.2)), Vector((p.x, p.y, H_BASSIN - 3.7)), 0.5, 0.5, segments=12)
            s += 7.0
        poteaux.fin()

    def tour(self, collision):
        """La tour des toboggans : elle remplit l'intérieur du pied du tracé, le bassin perché en fait le tour.
        Socle plein jusqu'au bassin, puis une structure ouverte en acier (étage, toit, toiles), comme les vraies tours."""
        c = self.c
        pied = [c.position(s, -W2 - 0.45) for s in self.abscisses(self.s_p0 - 4, self.s_p1 + 4, 1.0)]
        pied = [Vector((p.x, p.y, 0)) for p in pied]
        net = [pied[0]]
        for p in pied[1:]:
            if (p - net[-1]).length > 0.4:
                net.append(p)
        pied = net
        aire = sum(a.x * b.y - b.x * a.y for a, b in zip(pied, pied[1:] + pied[:1]))
        if aire < 0:
            pied.reverse()
        self.pied_tour = pied
        self.centre_tour = sum(pied, Vector()) / len(pied)
        n = len(pied)
        z_base = H_BASSIN + 1.0
        lot = D.Lot("Tour des toboggans", [])
        bas, blanc = D.mat("27B5C4", 0.5, 0.2), D.mat("F7F7F4", 0.5, 0.15)
        dalle, chant_toit, chant = D.mat("D9D6CF", 0.7, 0.05), D.mat("FF9F1C", 0.4, 0.3), D.mat("FFFFFF", 0.4, 0.3)
        for k in range(n):
            a, b = pied[k], pied[(k + 1) % n]
            d = b - a
            dehors = Vector((d.y, -d.x, 0))
            for z0, z1, m in ((SOL - 0.2, H_BASSIN - 3.8, bas), (H_BASSIN - 3.8, z_base, blanc)):
                E.face_vers(lot, m, [Vector((a.x, a.y, z0)), Vector((b.x, b.y, z0)), Vector((b.x, b.y, z1)), Vector((a.x, a.y, z1))], dehors)
            for z, m in ((ETAGE, chant), (TOIT_TOUR, chant_toit)):
                E.face_vers(lot, m, [Vector((a.x, a.y, z - 0.4)), Vector((b.x, b.y, z - 0.4)), Vector((b.x, b.y, z)), Vector((a.x, a.y, z))], dehors)
            E.face_vers(collision, collision.materiaux[0], [Vector((a.x, a.y, SOL - 0.5)), Vector((b.x, b.y, SOL - 0.5)),
                                                             Vector((b.x, b.y, TOIT_TOUR)), Vector((a.x, a.y, TOIT_TOUR))], dehors)
        triangles = geometry.tessellate_polygon([[p.to_3d() for p in pied]])
        for tri in triangles:
            E.face_vers(lot, dalle, [Vector((pied[i].x, pied[i].y, z_base)) for i in tri], (0, 0, 1))
            for z in (ETAGE, TOIT_TOUR):
                E.face_vers(lot, dalle, [Vector((pied[i].x, pied[i].y, z)) for i in tri], (0, 0, 1))
                E.face_vers(lot, blanc, [Vector((pied[i].x, pied[i].y, z - 0.4)) for i in tri], (0, 0, -1))
        lot.fin(lisse=False)
        # structure : poteaux d'acier, garde-corps, escaliers, toiles
        deco = D.Lot("Structure de la tour", [])
        acier, rampe = D.mat("1565C0", 0.35, 0.6), D.mat("FFFFFF", 0.3, 0.5)
        parcouru, prochain = 0.0, 0.0
        for k in range(n):
            a, b = pied[k], pied[(k + 1) % n]
            if parcouru >= prochain:
                deco.cone(acier, Vector((a.x, a.y, z_base)), Vector((a.x, a.y, TOIT_TOUR)), 0.28, 0.28, segments=8)
                prochain = parcouru + 5.0
            for z in (ETAGE, TOIT_TOUR):
                deco.cone(rampe, Vector((a.x, a.y, z + 1.1)), Vector((b.x, b.y, z + 1.1)), 0.05, 0.05, segments=5)
                if k % 3 == 0:
                    deco.cone(rampe, Vector((a.x, a.y, z)), Vector((a.x, a.y, z + 1.1)), 0.04, 0.04, segments=5)
            parcouru += (b - a).length
        # places libres à l'intérieur (à 3,5 m des bords au moins) : escaliers et toiles
        places = []
        for s in self.abscisses(self.s_p0 + 4, self.s_p1 - 4, 3.0):
            for u in (-W2 - 5.0, -W2 - 8.0):
                p = c.position(s, u)
                if self.dans_tour(p.x, p.y) and min((q - Vector((p.x, p.y, 0))).length for q in pied) > 3.6:
                    if all((p - q).length > 7.5 for q in places):
                        places.append(Vector((p.x, p.y, 0)))
        info(len(places), "places dans la tour")
        marche = D.mat("ECE8E0", 0.7, 0.05)
        for k, p in enumerate(places[:2]):     # escaliers en zigzag entre les étages
            t = (places[1] - places[0]).normalized() if len(places) > 1 else Vector((1, 0, 0))
            cote = Vector((-t.y, t.x, 0))
            for (z0, z1) in ((z_base, ETAGE - 0.4), (ETAGE, TOIT_TOUR - 0.4)) if k == 0 else ((z_base, ETAGE - 0.4),):
                nb = 12
                for j in range(nb):
                    f_ = j / nb
                    q = p + t * (-2.4 + 4.8 * f_) + cote * (0.8 if z0 == z_base else -0.8)
                    deco.boite(marche, Vector((q.x, q.y, z0 + (z1 - z0) * f_ + 0.1)), (0.45, 1.4, 0.15),
                               rotation=Quaternion((0, 0, 1), cap_de(t)))
        couleurs = ["E53935", "1E88E5", "FFD43B", "8E44AD"]
        for k, p in enumerate(places[2:6] if len(places) > 3 else places):
            for dx in (-2.0, 2.0):
                for dy in (-2.0, 2.0):
                    q = p + Vector((dx, dy, 0))
                    deco.cone(rampe, Vector((q.x, q.y, TOIT_TOUR)), Vector((q.x, q.y, TOIT_TOUR + 2.6)), 0.07, 0.07, segments=6)
            deco.cone(D.mat(couleurs[k % 4], 0.5, 0.2), Vector((p.x, p.y, TOIT_TOUR + 2.5)), Vector((p.x, p.y, TOIT_TOUR + 4.4)),
                      3.3, 0.1, segments=4)
        deco.fin()
        self.enseigne()

    def enseigne(self):
        """Grand panneau au nom du parc sur le toit de la tour, tourné vers la piscine à vagues."""
        o = self.centre_tour
        vers = (self.ile - o).to_2d().to_3d()
        vers.z = 0
        vers.normalize()
        cote = Vector((-vers.y, vers.x, 0))
        base = Vector((o.x, o.y, TOIT_TOUR))
        lot = D.Lot("Enseigne", [])
        bleu, blanc = D.mat("1565C0", 0.4, 0.4), D.mat("FFFFFF", 0.4, 0.3)
        tourne = Quaternion((0, 0, 1), math.atan2(cote.y, cote.x))
        centre = base + Vector((0, 0, 7.5))
        lot.boite(bleu, centre, (24.0, 0.6, 4.2), rotation=tourne)
        for dz in (-2.25, 2.25):
            lot.boite(D.mat("FFD43B", 0.4, 0.4), centre + Vector((0, 0, dz)), (24.0, 0.65, 0.4), rotation=tourne)
        for sens in (-1, 1):
            p = base + cote * sens * 9
            lot.cone(blanc, p, p + Vector((0, 0, 5.4)), 0.25, 0.25, segments=8)
        lot.fin(lisse=False)
        for sens in (-1, 1):
            face = vers * sens
            texte = A.etiquette(NOM, centre + face * 0.36 - Vector((0, 0, 0.9)), taille=2.2, hexa="FFFFFF")
            texte.rotation_euler = (math.radians(90), 0, math.atan2(face.y, face.x) + math.pi / 2)

    def toboggans_de_decor(self):
        """Toboggans tubes qui descendent en spirale du toit de la tour (décor : on ne les prend pas)."""
        c = self.c
        h = self.hasard
        couleurs = [("1E88E5", "FFFFFF"), ("E53935", "FFD43B"), ("8E44AD", "FFFFFF")]
        lot = D.Lot("Toboggans de la tour", [])
        acier = D.mat("D9DEE5", 0.35, 0.6)
        plouf = D.Lot("Petits bassins", [])
        for k, s in enumerate((self.so(69), self.so(77) + 1, self.so(66))):
            depart = c.position(s, -W2 - 3.0)
            depart.z = TOIT_TOUR + 1.2
            dehors = c.normale(s)
            centre = c.position(s, W2 + 9.0)
            rayon = 5.0
            chemin = []
            sortie = c.position(s, W2 + 4.0)
            for t in range(13):
                f = t / 12
                p = depart.lerp(Vector((sortie.x, sortie.y, TOIT_TOUR - 0.8)), f)
                chemin.append(p)
            a0 = cap_de(-dehors)
            z0 = TOIT_TOUR - 0.8
            tours = 2.5 - 0.5 * k
            n = int(60 * tours)
            for t in range(1, n + 1):
                f = t / n
                a = a0 - 2 * math.pi * tours * f * (1 if k % 2 == 0 else -1)
                chemin.append(Vector((centre.x + math.cos(a) * rayon, centre.y + math.sin(a) * rayon, z0 + (SOL + 1.2 - z0) * f)))
            m1, m2 = D.mat(couleurs[k][0], 0.2, 0.7), D.mat(couleurs[k][1], 0.2, 0.7)
            tube(lot, m1, chemin, 0.9, n=12, bandes=lambda i, m1=m1, m2=m2: m2 if i % 10 == 0 else m1)
            for t in range(14, len(chemin), 14):
                p = chemin[t]
                lot.cone(acier, Vector((p.x, p.y, SOL - 0.2)), p - Vector((0, 0, 0.9)), 0.15, 0.15, segments=6)
            fin = chemin[-1]
            sens = (chemin[-1] - chemin[-2]).normalized()
            q = fin + Vector((sens.x, sens.y, 0)).normalized() * 3.0
            plouf.cone(D.mat(MARGELLE, 0.4, 0.3), Vector((q.x, q.y, SOL - 0.1)), Vector((q.x, q.y, SOL + 0.35)), 2.6, 2.6, segments=20)
            plouf.cone(D.mat("39C3E8", 0.1, 0.7), Vector((q.x, q.y, SOL + 0.36)), Vector((q.x, q.y, SOL + 0.38)), 2.3, 2.3, segments=20)
            self.occupe.ajouter(q.x, q.y, 3.0)
            self.occupe.ajouter(centre.x, centre.y, rayon + 1.5)
        lot.fin()
        plouf.fin()

    # --- décor de la piscine à vagues --------------------------------------------------------------
    def machine_a_vagues(self):
        """Le bâtiment de la machine à vagues, au bout de la piscine (côté extérieur) : grandes grilles au ras de l'eau."""
        c, so = self.c, self.so
        lot = D.Lot("Machine a vagues", [])
        mur, toit, grille = D.mat("5BC0EB", 0.5, 0.2), D.mat("F2F2EE", 0.6, 0.1), D.mat("17324D", 0.4, 0.5)
        vague = D.mat("FFFFFF", 0.4, 0.2)
        s0, s1 = so(106), so(110)
        n = 14
        prec = None
        for k in range(n + 1):
            s = s0 + (s1 - s0) * k / n
            _ile, ext = self.lagon_largeurs(s)
            a = c.position(s, ext + 0.05)
            b = c.position(s, ext + 9.0)
            rang = (Vector((a.x, a.y, 0)), Vector((b.x, b.y, 0)))
            if prec is not None:
                (pa, pb), (qa, qb) = prec, rang
                vers_eau = -c.normale(s)
                E.face_vers(lot, mur, [pa + Vector((0, 0, SOL)), qa + Vector((0, 0, SOL)), qa + Vector((0, 0, 7.0)), pa + Vector((0, 0, 7.0))], vers_eau)
                E.face_vers(lot, toit, [pa + Vector((0, 0, 7.0)), qa + Vector((0, 0, 7.0)), qb + Vector((0, 0, 7.0)), pb + Vector((0, 0, 7.0))], (0, 0, 1))
                E.face_vers(lot, mur, [pb + Vector((0, 0, SOL)), qb + Vector((0, 0, SOL)), qb + Vector((0, 0, 7.0)), pb + Vector((0, 0, 7.0))], -vers_eau)
                # vague blanche peinte sur la façade
                z = 3.6 + 0.8 * math.sin(k * 1.3)
                z2 = 3.6 + 0.8 * math.sin((k - 1) * 1.3)
                E.face_vers(lot, vague, [pa + Vector((0, 0, z2)) + vers_eau * 0.04, qa + Vector((0, 0, z)) + vers_eau * 0.04,
                                         qa + Vector((0, 0, z + 0.7)) + vers_eau * 0.04, pa + Vector((0, 0, z2 + 0.7)) + vers_eau * 0.04], vers_eau)
                if k % 3 == 1:   # grille au ras de l'eau
                    m = (pa + qa) / 2 + vers_eau * 0.06
                    t = (qa - pa).normalized()
                    E.face_vers(lot, grille, [m - t * 1.2 + Vector((0, 0, -1.2)), m + t * 1.2 + Vector((0, 0, -1.2)),
                                              m + t * 1.2 + Vector((0, 0, 1.6)), m - t * 1.2 + Vector((0, 0, 1.6))], vers_eau)
            else:
                vers_eau = -c.normale(s)
            prec = rang
            self.occupe.ajouter((rang[0].x + rang[1].x) / 2, (rang[0].y + rang[1].y) / 2, 5.0)
        lot.fin(lisse=False)
        s = (s0 + s1) / 2
        _ile, ext = self.lagon_largeurs(s)
        p = c.position(s, ext - 0.02)
        face = -c.normale(s)
        texte = A.etiquette("LA VAGUE", Vector((p.x, p.y, 5.6)), taille=1.6, hexa="1565C0")
        texte.rotation_euler = (math.radians(90), 0, math.atan2(face.y, face.x) + math.pi / 2)

    def depart(self):
        """Ligne de départ : ligne d'eau en damier qui flotte, et arche gonflable au nom du parc."""
        c = self.c
        t, n = plat(c, 0), c.normale(0)
        lot = D.Lot("Ligne de depart", [])
        noir, blanc = D.mat("1A0B4C", 0.4, 0.3), D.mat("FFFFFF", 0.4, 0.3)
        ile, ext = self.lagon_largeurs(0)
        k = 0
        u = ile
        while u < ext:
            p = c.position(0, u)
            lot.sphere(noir if k % 2 else blanc, Vector((p.x, p.y, 0.05)), 0.32, echelle=(1, 1, 0.8), segments=10, anneaux=6)
            u += 0.62
            k += 1
        lot.fin()
        rayon = W2 + 3.0
        bandes = [(k / 14, "FFD43B" if k % 2 == 0 else "2FB6E8") for k in range(14)]
        m_arche = A.degrade("Arche", "X", bandes, rugosite=0.3, vernis=0.6, constant=True, plage=(-rayon - 1.2, rayon + 1.2))
        centre = c.position(0, 0)
        centre.z = -1.0
        arche = A.arc("Arche", m_arche, centre, (t.x, t.y, 0), rayon, 1.2, moitie="haut")
        arche["perso"] = "decor"
        sommet = centre + Vector((0, 0, rayon + 1.4))
        tourne = Quaternion((0, 0, 1), math.atan2(n.y, n.x))
        panneau = D.Lot("Panneau", [D.mat("1565C0", 0.4, 0.4)])
        panneau.boite(panneau.materiaux[0], sommet, (17.0, 0.8, 3.0), rotation=tourne)
        for dz in (-1.75, 1.75):
            panneau.boite(D.mat_damier("FFFFFF", "1A0B4C", 0.5), sommet + Vector((0, 0, dz)), (17.0, 0.85, 0.5), rotation=tourne)
        panneau.fin(lisse=False)
        for sens in (-1, 1):
            face = t * sens
            texte = A.etiquette(NOM, sommet + face * 0.45 - Vector((0, 0, 0.75)), taille=1.6, hexa="FFD43B")
            texte.rotation_euler = (math.radians(90), 0, math.atan2(face.y, face.x) + math.pi / 2)

    def lignes_d_eau(self):
        """Lignes d'eau (flotteurs rouges et blancs) le long de la piste dans la piscine à vagues, bouées dans la rivière."""
        c = self.c
        lot = D.Lot("Lignes d eau", [])
        rouge, blanc, corde = D.mat("E63946", 0.35, 0.4), D.mat("FFFFFF", 0.35, 0.4), D.mat("F4F1EA", 0.6, 0.1)
        L = c.longueur
        debut, fin = self.s_levre + 26 - L, self.s_l1 - 12
        for cote in (-1, 1):
            u = cote * (W2 + 0.6)
            s, k = debut, 0
            while s < fin:
                if abs(s) > 2.0:
                    p = c.position(s, u)
                    lot.sphere(rouge if (k // 4) % 2 else blanc, Vector((p.x, p.y, 0.04)), 0.22, echelle=(1.4, 1.4, 1.0), segments=8, anneaux=5)
                s += 0.8
                k += 1
        lot.fin()
        bouees = D.Lot("Bouees", [])
        couleurs = ["FF5A5A", "FFD43B", "2FB6E8", "FF8FC8", "3DDC84"]
        s, k = self.s_l1 + 6, 0
        while s < self.s_c0 - 8:
            l_d, l_g = self.riviere_largeurs(s)
            cote = 1 if k % 2 else -1
            u = (l_g if cote > 0 else l_d) - cote * 1.6
            p = c.position(s, u)
            if k % 5 == 3:
                D.canard_geant(bouees, Vector((p.x, p.y, -0.45)), 0.9, cap=cap_de(plat(c, s)), inclinaison=0.0)
            else:
                D.bouee_anneau(bouees, (p.x, p.y, 0.05), 0.75, couleurs[k % len(couleurs)])
            s, k = s + 7.5, k + 1
        bouees.fin()

    # --- rivière : passerelle, cascade, île des enfants ------------------------------------------
    def passerelle(self):
        c, so = self.c, self.so
        s = so(13) + 1
        t, n = plat(c, s), c.normale(s)
        o = c.position(s, 0)
        lot = D.Lot("Passerelle", [])
        bois, blanc, pierre = D.mat("C68B4E", 0.7, 0.1), D.mat("FFFFFF", 0.35, 0.4), D.mat("D9C9A6", 0.8, 0.0)
        tourne = Quaternion((0, 0, 1), math.atan2(n.y, n.x))
        z = 4.2
        lot.boite(bois, Vector((o.x, o.y, z)), (26.0, 3.2, 0.45), rotation=tourne)
        for cote in (-1, 1):
            for sens in (-1, 1):
                p = o + n * cote * 11.5 + t * sens * 1.6
                lot.boite(pierre, Vector((p.x, p.y, (SOL + z) / 2)), (2.6, 0.8, z - SOL), rotation=tourne)
            for k in range(-12, 13, 2):
                p = o + n * k + t * 1.5 * cote
                lot.cone(blanc, Vector((p.x, p.y, z)), Vector((p.x, p.y, z + 1.1)), 0.05, 0.05, segments=5)
            a, b = o + n * -13 + t * 1.5 * cote, o + n * 13 + t * 1.5 * cote
            lot.cone(blanc, Vector((a.x, a.y, z + 1.1)), Vector((b.x, b.y, z + 1.1)), 0.07, 0.07, segments=6)
            # marches de chaque côté
            for k in range(8):
                p = o + n * cote * (13.0 + k * 0.6)
                lot.boite(pierre, Vector((p.x, p.y, SOL + (z - SOL) * (1 - k / 8) / 2)), (0.6, 3.2, (z - SOL) * (1 - k / 8)), rotation=tourne)
        lot.fin(lisse=False)
        for cote in (-1, 1):
            p = o + n * cote * 15
            self.occupe.ajouter(p.x, p.y, 4.0)

    def cascade(self):
        """Gros rocher à l'intérieur du crochet, d'où tombe une cascade dans la rivière."""
        c, so, h = self.c, self.so, self.hasard
        s = so(15) + 2
        u = W2 + 2.6
        o = c.position(s, u)
        lot = D.Lot("Rocher de la cascade", [])
        for _ in range(9):
            p = o + Vector((h.uniform(-2.5, 2.5), h.uniform(-2.5, 2.5), h.uniform(0, 3.0)))
            lot.ico(D.mat(h.choice(ROCAILLE), 0.85, 0.0), p, h.uniform(1.6, 2.8), echelle=(1, 1, 0.8), subdivisions=2,
                    bosses=0.25, graine=h.uniform(0, 50))
        lot.ico(D.mat("B9996F", 0.85, 0.0), o + Vector((0, 0, 4.5)), 2.2, echelle=(1, 1, 0.7), subdivisions=2, bosses=0.3, graine=7.0)
        for k in range(3):
            palm = o + Vector((h.uniform(-2, 2), h.uniform(-2, 2), 4.5))
            D.palmier(lot, palm, h.uniform(5.0, 7.0), h)
        lot.fin()
        self.occupe.ajouter(o.x, o.y, 6.0)
        eau = D.Lot("Cascade", [])
        m, m2 = D.mat("FFFFFF", 0.15, 0.6, emission=0.4), D.mat(A.CYAN_CLAIR, 0.1, 0.8, emission=0.3)
        vers = -c.normale(s)
        haut = o + Vector((0, 0, 5.0)) + vers * 2.0
        for _ in range(70):
            f = h.uniform(0, 1)
            p = haut + vers * (2.2 * f) + c.tangente(s) * h.uniform(-1.6, 1.6) - Vector((0, 0, 5.0 * f * f))
            eau.sphere(h.choice((m, m2)), p, h.uniform(0.35, 0.8), segments=10, anneaux=5)
        q = haut + vers * 2.6
        D.eclaboussure(eau, (q.x, q.y, 0.05), 2.2, h)
        eau.fin()

    def ile_des_enfants(self):
        """Aire de jeux d'eau sur l'île de la rivière : champignon-fontaine, grand seau qui se renverse, petit toboggan."""
        c, so, h = self.c, self.so, self.hasard
        # centre de l'île : entre l'aller et le retour de la rivière autour du lobe
        a = c.position(so(31), -W2 - 6)
        b = c.position(so(22), -W2 - 6)
        o = (a + b) / 2
        o = Vector((o.x, o.y, SOL))
        self.centre_enfants = o
        lot = D.Lot("Jeux d'eau", [])
        # sol coloré de l'aire de jeux
        couleurs = ["2FB6E8", "FFD43B", "FF8FC8", "3DDC84"]
        for k in range(4):
            a0, a1 = math.pi / 2 * k, math.pi / 2 * (k + 1)
            pts = [o + Vector((0, 0, 0.03))] + [o + Vector((math.cos(a0 + (a1 - a0) * j / 6) * 7.5, math.sin(a0 + (a1 - a0) * j / 6) * 7.5, 0.03))
                                                for j in range(7)]
            E.face_vers(lot, D.mat(couleurs[k], 0.6, 0.2), pts, (0, 0, 1))
        # champignon-fontaine
        p = o + Vector((-4.0, 2.0, 0))
        lot.cone(D.mat("FFFFFF", 0.4, 0.3), p, p + Vector((0, 0, 3.0)), 0.35, 0.3, segments=12)
        lot.sphere(D.mat("FF5A5A", 0.3, 0.5), p + Vector((0, 0, 3.0)), 2.4, echelle=(1, 1, 0.45), segments=24, anneaux=8)
        for k in range(7):
            ang = 2 * math.pi * k / 7
            lot.sphere(D.mat("FFFFFF", 0.4, 0.3), p + Vector((math.cos(ang) * 1.6, math.sin(ang) * 1.6, 3.65)), 0.32,
                       echelle=(1, 1, 0.4), segments=10, anneaux=5)
        rideau = D.mat(A.CYAN_CLAIR, 0.05, 0.9, alpha=0.45)
        lot.cone(rideau, p + Vector((0, 0, 0.05)), p + Vector((0, 0, 2.9)), 2.5, 2.35, segments=24)
        # le grand seau sur sa tour
        q = o + Vector((3.0, -1.5, 0))
        poteaux = D.mat("1E88E5", 0.35, 0.5)
        for dx in (-1.8, 1.8):
            for dy in (-1.8, 1.8):
                lot.cone(poteaux, q + Vector((dx, dy, 0)), q + Vector((dx, dy, 6.5)), 0.18, 0.18, segments=8)
        for z, couleur in ((2.2, "FFD43B"), (4.4, "3DDC84")):
            lot.boite(D.mat(couleur, 0.5, 0.2), q + Vector((0, 0, z)), (3.9, 3.9, 0.25))
        lot.boite(D.mat("E53935", 0.4, 0.3), q + Vector((0, 0, 6.6)), (4.2, 4.2, 0.3))
        seau = q + Vector((0, 0, 8.2))
        lot.cone(D.mat("E53935", 0.35, 0.4), seau - Vector((0, 0, 1.4)), seau + Vector((0, 0, 1.2)), 1.3, 1.9, segments=20)
        lot.tore(D.mat("FFD43B", 0.35, 0.4), seau + Vector((0, 0, 1.2)), 1.9, 0.15, segments=(24, 6))
        for k in range(30):
            ang = h.uniform(0, 6.3)
            r = h.uniform(0, 1.6)
            z = h.uniform(0.2, 6.5)
            lot.sphere(rideau, q + Vector((math.cos(ang) * r + 2.0, math.sin(ang) * r, z)), h.uniform(0.25, 0.5), segments=8, anneaux=4)
        # petit toboggan jaune
        dep = q + Vector((1.9, 1.0, 4.4))
        arr = q + Vector((6.0, 4.0, 0.4))
        for k in range(10):
            f0, f1 = k / 10, (k + 1) / 10
            a3, b3 = dep.lerp(arr, f0), dep.lerp(arr, f1)
            a3.z = dep.z + (arr.z - dep.z) * (f0 ** 0.8)
            b3.z = dep.z + (arr.z - dep.z) * (f1 ** 0.8)
            lot.cone(D.mat("FFD43B", 0.3, 0.5), a3, b3, 0.6, 0.6, segments=10)
        lot.fin()
        self.occupe.ajouter(o.x, o.y, 9.0)

    # --- le reste du parc ---------------------------------------------------------------------------
    def libre(self, x, y, r, marge=1.0, eau=1.5):
        if not (self.x0 + 3 < x < self.x1 - 3 and self.y0 + 3 < y < self.y1 - 3):
            return False
        if self.f_trou(x, y) < r + eau or self.sous_toboggan(x, y, r):
            return False
        if self.dans_tour(x, y, r + 2):
            return False
        return self.occupe.libre(x, y, r, marge)

    def dans_tour(self, x, y, marge=0.0):
        o = self.centre_tour
        if (Vector((x, y, 0)) - Vector((o.x, o.y, 0))).length > 60:
            return False
        pied = self.pied_tour
        dedans = False
        n = len(pied)
        for k in range(n):
            a, b = pied[k], pied[(k + 1) % n]
            if (a.y > y) != (b.y > y) and x < a.x + (y - a.y) * (b.x - a.x) / (b.y - a.y):
                dedans = not dedans
        if dedans:
            return True
        if marge > 0:
            for p in pied[::2]:
                if (p.x - x) ** 2 + (p.y - y) ** 2 < marge * marge:
                    return True
        return False

    def plage_et_ile(self):
        """Transats, parasols, palmiers et maîtres-nageurs autour de la piscine à vagues et de la rivière."""
        c, h, L = self.c, self.hasard, self.c.longueur
        lot = D.Lot("Plage", [])
        # rangées de transats face à l'eau, sur la plage (côté extérieur) et sur l'île
        n_transats = 0
        for cote, debut, fin, ecart in ((1, self.so(112) - L, self.so(8), 5.0), (-1, self.s_levre + 20 - L, self.s_l1 - 14, 6.0)):
            s = debut
            while s < fin:
                ile, ext = self.lagon_largeurs(s)
                bord = ext if cote > 0 else ile
                for rang in (0, 1):
                    u = bord + cote * (3.2 + rang * 3.4)
                    p = c.position(s, u)
                    if self.libre(p.x, p.y, 1.2, marge=0.3, eau=1.0):
                        cap = cap_de(c.normale(s) * -cote)
                        transat(lot, Vector((p.x, p.y, SOL)), cap, h.choice(SERVIETTES))
                        self.transats.append((Vector((p.x, p.y, SOL)), cap))
                        self.occupe.ajouter(p.x, p.y, 1.1)
                        n_transats += 1
                        if rang == 0 and int(s / ecart) % 2 == 0:
                            q = p + c.tangente(s).to_2d().to_3d() * 1.6
                            if self.libre(q.x, q.y, 0.4, marge=0.1, eau=1.0):
                                NL.parasol(Vector((q.x, q.y, SOL)), [h.choice(SERVIETTES), "FFFFFF"], h)
                s += 2.2
        # maîtres-nageurs
        for k, (s, cote) in enumerate(((self.so(110), 1), (self.so(2), -1), (self.so(120), 1), (self.so(27), 1))):
            if self.dans(s, self.s_l1, self.s_c0):
                l_d, l_g = self.riviere_largeurs(s)
                bord = l_g if cote > 0 else l_d
            else:
                ile, ext = self.lagon_largeurs(s)
                bord = ext if cote > 0 else ile
            p = c.position(s, bord + cote * 1.8)
            if self.libre(p.x, p.y, 1.0, marge=0.2, eau=0.8):
                chaise_surveillant(lot, Vector((p.x, p.y, SOL)), cap_de(c.normale(s) * -cote))
                self.occupe.ajouter(p.x, p.y, 1.5)
        lot.fin()
        info(n_transats, "transats")

    def snack(self):
        """Kiosque à glaces et boissons sur l'île de la piscine à vagues."""
        c, so = self.c, self.so
        s = so(4)
        ile, _ext = self.lagon_largeurs(s)
        p = c.position(s, ile - 9.0)
        face = c.normale(s)
        cap = cap_de(face)
        tourne = Quaternion((0, 0, 1), cap)
        lot = D.Lot("Snack", [])
        lot.boite(D.mat("FFF1D0", 0.6, 0.1), Vector((p.x, p.y, SOL + 1.6)), (4.0, 7.0, 3.2), rotation=tourne)
        lot.boite(D.mat("FFFFFF", 0.4, 0.3), Vector((p.x, p.y, SOL + 3.3)), (4.6, 7.6, 0.25), rotation=tourne)
        for k in range(8):
            q = p + face * 2.8 + Vector((-face.y, face.x, 0)) * (-3.3 + k * 0.95)
            rot = tourne @ Quaternion((0, 1, 0), math.radians(18))
            lot.boite(D.mat("E63946" if k % 2 else "FFFFFF", 0.6, 0.1), Vector((q.x, q.y, SOL + 2.9)), (2.0, 0.95, 0.08), rotation=rot)
        lot.boite(D.mat("2FB6E8", 0.4, 0.3), p + face * 2.05 + Vector((0, 0, SOL + 1.05)), (0.15, 6.6, 1.1), rotation=tourne)
        # tables et parasols
        for k in range(4):
            q = p + face * 6.5 + Vector((-face.y, face.x, 0)) * (-4.5 + k * 3.0)
            lot.cone(D.mat("FFFFFF", 0.4, 0.3), Vector((q.x, q.y, SOL)), Vector((q.x, q.y, SOL + 0.75)), 0.06, 0.06, segments=6)
            lot.cone(D.mat("FFFFFF", 0.4, 0.3), Vector((q.x, q.y, SOL + 0.72)), Vector((q.x, q.y, SOL + 0.78)), 0.5, 0.5, segments=12)
        lot.fin(lisse=False)
        texte = A.etiquette("SNACK", p + face * 2.15 + Vector((0, 0, SOL + 3.75)), taille=0.9, hexa="E63946")
        texte.rotation_euler = (math.radians(90), 0, cap + math.pi / 2)
        self.occupe.ajouter(p.x, p.y, 4.5)
        self.occupe.ajouter((p + face * 6.5).x, (p + face * 6.5).y, 5.0)

    def vegetation(self):
        """Palmiers dans le parc, haie et arbres tout autour, collines au loin, nuages."""
        h = self.hasard
        lot = D.Lot("Palmiers", [])
        n = 0
        for _ in range(4000):
            if n >= 70:
                break
            x, y = h.uniform(self.x0, self.x1), h.uniform(self.y0, self.y1)
            if not self.libre(x, y, 1.2, marge=4.0, eau=2.0):
                continue
            D.palmier(lot, Vector((x, y, SOL)), h.uniform(6.0, 9.5), h)
            self.occupe.ajouter(x, y, 1.5)
            n += 1
        lot.fin()
        # clôture, haie et arbres au bord du parc
        bord = D.Lot("Bord du parc", [])
        haie = [D.mat(x, 0.8, 0.0) for x in ("3F8A3E", "4E9B47")]
        x0, y0, x1, y1 = self.x0 + 1.5, self.y0 + 1.5, self.x1 - 1.5, self.y1 - 1.5
        coins = [Vector((x0, y0, SOL)), Vector((x1, y0, SOL)), Vector((x1, y1, SOL)), Vector((x0, y1, SOL))]
        for k in range(4):
            a, b = coins[k], coins[(k + 1) % 4]
            d = (b - a)
            m = int(d.length / 4)
            for j in range(m):
                p = a.lerp(b, (j + 0.5) / m)
                bord.boite(haie[j % 2], p + Vector((0, 0, 0.9)), (4.1 if abs(d.x) > 1 else 1.4, 1.4 if abs(d.x) > 1 else 4.1, 1.8))
        bord.fin(lisse=False)
        arbres = D.Lot("Arbres", [])
        for k in range(4):
            a, b = coins[k], coins[(k + 1) % 4]
            d = b - a
            dehors = Vector((d.y, -d.x, 0)).normalized()
            m = int(d.length / 9)
            for j in range(m):
                p = a.lerp(b, (j + h.uniform(0.2, 0.8)) / m) + dehors * h.uniform(4, 16)
                arbre(arbres, p, h.uniform(8, 14), h)
        arbres.fin()
        collines = D.Lot("Collines", [])
        for k in range(26):
            a = 2 * math.pi * k / 26 + h.uniform(-0.05, 0.05)
            r = h.uniform(420, 700)
            p = Vector((math.cos(a) * r, math.sin(a) * r, -10))
            collines.ico(D.mat(h.choice(["6FAE5A", "5E9E50", "7DBA66", "89C070"]), 0.9, 0.0), p, h.uniform(70, 130),
                         echelle=(1.6, 1.0, h.uniform(0.35, 0.6)), rotation=Quaternion((0, 0, 1), a), subdivisions=2,
                         bosses=0.15, graine=k * 3.1)
        collines.fin()
        if not EXPORT:
            nuages = D.Lot("Nuages", [])
            for k in range(10):
                a = h.uniform(0, 6.3)
                r = h.uniform(250, 600)
                D.nuage(nuages, (math.cos(a) * r, math.sin(a) * r, h.uniform(90, 160)), h.uniform(14, 26), h)
            nuages.fin()

    # --- jeu ----------------------------------------------------------------------------------------
    # --- eau qui coule : bout du grand toboggan, jets de la remontée ---------------------------------
    def chute_levre(self):
        """Au bout du grand toboggan, l'eau déborde de la lèvre et tombe en rideau dans la piscine à vagues."""
        c, h = self.c, self.hasard
        s = self.s_levre
        t, n = plat(c, s), c.normale(s)
        o = c.centre(s)
        lot = D.Lot("Chute du toboggan", [])
        ecume = D.mat("E9FBFF", 0.2, 0.5, emission=0.25)
        m, m2 = D.mat("FFFFFF", 0.15, 0.6, emission=0.4), D.mat(A.CYAN_CLAIR, 0.1, 0.8, emission=0.3)
        # la coupe de l'eau au bout du toboggan : une nappe d'écume (sinon on voit dedans comme dans un aquarium)
        interieur, _ext = coupe_toboggan()
        coupe = [(-W2 + 0.05, 0.0)] + [(u, z) for u, z in interieur if z < -0.05] + [(W2 - 0.05, 0.0)]
        E.face_vers(lot, ecume, [Vector((o.x + n.x * u, o.y + n.y * u, H_LEVRE + z)) + t * 0.03 for u, z in coupe], t)
        # le rideau d'eau : une nappe en parabole (vers l'avant, puis tout droit en bas), avec des filets blancs
        nappe = [D.mat("7FE0F2", 0.05, 0.85, emission=0.15), D.mat("E4FAFF", 0.1, 0.7, emission=0.3)]
        us = self.abscisses(-W2 + 0.4, W2 - 0.4, 0.8)
        fs = [k / 10 for k in range(11)]

        def pt(u, f_):
            z = H_LEVRE - 0.15 - (H_LEVRE - 0.15 + 0.2) * f_ * f_
            return Vector((o.x, o.y, z)) + t * (0.15 + 2.6 * f_) + n * u

        for i in range(len(us) - 1):
            mm = nappe[1] if i % 3 == 1 else nappe[0]
            for j in range(len(fs) - 1):
                q = [pt(us[i], fs[j]), pt(us[i + 1], fs[j]), pt(us[i + 1], fs[j + 1]), pt(us[i], fs[j + 1])]
                lot.face(mm, q)
                lot.face(mm, q[::-1])
        # écume en haut (là où l'eau passe la lèvre) et en bas (dans la piscine)
        for _ in range(26):
            u = h.uniform(-W2 + 0.5, W2 - 0.5)
            lot.sphere(h.choice((m, m2)), Vector((o.x, o.y, H_LEVRE - 0.1)) + t * 0.3 + n * u, h.uniform(0.25, 0.45),
                       echelle=(1, 1, 0.6), segments=8, anneaux=4)
        for _ in range(40):
            u = h.uniform(-W2 + 0.2, W2 - 0.2)
            p = Vector((o.x, o.y, 0.05)) + t * h.uniform(1.8, 4.5) + n * u
            lot.sphere(h.choice((m, m2)), p, h.uniform(0.6, 1.1), echelle=(1, 1, 0.4), segments=10, anneaux=5)
        lot.fin()

    def jets(self):
        """Les buses de la remontée : des jets qui poussent l'eau vers le haut (écume en V à la surface)."""
        c = self.c
        lot = D.Lot("Jets de la remontee", [])
        buse, ecume = D.mat("3A4A55", 0.4, 0.6), D.mat("FFFFFF", 0.2, 0.5, emission=0.3)
        s = self.s_c0 + 6
        while s < self.s_p0 - 4:
            t, zs = plat(c, s), self.surface(s)
            for cote in (-1, 1):
                p = c.position(s, cote * (W2 - 0.05))
                a = Vector((p.x, p.y, zs - 0.5))
                lot.cone(buse, a - c.normale(s) * cote * 0.1, a - c.normale(s) * cote * 0.7 + t * 0.4, 0.3, 0.18, segments=8)
                for k in range(5):
                    sk = s + 1.0 + k * 1.1
                    q = c.position(sk, cote * (W2 - 0.9 - k * 0.45))
                    lot.sphere(ecume, Vector((q.x, q.y, self.surface(sk) + 0.03)), 0.55 - k * 0.07,
                               echelle=(1.4, 1.4, 0.25), segments=10, anneaux=4)
            s += 10.0
        lot.fin()

    # --- autres attractions du parc (décor) ------------------------------------------------------
    def bande_libre(self, o, d, longueur, r, eau=3.0):
        """Toute une bande (de o, dans la direction d) est-elle libre ?"""
        k = 0.0
        while k <= longueur:
            q = o + d * k
            if not self.libre(q.x, q.y, r, marge=1.0, eau=eau):
                return False
            k += 3.0
        return True

    def kamikaze(self):
        """Tour « kamikaze » : deux toboggans presque à pic qui finissent dans un long bassin de réception."""
        c, so = self.c, self.so
        choix = None
        for k in (52, 50, 54, 48, 56, 46):
            for dist in (22.0, 26.0, 30.0, 18.0):
                for cote in (1, -1):
                    o = c.position(so(k), cote * (W2 + dist))
                    for sens in (1, -1):
                        d = plat(c, so(k)) * sens
                        if self.bande_libre(o, d, 50.0, 4.5):
                            choix = (o, d)
                            break
                    if choix:
                        break
                if choix:
                    break
            if choix:
                break
        if choix is None:
            info("kamikaze : pas de place")
            return
        o, d = choix
        cote = Vector((-d.y, d.x, 0))
        o = Vector((o.x, o.y, SOL))
        H = 20.0
        lot = D.Lot("Kamikaze", [])
        acier, plateau, rampe = D.mat("E53935", 0.35, 0.6), D.mat("D9D6CF", 0.7, 0.05), D.mat("FFFFFF", 0.3, 0.5)
        rot = Quaternion((0, 0, 1), cap_de(d))
        for a in (-2.4, 2.4):
            for b in (-2.4, 2.4):
                p = o + d * a + cote * b
                lot.cone(acier, p - Vector((0, 0, 0.2)), p + Vector((0, 0, H + 2.8)), 0.25, 0.25, segments=8)
        for z in (6.8, 13.6, H):
            lot.boite(plateau, o + Vector((0, 0, z)), (5.4, 5.4, 0.3), rotation=rot)
            for a in (-1, 1):       # garde-corps
                q = o + cote * a * 2.6 + Vector((0, 0, z + 1.0))
                lot.cone(rampe, q - d * 2.6, q + d * 2.6, 0.05, 0.05, segments=5)
        for k, (z0, z1) in enumerate(((SOL, 6.8), (6.8, 13.6), (13.6, H))):    # escaliers en zigzag sur le côté
            sens = 1 if k % 2 == 0 else -1
            for j in range(14):
                f_ = j / 14
                q = o - cote * 3.4 + d * sens * (-2.4 + 4.8 * f_)
                lot.boite(plateau, Vector((q.x, q.y, z0 + (z1 - z0) * f_ + 0.1)), (0.5, 1.3, 0.14), rotation=rot)
            a, b = o - cote * 4.1 + d * sens * -2.4, o - cote * 4.1 + d * sens * 2.4
            lot.cone(rampe, Vector((a.x, a.y, z0 + 1.0)), Vector((b.x, b.y, z1 + 1.0)), 0.05, 0.05, segments=5)
        lot.cone(D.mat("1E88E5", 0.5, 0.2), o + Vector((0, 0, H + 2.7)), o + Vector((0, 0, H + 4.6)), 4.0, 0.1, segments=4)
        # les deux toboggans et le bassin de réception
        depart = o + d * 2.7
        arrivee = o + d * 30.0
        couleurs = [("FFD43B", "FF8A1F"), ("2FB6E8", "1565C0")]
        for k, dec in enumerate((-1.2, 1.2)):
            chemin = []
            for j in range(41):
                f_ = j / 40
                p = depart.lerp(arrivee, f_) + cote * dec
                p.z = SOL + 0.75 + (H + 0.3 - SOL - 0.75) * (1 - f_) ** 2.4
                chemin.append(p)
            fin = arrivee + cote * dec + d * 12.0
            fin.z = SOL + 0.75
            debut = depart + cote * dec - d * 1.0
            debut.z = H + 0.3
            chemin = [debut] + chemin + [fin]
            m1, m2 = D.mat(couleurs[k][0], 0.15, 0.75), D.mat(couleurs[k][1], 0.25, 0.6)
            tube(lot, m1, chemin, 0.75, n=12, bandes=lambda i, m1=m1, m2=m2: m2 if i % 6 == 0 else m1, demi=True)
            for j in range(6, len(chemin) - 2, 5):
                p = chemin[j]
                if p.z > SOL + 1.6:
                    lot.cone(acier, Vector((p.x, p.y, SOL - 0.2)), p - Vector((0, 0, 0.75)), 0.12, 0.12, segments=6)
        blanc = D.mat(MARGELLE, 0.45, 0.25)
        centre = o + d * 37.0
        lot.boite(blanc, Vector((centre.x, centre.y, SOL + 0.25)), (24.0, 6.6, 0.5), rotation=rot)
        lot.boite(D.mat("3CC8E8", 0.1, 0.7), Vector((centre.x, centre.y, SOL + 0.42)), (23.0, 5.6, 0.2), rotation=rot)
        lot.fin()
        for t in range(0, 51, 3):
            q = o + d * t
            self.occupe.ajouter(q.x, q.y, 4.5)
        self.kamikaze_o = (o, d)
        info("kamikaze ok")

    def pataugeoire(self):
        """Pataugeoire des petits : bassin rond peu profond, petit toboggan, jets d'eau, champignon."""
        c, so, h = self.c, self.so, self.hasard
        o = None
        for k in (92, 90, 94, 88, 96, 55, 57, 53, 30, 33):
            for dist in (24.0, 28.0, 20.0, 34.0):
                for cote in (1, -1):
                    p = c.position(so(k), cote * (W2 + dist))
                    if self.libre(p.x, p.y, 10.5, marge=1.0, eau=3.0):
                        o = p
                        break
                if o:
                    break
            if o:
                break
        if o is None:
            info("pataugeoire : pas de place")
            return
        o = Vector((o.x, o.y, SOL))
        lot = D.Lot("Pataugeoire", [])
        blanc = D.mat(MARGELLE, 0.45, 0.25)
        lot.cone(blanc, o - Vector((0, 0, 0.1)), o + Vector((0, 0, 0.45)), 9.6, 9.6, segments=40)
        lot.cone(D.mat("5AD8F0", 0.08, 0.8), o + Vector((0, 0, 0.45)), o + Vector((0, 0, 0.5)), 9.0, 9.0, segments=40)
        # champignon
        p = o + Vector((-3.5, 1.5, 0.5))
        lot.cone(D.mat("FFFFFF", 0.4, 0.3), p, p + Vector((0, 0, 2.2)), 0.25, 0.2, segments=10)
        lot.sphere(D.mat("FFD43B", 0.3, 0.5), p + Vector((0, 0, 2.2)), 1.7, echelle=(1, 1, 0.42), segments=20, anneaux=8)
        # petit toboggan sur une plate-forme
        q = o + Vector((3.0, -2.0, 0.5))
        for dx in (-0.9, 0.9):
            for dy in (-0.9, 0.9):
                lot.cone(D.mat("E53935", 0.35, 0.5), q + Vector((dx, dy, 0)), q + Vector((dx, dy, 1.7)), 0.1, 0.1, segments=6)
        lot.boite(D.mat("1E88E5", 0.5, 0.2), q + Vector((0, 0, 1.6)), (2.0, 2.0, 0.15))
        chemin = [q + Vector((1.0 + 3.0 * f_, 1.2 * f_, 1.75 - 1.4 * f_ ** 0.9)) for f_ in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)]
        tube(lot, D.mat("3DDC84", 0.2, 0.6), chemin, 0.5, n=10, demi=True)
        # jets d'eau en arc
        jet = D.mat(A.CYAN_CLAIR, 0.05, 0.9, emission=0.2)
        for k in range(6):
            a = 2 * math.pi * k / 6 + 0.3
            base = o + Vector((math.cos(a) * 7.5, math.sin(a) * 7.5, 0.5))
            for j in range(8):
                f_ = j / 7
                lot.sphere(jet, base - Vector((math.cos(a), math.sin(a), 0)) * (3.0 * f_) + Vector((0, 0, 4.4 * f_ * (1 - f_))),
                           0.16, segments=6, anneaux=4)
        lot.fin()
        self.occupe.ajouter(o.x, o.y, 10.5)
        # des petits qui jouent dedans, des parents au bord
        for k in range(7):
            a = h.uniform(0, 6.3)
            r = h.uniform(2.0, 7.0)
            p = o + Vector((math.cos(a) * r, math.sin(a) * r, 0.5))
            baigneur(self.gens, p, h.uniform(0, 6.3), h.uniform(0.95, 1.2), h)
        for k in range(5):
            a = h.uniform(0, 6.3)
            p = o + Vector((math.cos(a) * 10.4, math.sin(a) * 10.4, 0))
            baigneur(self.gens, p, a + math.pi, h.uniform(1.65, 1.85), h)
        info("pataugeoire ok")

    def batiments(self):
        """Vestiaires et restaurant : bâtiments bas aux toits de couleur, au bord du parc."""
        lot = D.Lot("Batiments", [])
        x0, y0, x1, y1 = self.x0, self.y0, self.x1, self.y1
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        ax_x, ax_y = Vector((1, 0, 0)), Vector((0, 1, 0))
        # (nom, longueur, largeur, toit, axe du long côté, devant, candidats)
        projets = [("VESTIAIRES", 30.0, 9.0, "1E88E5", ax_x, ax_y,
                    [Vector((x, y0 + 11.0, SOL)) for x in sorted(self.abscisses(x0 + 22, x1 - 22, 4.0), key=lambda x: abs(x - mx))]),
                   ("RESTAURANT", 22.0, 12.0, "E53935", ax_y, -ax_x,
                    [Vector((x1 - 13.0, y, SOL)) for y in sorted(self.abscisses(y0 + 20, y1 - 20, 4.0), key=lambda y: abs(y - my))])]
        for nom, long_, larg, toit, ax, devant, cands in projets:
            p = None
            for q in cands:
                if all(self.libre(r.x, r.y, larg / 2 + 1.0, marge=1.0, eau=4.0)
                       for r in (q - ax * (long_ / 2 - larg / 2), q, q + ax * (long_ / 2 - larg / 2))):
                    p = q
                    break
            if p is None:
                info(nom, ": pas de place")
                continue
            tourne = Quaternion((0, 0, 1), cap_de(ax))
            lot.boite(D.mat("FFF4DE", 0.6, 0.1), p + Vector((0, 0, 2.0)), (long_, larg, 4.0), rotation=tourne)
            lot.boite(D.mat("FFFFFF", 0.4, 0.3), p + Vector((0, 0, 4.1)), (long_ + 1.0, larg + 1.0, 0.25), rotation=tourne)
            # toit en vagues
            for k in range(6):
                q = p + ax * (-long_ / 2 + long_ * (k + 0.5) / 6)
                lot.sphere(D.mat(toit, 0.4, 0.3), q + Vector((0, 0, 4.2)), 1.0, echelle=(long_ / 12 + 0.2, larg / 2 + 0.3, 1.1),
                           rotation=tourne, segments=16, anneaux=6)
            for k in range(5):     # portes de couleur
                q = p + ax * (-long_ / 2 + long_ * (k + 0.5) / 5) + devant * (larg / 2 + 0.03)
                E.face_vers(lot, D.mat(SERVIETTES[k % len(SERVIETTES)], 0.5, 0.2),
                            [q - ax * 0.8, q + ax * 0.8, q + ax * 0.8 + Vector((0, 0, 2.3)), q - ax * 0.8 + Vector((0, 0, 2.3))], devant)
            texte = A.etiquette(nom, p + devant * (larg / 2 + 0.55) + Vector((0, 0, 3.0)), taille=1.0, hexa="1A0B4C")
            texte.rotation_euler = (math.radians(90), 0, cap_de(devant) - math.pi / 2)
            for r in (p - ax * (long_ / 2 - larg / 2), p, p + ax * (long_ / 2 - larg / 2)):
                self.occupe.ajouter(r.x, r.y, larg / 2 + 1.0)
            if nom == "RESTAURANT":     # terrasse
                for k in range(6):
                    q = p + devant * (larg / 2 + 3.5 + 3.5 * (k // 3)) + ax * (-6 + 6 * (k % 3))
                    lot.cone(D.mat("FFFFFF", 0.4, 0.3), q, q + Vector((0, 0, 0.75)), 0.06, 0.06, segments=6)
                    lot.cone(D.mat("FFFFFF", 0.4, 0.3), q + Vector((0, 0, 0.72)), q + Vector((0, 0, 0.78)), 0.6, 0.6, segments=12)
                    NL.parasol(q + Vector((0.8, 0.0, 0)), ["E53935", "FFFFFF"], self.hasard)
                t_ = p + devant * (larg / 2 + 5)
                self.occupe.ajouter(t_.x, t_.y, 9.0)
            info(nom, "ok")
        lot.fin(lisse=False)

    def paillotes(self):
        """Parasols en paille sur les pelouses, avec deux transats dessous."""
        h = self.hasard
        lot = D.Lot("Paillotes", [])
        paille, frange, bois = D.mat("E8B65C", 0.75, 0.1), D.mat("C98E35", 0.75, 0.1), D.mat("B9773F", 0.6, 0.2)
        n = 0
        for _ in range(3000):
            if n >= 18:
                break
            x, y = h.uniform(self.x0, self.x1), h.uniform(self.y0, self.y1)
            if not self.libre(x, y, 3.0, marge=3.0, eau=5.0):
                continue
            p = Vector((x, y, SOL))
            lot.cone(bois, p, p + Vector((0, 0, 2.8)), 0.1, 0.1, segments=8)
            lot.cone(frange, p + Vector((0, 0, 2.35)), p + Vector((0, 0, 2.75)), 2.7, 2.45, segments=16)
            lot.cone(paille, p + Vector((0, 0, 2.6)), p + Vector((0, 0, 3.9)), 2.6, 0.1, segments=16)
            cap = h.uniform(0, 6.3)
            cote = Vector((-math.sin(cap), math.cos(cap), 0))
            for s in (-1, 1):
                q = p + cote * s * 1.0
                transat(lot, q, cap, h.choice(SERVIETTES))
                self.transats.append((q, cap))
            self.occupe.ajouter(x, y, 3.0)
            n += 1
        lot.fin()
        info(n, "paillotes")

    def baigneurs(self):
        """Du monde : allongé sur un transat sur trois, debout au bord de l'eau, dans l'eau de la plage."""
        c, h, L = self.c, self.hasard, self.c.longueur
        for p, cap in self.transats:
            if h.random() < 0.35:
                baigneur(self.gens, p, cap, h.uniform(1.6, 1.85), h, allonge=True)
        n = 0
        # debout sur les dalles, au bord de la piscine et de la rivière
        for _ in range(2500):
            if n >= 34:
                break
            s = h.uniform(0, L)
            if self.sur_toboggan(s):
                continue
            if self.dans(s, self.s_l1, self.s_c0):
                l_d, l_g = self.riviere_largeurs(s)
            else:
                l_d, l_g = self.lagon_largeurs(s)
            cote = h.choice((-1, 1))
            u = (l_g if cote > 0 else l_d) + cote * h.uniform(1.4, 3.5)
            p = c.position(s, u)
            if not self.libre(p.x, p.y, 0.4, marge=0.2, eau=0.9):
                continue
            baigneur(self.gens, Vector((p.x, p.y, SOL)), cap_de(c.normale(s) * -cote) + h.uniform(-0.8, 0.8), h.uniform(1.55, 1.9), h)
            self.occupe.ajouter(p.x, p.y, 0.5)
            n += 1
        # dans l'eau, sur la plage de la piscine à vagues (loin de la piste)
        m = 0
        for _ in range(1500):
            if m >= 16:
                break
            s = h.uniform(self.so(112) - L, self.so(6))
            _ile, ext = self.lagon_largeurs(s)
            if ext < W2 + 5.0:
                continue
            u = h.uniform(W2 + 4.0, ext - 0.5)
            p = c.position(s, u)
            z = self.fond(p.x, p.y)
            if not (-1.1 < z < -0.25):
                continue
            baigneur(self.gens, Vector((p.x, p.y, z)), cap_de(c.normale(s) * -1) + h.uniform(-1.2, 1.2), h.uniform(1.3, 1.85), h)
            m += 1
        info(n, "baigneurs debout,", m, "dans l'eau,", len(self.transats), "transats")

    def cerceau(self):
        """Cerceau juste après la lèvre du grand toboggan : on le traverse en sautant dans la piscine à vagues."""
        c = self.c
        s = self.s_levre + 7
        t = plat(c, s)
        centre = c.centre(s)
        centre.z = H_LEVRE - 1.0
        R = 5.5
        lot = D.Lot("Cerceau du grand plongeon", [])
        lot.tore(D.mat(A.ORANGE, 0.25, 0.6, emission=1.5), centre, R, 0.7, direction=t, segments=(48, 12))
        jaune = D.mat(A.JAUNE, 0.25, 0.6, emission=1.5)
        e1, e2 = c.normale(s), Vector((0, 0, 1))
        for k in range(10):
            a = 2 * math.pi * k / 10
            p1 = centre + (e1 * math.cos(a - 0.14) + e2 * math.sin(a - 0.14)) * R
            p2 = centre + (e1 * math.cos(a + 0.14) + e2 * math.sin(a + 0.14)) * R
            lot.cone(jaune, p1, p2, 0.75, 0.75, segments=16)
        lot.fin()
        # deux poteaux qui le tiennent, plantés dans la piscine
        poteaux = D.Lot("Poteaux du cerceau", [D.mat("FFFFFF", 0.35, 0.5)])
        for cote in (-1, 1):
            p = centre + e1 * cote * (R + 0.6)
            poteaux.cone(poteaux.materiaux[0], Vector((p.x, p.y, FOND_LAGON)), p, 0.22, 0.22, segments=8)
        poteaux.fin()
        return centre, t, R

    def construire(self):
        self.objets_eau = []
        self.occupe = NL.Occupation(8.0)
        self.transats = []
        self.gens = D.Lot("Baigneurs", [])
        collision = D.Lot("Collision", [D.mat("FF00FF", 0.5, 0.0)])
        self.preparer_eau()
        self.sols(collision)
        info("sol")
        eau_tob = D.Lot("Eau toboggans", [E.mat_eau("Eau toboggans", "52D6F0", 0.3, "B4F2FF")])
        self.toboggan("Toboggan vert", self.s_c0, self.s_p0 + 0.5, VERT_TOBOGGAN, collision, eau_tob)
        self.toboggan("Grand toboggan", self.s_p1 - 0.5, self.s_levre, JAUNE_TOBOGGAN, collision, eau_tob)
        self.piliers(self.s_c0, self.s_p0, 8.0, "2E7D32")
        self.piliers(self.s_p1, self.s_levre, 8.0, "1565C0")
        self.bassin_perche(collision, eau_tob)
        o = eau_tob.fin(lisse=False)
        o.visible_shadow = False
        self.objets_eau.append(o)
        info("toboggans")
        self.tour(collision)
        self.toboggans_de_decor()
        self.chute_levre()
        self.jets()
        info("tour")
        self.machine_a_vagues()
        self.depart()
        self.lignes_d_eau()
        self.passerelle()
        self.cascade()
        self.ile_des_enfants()
        self.snack()
        self.kamikaze()
        self.pataugeoire()
        self.batiments()
        self.plage_et_ile()
        self.paillotes()
        self.baigneurs()
        self.gens.fin()
        self.vegetation()
        info("decor")
        so, L = self.so, self.c.longueur
        # anneaux turbo (s, hauteur au-dessus de la ligne de la piste, décalage)
        self.liste_anneaux = [(28.0, NAGE + 0.6, 0.0), (so(29), NAGE + 1.5, 0.0), (self.s_c0 + 58, NAGE + 1.8, 0.0)]
        NL.anneaux_turbo(self.c, self.liste_anneaux)
        self.cerceau_jeu = self.cerceau()
        self.lignes_perles = [(14.0, 4.0, 1.3), (so(4), -3.0, 1.3), (so(9) + 2, 3.0, 1.3), (so(20), 0.0, 1.3), (so(33), -3.0, 1.3),
                              (so(37), 3.0, 1.3), (self.s_c0 + 25, 0.0, 1.3), (so(68), -3.0, 1.3), (so(75), 2.5, 1.3),
                              (so(84), 0.0, 1.3), (so(97), -3.0, 1.3), (self.s_levre + 28 - L, 0.0, 1.3)]
        NL.perles(self.c, self.lignes_perles)
        o = collision.fin(lisse=False)
        o["perso"] = "collision"
        o.hide_render = True
        self.collision = o
        info("jeu", len(o.data.polygons), "faces de collision")


# ---------------------------------------------------------------------------
# Export vers Unity
# ---------------------------------------------------------------------------
COULEURS_EAU = {"Eau parc": ("2FC4E6", 0.72), "Eau toboggans": ("3CCDEB", 0.62)}


def exporter(niv, dossier):
    import export_unity as X
    c = niv.c
    scene = bpy.context.scene
    eaux = []
    for obj in niv.objets_eau:
        hexa, alpha = COULEURS_EAU[obj.name]
        couleur = A.couleur(hexa)[:3] + (alpha,)
        NL.colorer_sommets(obj, lambda i, co, couleur=couleur: couleur)
        X.un_seul_materiau(obj)
        eaux.append(obj)
    collision = niv.collision
    X.un_seul_materiau(collision)
    exclus = {"Perles"}
    autres = [o for o in scene.objects if o.type in ("MESH", "CURVE", "FONT") and o not in eaux and o is not collision
              and o.name not in exclus and o.get("perso") not in ("rayon", "brume")]
    prets = X.preparer(autres)
    objets = X.decouper(prets + eaux + [collision], taille=80.0)
    print(f"DECOUPE -> {len(objets)} objets", flush=True)
    X.exporter_fbx(objets, os.path.join(dossier, "Modeles", "Niveaux", FICHIER + ".fbx"))

    def v(p):
        return [round(p[0], 3), round(p[1], 3), round(p[2], 3)]

    centre, direction, rayon = niv.cerceau_jeu
    so, L = niv.so, c.longueur
    donnees = {
        "nom": NOM,
        "repere": "Blender (x, y, z), z vers le haut ; eau de la piscine a vagues z = 0, dalles z = 0.5, bassin perche z = 14",
        "longueur": round(L, 3),
        "largeur": c.largeur,
        "pas": round(c.pas, 5),
        "points": [k for p in c.points for k in v(p)],
        "s_points": [round(s, 2) for s in c.s_points],
        "zones": [{"nom": nom, "debut": round(d, 4), "fin": round(f, 4)} for nom, d, f in c.bornes()],
        "anneaux": [{"centre": v(c.position(s, u, h)), "direction": v(c.tangente(s)), "rayon": 4.4} for s, h, u in niv.liste_anneaux],
        "cerceau": {"centre": v(centre), "direction": v(direction), "rayon": rayon},
        "tremplin": False,
        "fleches": [],
        "perles": [x for s, u, h in niv.lignes_perles for k in range(5) for x in v(c.position(s + k * 2.6, u, h))],
        # par point du tracé : hauteur de l'eau et milieu (0 vagues, 1 rivière, 2 remontée, 3 bassin perché, 4 toboggan)
        "surfaces": [round(niv.surface(i * c.pas) if niv.milieu(i * c.pas) != 0 else 0.0, 2) for i in range(c.n)],
        "milieux": [niv.milieu(i * c.pas) for i in range(c.n)],
        "ambiances": [
            {"nom": "piscine a vagues", "eau": "2FB9DB", "densite": 0.02, "air": "DCEEFA", "densite_air": 0.0007},
            {"nom": "riviere", "eau": "34B6CF", "densite": 0.024, "air": "DCEEFA", "densite_air": 0.0007},
            {"nom": "remontee", "eau": "3CC4E0", "densite": 0.02, "air": "DCEEFA", "densite_air": 0.0007},
            {"nom": "bassin perche", "eau": "33B8E0", "densite": 0.02, "air": "DCEEFA", "densite_air": 0.0007},
            {"nom": "grand toboggan", "eau": "3CC4E0", "densite": 0.02, "air": "DCEEFA", "densite_air": 0.0007},
        ],
        # courants (m/s le long de la piste) : la rivière lente, les jets de la remontée, la pente du toboggan ;
        # « chasse » : la vague, toutes les 22 s, dans la piscine
        "courants": [
            {"debut": round(niv.s_l1, 1), "fin": round(niv.s_c0, 1), "force": 3.0, "chasse": False},
            {"debut": round(niv.s_c0, 1), "fin": round(niv.s_p0, 1), "force": 9.0, "chasse": False},
            {"debut": round(niv.s_p0, 1), "fin": round(niv.s_p1, 1), "force": 1.5, "chasse": False},
            {"debut": round(niv.s_p1, 1), "fin": round(niv.s_levre, 1), "force": 5.0, "chasse": False},
            {"debut": round(niv.s_chute0, 1), "fin": round(niv.s_chute1 + 6, 1), "force": 4.0, "chasse": False},
            {"debut": round(niv.s_levre + 20, 1), "fin": round(L, 1), "force": 8.0, "chasse": True},
            {"debut": 0.0, "fin": round(niv.s_l1 - 10, 1), "force": 8.0, "chasse": True},
        ],
        "chasse": {"periode": 22.0, "duree": 5.0, "annonce": "LA VAGUE !"},
    }
    chemin = os.path.join(dossier, "Donnees", FICHIER + ".json")
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(donnees, f)
    info("export", chemin)


# ---------------------------------------------------------------------------
# Vues
# ---------------------------------------------------------------------------
def main():
    global EXPORT
    args = sys.argv[sys.argv.index("--") + 1:]
    dossier = os.path.abspath(args[0])
    vues = args[1].split(",") if len(args) > 1 and args[1] else ["plan", "aerienne", "depart", "riviere", "remontee", "bassin",
                                                                  "toboggan", "saut", "parc"]
    rapide = "rapide" in args[2:]
    EXPORT = "export" in vues
    if EXPORT:
        D.QUALITE = 0.5
    os.makedirs(dossier, exist_ok=True)
    hasard = random.Random(2028)
    scene = A.nouvelle_scene()
    D.vider_cache()
    A.debut("decor")
    niv = Niveau(hasard)
    c = niv.c
    if vues == ["verif"]:
        niv.preparer_eau()
        niv.verifier()
        return
    niv.construire()
    niv.verifier()
    if EXPORT:
        exporter(niv, dossier)
        return

    fond = NL.ciel(scene)
    soleil = NL.soleil(scene)
    soleil.rotation_euler = (math.radians(42), math.radians(-12), math.radians(140))
    soleil.data.energy = 4.2
    groupes = NL.construire_coureurs(scene)
    info("coureurs")
    A.reglages(scene, 1920, 1080)
    try:
        scene.eevee.shadow_pool_size = "1024"
    except Exception:
        pass
    if rapide:
        scene.render.resolution_x, scene.render.resolution_y = 960, 540
        try:
            scene.eevee.taa_render_samples = 16
        except Exception:
            pass
    cam_d = bpy.data.cameras.new("Camera")
    cam_d.clip_end = 4000
    cam = bpy.data.objects.new("Camera", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    so = niv.so

    def rendre(nom):
        A.rendre(scene, os.path.join(dossier, nom))
        info("rendu", nom)

    def peloton(s0, hauteur=None):
        for nom, ds, u, roulis in NL.PLACEMENT:
            s = s0 + ds
            E.poser(groupes[nom], nom, c, s, u, roulis, niveau=niv.surface(s) if hauteur is None else None,
                    hauteur=hauteur if hauteur is not None else 1.31)

    if "plan" in vues:
        peloton(-36.0)
        cam_d.type, cam_d.ortho_scale = "ORTHO", max(niv.x1 - niv.x0, (niv.y1 - niv.y0) * 16 / 9) * 1.01
        cam.location = ((niv.x0 + niv.x1) / 2, (niv.y0 + niv.y1) / 2, 400)
        cam.rotation_euler = (0, 0, 0)
        cam_d.clip_end = 1000
        rendre("plan.png")
        cam_d.clip_end = 4000

    if "aerienne" in vues:
        peloton(-36.0)
        cam_d.type, cam_d.lens = "PERSP", 24
        NL.viser(cam, Vector((niv.x1 + 70, niv.y0 - 90, 150)), Vector(((niv.x0 + niv.x1) / 2, (niv.y0 + niv.y1) / 2, 0)))
        rendre("vue_aerienne.png")

    if "depart" in vues:
        peloton(-36.0)
        cam_d.type, cam_d.lens = "PERSP", 22
        q, cible = c.position(-50, 2.5), c.position(12, -1.0)
        NL.viser(cam, Vector((q.x, q.y, 3.2)), Vector((cible.x, cible.y, 3.5)))
        rendre("vue_depart.png")

    if "riviere" in vues:
        s0 = so(12) - 4
        peloton(s0)
        cam_d.type, cam_d.lens = "PERSP", 22
        q, cible = c.position(s0 - 16, -2.0), c.position(s0 + 22, 1.0)
        NL.viser(cam, Vector((q.x, q.y, 3.0)), Vector((cible.x, cible.y, 2.6)))
        rendre("vue_riviere.png")

    if "remontee" in vues:
        s0 = so(55)
        peloton(s0)
        cam_d.type, cam_d.lens = "PERSP", 22
        q, cible = c.position(s0 - 14, 0.0), c.position(s0 + 30, 0.0)
        NL.viser(cam, Vector((q.x, q.y, niv.surface(s0 - 14) + 3.0)), Vector((cible.x, cible.y, niv.surface(s0 + 30) + 1.5)))
        rendre("vue_remontee.png")

    if "parc" in vues and getattr(niv, "kamikaze_o", None):
        o, d = niv.kamikaze_o
        cote = Vector((-d.y, d.x, 0))
        peloton(-36.0)
        cam_d.type, cam_d.lens = "PERSP", 22
        for sens in (1, -1):
            q = o + d * 62 + cote * sens * 22
            if niv.x0 < q.x < niv.x1 and niv.y0 < q.y < niv.y1:
                break
        NL.viser(cam, Vector((q.x, q.y, 5.0)), o + d * 12 + Vector((0, 0, 8.0)))
        rendre("vue_parc.png")

    if "bassin" in vues:
        s0 = so(68)
        peloton(s0)
        cam_d.type, cam_d.lens = "PERSP", 22
        q, cible = c.position(s0 - 16, 3.0), c.position(s0 + 26, -2.0)
        NL.viser(cam, Vector((q.x, q.y, H_BASSIN + 3.0)), Vector((cible.x, cible.y, H_BASSIN + 3.0)))
        rendre("vue_bassin.png")

    if "toboggan" in vues:
        s0 = niv.s_chute0 - 8
        peloton(s0)
        cam_d.type, cam_d.lens = "PERSP", 20
        q, cible = c.position(s0 - 14, 0.0), c.position(s0 + 40, 0.0)
        NL.viser(cam, Vector((q.x, q.y, niv.surface(s0 - 14) + 3.2)), Vector((cible.x, cible.y, niv.surface(s0 + 40) + 1.0)))
        rendre("vue_toboggan.png")

    if "saut" in vues:
        sl = niv.s_levre
        centre, _d, _r = niv.cerceau_jeu
        peloton(sl - 34)
        E.poser(groupes["poisson-globe"], "poisson-globe", c, sl + 7, 0.3, 8, hauteur=0, tangage=0.2)
        groupes["poisson-globe"].location.z = centre.z - 1.0
        E.poser(groupes["pieuvre"], "pieuvre", c, sl - 5, 2.5, -6, niveau=niv.surface(sl - 5))
        cam_d.type, cam_d.lens = "PERSP", 22
        q = c.position(sl + 34, -10.0)
        NL.viser(cam, Vector((q.x, q.y, 4.0)), centre - Vector((0, 0, 0.5)))
        rendre("vue_saut.png")


if __name__ == "__main__":
    main()
