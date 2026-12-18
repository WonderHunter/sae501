# Circuit « L'aquarium englouti » : course dans un grand aquarium public qu'on visite (tracé fait à l'élastique :
# Tracé/IMG_9646.jpg). Un coup on nage dans les bassins, un coup dans les tunnels de verre des visiteurs, inondés :
#   1. le bassin de la baleine (départ, au rez-de-chaussée) ;
#   2. le tunnel des requins : il traverse le bassin des requins, monte en spirale autour de la colonne de corail
#      (le petit rond de la photo) et repasse deux fois au-dessus de lui-même ;
#   3. le lagon des tortues, à l'étage, sous la verrière : on y nage à la surface ;
#   4. le tunnel du récif : il redescend à travers le bassin des poissons tropicaux jusqu'au bassin de la baleine.
# Entre les bassins, le hall des visiteurs (au sec) : bancs, panneaux, piliers, accueil, boutique, gradins.
#   blender.exe -b -P niveau_aquarium.py -- <dossier de sortie> [plan,aerienne,depart,requins,tortues,recif] [rapide]
#   blender.exe -b -P niveau_aquarium.py -- <dossier> verif          (tracé et plan des bassins seulement)
#   blender.exe -b -P niveau_aquarium.py -- <Assets/Plouf du projet Unity> export
# Repère Blender (z vers le haut) : fond des bassins du bas z = 0, sol du hall z = -1, lagon des tortues à l'étage.
import json
import math
import os
import random
import sys
import time

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector, kdtree, noise
from mathutils.geometry import tessellate_polygon

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atelier as A  # noqa: E402
import decor as D  # noqa: E402
import niveau_egouts as E  # noqa: E402
import niveau_lagon as NL  # noqa: E402

NOM = "L'AQUARIUM ENGLOUTI"
FICHIER = "aquarium_englouti"
LARGEUR = 16.0
K = 0.16                                   # mètres par pixel de la photo (2000 x 1500)
CENTRE_PX = (966, 774)                     # milieu du tracé sur la photo -> origine
DECAL, R_IN, R_OUT, R_VERRE = 3.0, 7.0, 7.5, 7.25   # tunnels : axe au-dessus de la piste, rayons (collision, verre)
PONT = DECAL                               # plancher des tunnels : au niveau de la piste, comme le lit de sable des bassins
LIT, PENTE = LARGEUR / 2 + 2.0, 1.15       # demi-largeur du lit aplani sous la piste, pente des rochers
SOL_HALL = -1.0                            # sol du hall des visiteurs
TOIT = 50.0                                # plafond du bâtiment
MARGE_HALL = 22.0                          # hall tout autour des bassins
SURFACE_TUNNEL = 1000.0                    # les tunnels sont pleins d'eau, comme les tuyaux de l'égout (avant le 2026-12-18 :
                                           # l'eau au niveau du lagon, 27,5 m, et de l'air au-dessus)
DEGAGEMENT_ANNEAU = 18.0                   # pas de rocaille à moins de 18 m de l'anneau du demi-tour (bassin de la baleine)
BOUCHE_PLEINE = 3.5                        # dans les 3,5 derniers m d'un tunnel, le sable reste sous le plancher : le sol est
                                           # exporté en cases de 3 m, et le creux sous le tube débordait devant la bouche
# Arche de départ (2026-12-17) : au départ, la crête de rocaille passe à 7,5 m de l'axe (la piste qui revient est à 18,7 m)
# et l'arche normale (rayon 10,8 m, centrée) avait un pied dans la roche. Plus petite, plus fine et décalée de l'autre
# côté : ce pied s'arrête à 7,35 m de l'axe ; et près de l'arche, la crête est plus fine et poussée vers la piste qui
# revient (champ_rocaille), ce qui laisse 1,1 m entre le pied et la roche. L'autre pied est sur le sable, hors de la piste.
ARCHE_RAYON, ARCHE_EPAISSEUR = 8.5, 0.9
ARCHE_DECALAGE = 7.35 - ARCHE_RAYON - ARCHE_EPAISSEUR
# export : seuls les objets de plus de DECOUPE_MINIMUM triangles sont découpés en carreaux (voir exporter)
DECOUPE_MINIMUM = 15000
COLLERETTE = 7.0                           # à l'entrée du tunnel du récif (côté lagon) : collision en anneau autour du tube, de
                                           # R_OUT à R_OUT + 7 m, qui ferme presque tout le recoin entre la bouche et le mur du
                                           # bassin du récif (pas à la sortie des requins : le disque y couperait la spirale)

# les bassins : fond, surface de l'eau, haut des vitres
BASSINS = {
    "baleine": {"fond": 0.0, "eau": 24.0, "haut": 26.0, "titre": "LA BALEINE"},
    "requins": {"fond": 0.0, "eau": 35.5, "haut": 37.0, "titre": "LES REQUINS"},
    "tortues": {"fond": 19.5, "eau": 27.5, "haut": 30.5, "titre": "LES TORTUES"},
    "recif": {"fond": 0.0, "eau": 34.0, "haut": 36.0, "titre": "LE RÉCIF"},
}
ORDRE = ["baleine", "requins", "tortues", "recif"]
HALL = "hall"

# tracé relevé sur la photo, dans l'ordre du tour (pixels). Retouches : les points 24 à 32 et 48 à 54 sont écartés,
# le demi-tour 73 -> 2 est élargi, et le bas de la boucle de gauche (19 à 23) est descendu de 7 m pour laisser la place
# au tunnel du récif entre lui et le lagon.
TRACE_PX = [(1158, 592), (1142, 652), (1078, 680), (998, 670), (922, 652), (855, 630), (800, 602), (750, 578), (700, 547),
            (650, 508), (600, 465), (550, 435), (500, 427), (460, 435), (435, 460), (425, 505), (435, 550), (460, 575),
            (500, 598), (590, 654), (632, 685), (679, 713), (732, 735), (790, 749), (843, 769), (887, 813), (930, 857),
            (973, 906), (1023, 941), (1073, 981), (1117, 1021), (1157, 1058), (1178, 1109), (1203, 1163), (1232, 1191),
            (1250, 1197), (1300, 1190), (1350, 1180), (1400, 1170), (1450, 1150), (1490, 1110), (1508, 1060), (1500, 1020),
            (1470, 995), (1430, 975), (1350, 963), (1300, 960), (1250, 955), (1210, 935), (1170, 915), (1137, 879),
            (1107, 854), (1078, 830), (1055, 808), (1038, 772), (1035, 730), (1045, 680), (1060, 630), (1068, 588),
            (1078, 540), (1084, 500), (1078, 460), (1062, 415), (1030, 375), (990, 355), (950, 350), (910, 362), (885, 385),
            (872, 425), (880, 470), (900, 500), (940, 522), (1000, 525), (1055, 522), (1118, 540)]
# hauteur de la piste à chaque point : lagon 22 -> 26, descente du tunnel du récif, bassin de la baleine à 0,
# tunnel des requins qui monte jusqu'à 22
HAUTEURS = ([22.0] * 5 + [22.5, 23.0, 23.5, 24.0, 24.5, 25.0, 25.5, 26.0] + [26.0, 26.0, 26.0, 26.0, 25.5]
            + [24.0, 21.0, 17.5, 14.0, 10.5, 7.0, 4.0, 1.5, 0.0] + [0.0] * 27
            + [0.3, 0.8, 1.5, 2.2, 3.0] + [4.5, 6.0, 7.5, 9.0, 10.5, 12.0, 13.5, 15.0, 16.5, 18.0, 19.0, 20.0, 21.0, 21.5, 22.0, 22.0])
DEPART = 29   # la ligne de départ est dans le bassin de la baleine, à la sortie du tunnel du récif
assert len(HAUTEURS) == len(TRACE_PX)

# palette « vrai aquarium » (photos de référence) : le hall est dans le noir, les bassins brillent en bleu
# (assez soutenus : dans le jeu, un sable presque blanc prend toute l'image, l'exposition automatique baisse et les persos
# sortent ternes)
SABLE = ["C4B08A", "BAA580", "CCB993"]                       # sable naturel
SABLE_LAGON = ["E2CFA8", "D8C49E", "EAD8B4"]                 # lagon, sous la verrière
SABLE_REQUINS = ["9EA29D", "949993", "A9ACA6"]               # gravier gris
ROCHE = ["5F666E", "6E7379", "555B62", "7B776E", "686C72"]   # rocaille grise des bassins
DALLES = ["111827", "151D2E"]                                # sol du hall : pierre sombre cirée
SOMBRE = "0C111C"                                            # murs, plafond, cadres
LED = "3FA9FF"                                               # petites lumières bleues (marches, tunnels, socles)
# visiteurs
HAUTS = ["2B3A55", "5A2A35", "3E4A3A", "4A4A52", "23232B", "6B4A2E", "7A3B3B", "2F4B6B", "8A7A5A", "B04A3A", "D9A23A", "E8E4DA"]
BAS = ["1C2030", "2A2A33", "3B3F4A", "232A3A", "4A3B30", "5B6B85"]
PEAUX = ["F1CFB2", "E2B48E", "C68B65", "8D5A3C", "5E3A28"]
CHEVEUX = ["1E1612", "3B2618", "6B4A2A", "B98A4A", "D9C29A", "2A2A2A", "8A8A8A"]

DEBUT = time.time()
EXPORT = False


def info(*texte):
    print(f"[{time.time() - DEBUT:6.1f} s]", *texte, flush=True)


def controles():
    pts = []
    for k in list(range(DEPART, len(TRACE_PX))) + list(range(DEPART)):
        px, py = TRACE_PX[k]
        pts.append(((px - CENTRE_PX[0]) * K, -(py - CENTRE_PX[1]) * K, HAUTEURS[k]))
    return pts


def axe(c, s):
    return c.centre(s) + Vector((0, 0, DECAL))


def anneau(c, s, rayon, n, sens=1):
    """n + 1 points autour de l'axe du tunnel (le dernier = le premier) ; le point 0 est au fond."""
    _t, nh, b = E.cadre(c, s)
    o = axe(c, s)
    return [o + (nh * math.cos(a) + b * math.sin(a)) * rayon for a in (sens * 2 * math.pi * j / n - math.pi / 2 for j in range(n + 1))]


def mat_verre(nom, hexa, alpha):
    m = A.materiau(nom, hexa, 0.05, 0.0, alpha)
    try:
        m.use_backface_culling = False
    except Exception:
        pass
    return m


def sens_plat(c, s):
    t = c.tangente(s)
    return Vector((t.x, t.y, 0)).normalized()


def cap_de(v):
    return math.atan2(v.y, v.x)


def sur_le_cote(p, direction):
    """Vecteur à droite d'une direction horizontale."""
    return Vector((direction.y, -direction.x, 0))


def simplifier(points, tolerance):
    """Douglas-Peucker sur une polyligne (garde les deux bouts)."""
    if len(points) < 3:
        return list(points)
    a, b = points[0], points[-1]
    ab = b - a
    lg = ab.length
    pire, k_pire = -1.0, 0
    for k in range(1, len(points) - 1):
        p = points[k]
        d = (p - a).length if lg < 1e-9 else abs(ab.x * (a.y - p.y) - ab.y * (a.x - p.x)) / lg
        if d > pire:
            pire, k_pire = d, k
    if pire <= tolerance:
        return [a, b]
    gauche = simplifier(points[:k_pire + 1], tolerance)
    return gauche[:-1] + simplifier(points[k_pire:], tolerance)


# ---------------------------------------------------------------------------
# Le plan : à qui appartient chaque endroit (un des 4 bassins ou le hall)
# ---------------------------------------------------------------------------
class Plan:
    """Chaque bassin entoure un morceau de la piste (portée en m) ; là où deux bassins se disputent la place, le mur
    passe à mi-chemin (« avance » : un bassin qui a besoin de plus de place pousse le mur). Les murs suivent les lignes
    où le propriétaire change (cases de 'pas' m, bords interpolés : ils sont lisses)."""

    def __init__(self, niv, pas):
        c, so, L = niv.c, niv.so, niv.c.longueur
        sections = {   # (début, fin, portée, avance)
            "baleine": [(niv.s_B1 - 10 - L, niv.s_A0 + 10, 24.0, 0.0)],
            "requins": [(niv.s_A0 + 12, so(58), 20.0, 9.0), (so(58), so(3) - 2, 20.0, 2.0)],
            "tortues": [(niv.s_A1 - 7, niv.s_B0 + 5, 24.0, 0.0)],
            "recif": [(niv.s_B0 + 9, niv.s_B1 - 12, 21.0, 2.0)],
        }
        self.arbres = {}
        xs, ys = [], []
        for nom, secs in sections.items():
            liste = []
            for a, b, portee, avance in secs:
                n = max(2, int(b - a) + 1)
                pts = [c.centre(a + (b - a) * k / (n - 1)) for k in range(n)]
                t = kdtree.KDTree(n)
                for k, p in enumerate(pts):
                    t.insert((p.x, p.y, 0), k)
                    xs += [p.x - portee, p.x + portee]
                    ys += [p.y - portee, p.y + portee]
                t.balance()
                liste.append((t, portee, avance))
            self.arbres[nom] = liste
        m = MARGE_HALL
        self.pas = pas
        self.x0, self.y0 = math.floor((min(xs) - m) / pas) * pas, math.floor((min(ys) - m) / pas) * pas
        self.nx, self.ny = int(math.ceil((max(xs) + m - self.x0) / pas)), int(math.ceil((max(ys) + m - self.y0) / pas))
        self.x1, self.y1 = self.x0 + self.nx * pas, self.y0 + self.ny * pas
        grille = [[self.score(self.x0 + i * pas, self.y0 + j * pas) for j in range(self.ny + 1)] for i in range(self.nx + 1)]
        self.champs = {nom: [[self.champ(nom, sc) for sc in col] for col in grille] for nom in ORDRE + [HALL]}
        info(f"plan : {self.x1 - self.x0:.0f} x {self.y1 - self.y0:.0f} m, cases de {pas} m")

    def score(self, x, y):
        res = {}
        for nom, liste in self.arbres.items():
            e = w = 1e9
            for t, portee, avance in liste:
                _co, _k, d = t.find((x, y, 0))
                e, w = min(e, d - portee), min(w, d - avance)
            res[nom] = (e, w)
        return res

    @staticmethod
    def champ(nom, sc):
        """Négatif dans la zone 'nom', positif dehors, 0 sur le mur."""
        if nom == HALL:
            return -min(e for e, _w in sc.values())
        e_r, w_r = sc[nom]
        g = e_r
        for autre, (e_t, w_t) in sc.items():
            if autre != nom:
                g = max(g, min(-e_t, w_r - w_t))
        return g

    def proprietaire(self, x, y):
        sc = self.score(x, y)
        dedans = [(w, nom) for nom, (e, w) in sc.items() if e <= 0]
        return min(dedans)[1] if dedans else HALL

    def profondeur(self, nom, x, y):
        """Distance (à peu près) jusqu'au mur le plus proche, positive dans la zone."""
        return -self.champ(nom, self.score(x, y))

    def cases(self, nom):
        """Morceaux de cases dans la zone (polygones convexes) et bords orientés (la zone à gauche)."""
        ch = self.champs[nom]
        x0, y0, p = self.x0, self.y0, self.pas
        morceaux, bords = [], []
        for i in range(self.nx):
            for j in range(self.ny):
                vals = [ch[i][j], ch[i + 1][j], ch[i + 1][j + 1], ch[i][j + 1]]
                if min(vals) > 0:
                    continue
                coins = [Vector((x0 + i * p, y0 + j * p, 0)), Vector((x0 + (i + 1) * p, y0 + j * p, 0)),
                         Vector((x0 + (i + 1) * p, y0 + (j + 1) * p, 0)), Vector((x0 + i * p, y0 + (j + 1) * p, 0))]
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


def bords_champ(val, nx, ny, x0, y0, pas):
    """Marching squares : bords orientés (la zone, val <= 0, à gauche) ; val[i][j] au coin (x0 + i pas, y0 + j pas)."""
    bords = []
    for i in range(nx):
        for j in range(ny):
            vals = [val[i][j], val[i + 1][j], val[i + 1][j + 1], val[i][j + 1]]
            if min(vals) > 0 or max(vals) <= 0:
                continue
            coins = [Vector((x0 + i * pas, y0 + j * pas, 0)), Vector((x0 + (i + 1) * pas, y0 + j * pas, 0)),
                     Vector((x0 + (i + 1) * pas, y0 + (j + 1) * pas, 0)), Vector((x0 + i * pas, y0 + (j + 1) * pas, 0))]
            pts, croise = [], []
            for k in range(4):
                a, b, va, vb = coins[k], coins[(k + 1) % 4], vals[k], vals[(k + 1) % 4]
                if va <= 0:
                    pts.append(a)
                    croise.append(False)
                if (va <= 0) != (vb <= 0):
                    pts.append(a.lerp(b, va / (va - vb)))
                    croise.append(True)
            q = len(pts)
            for k in range(q):
                if croise[k] and croise[(k + 1) % q] and (pts[(k + 1) % q] - pts[k]).length > 1e-4:
                    bords.append((pts[k], pts[(k + 1) % q]))
    return bords


def aire(poly):
    """Aire signée (positive si le polygone tourne dans le sens inverse des aiguilles d'une montre)."""
    return 0.5 * sum(a.x * b.y - b.x * a.y for a, b in zip(poly, poly[1:] + poly[:1]))


def dans_polygone(x, y, poly):
    dedans = False
    for a, b in zip(poly, poly[1:] + poly[:1]):
        if (a.y > y) != (b.y > y) and x < a.x + (y - a.y) * (b.x - a.x) / (b.y - a.y):
            dedans = not dedans
    return dedans


def chainer(bords):
    """Segments orientés -> polylignes (une par tour de mur)."""
    def cle(p):
        return (round(p.x, 3), round(p.y, 3))

    depart = {}
    for k, (a, _b) in enumerate(bords):
        depart.setdefault(cle(a), []).append(k)
    vu = [False] * len(bords)
    chaines = []
    for k0 in range(len(bords)):
        if vu[k0]:
            continue
        chaine, k = [bords[k0][0]], k0
        while k is not None and not vu[k]:
            vu[k] = True
            b = bords[k][1]
            chaine.append(b)
            suite = [q for q in depart.get(cle(b), []) if not vu[q]]
            k = suite[0] if suite else None
        chaines.append(chaine)
    return chaines


def decouper_convexe(poly, fenetre):
    """Garde la partie de 'poly' qui est dans le polygone convexe 'fenetre' (en x, y)."""
    sens = sum((b.x - a.x) * (b.y + a.y) for a, b in zip(fenetre, fenetre[1:] + fenetre[:1])) < 0   # vrai : anti-horaire
    for a, b in zip(fenetre, fenetre[1:] + fenetre[:1]):
        def dedans(p):
            v = (b.x - a.x) * (p.y - a.y) - (b.y - a.y) * (p.x - a.x)
            return v >= -1e-9 if sens else v <= 1e-9

        sortie = []
        for k, p in enumerate(poly):
            prec = poly[k - 1]
            if dedans(p):
                if not dedans(prec):
                    sortie.append(intersection(prec, p, a, b))
                sortie.append(p)
            elif dedans(prec):
                sortie.append(intersection(prec, p, a, b))
        poly = sortie
        if not poly:
            break
    return poly


def intersection(p, q, a, b):
    d1, d2 = q - p, b - a
    den = d1.x * d2.y - d1.y * d2.x
    if abs(den) < 1e-12:
        return p.copy()
    t = ((a.x - p.x) * d2.y - (a.y - p.y) * d2.x) / den
    return p + d1 * t


class Cylindre:
    """Volume d'un tunnel (pour percer les murs et éloigner le décor)."""

    def __init__(self, c, debut, fin, rayon, pas=0.5):
        n = max(2, int((fin - debut) / pas) + 1)
        self.s = [debut + (fin - debut) * k / (n - 1) for k in range(n)]
        self.axes = [axe(c, s) for s in self.s]
        self.tangentes = [c.tangente(s) for s in self.s]
        self.rayon = rayon
        self.arbre = kdtree.KDTree(n)
        for i, p in enumerate(self.axes):
            self.arbre.insert(p, i)
        self.arbre.balance()

    def dedans(self, p, marge=0.0):
        p = Vector(p)
        _co, i, d = self.arbre.find(p)
        if d > self.rayon + marge + 3:
            return False
        a, t = self.axes[i], self.tangentes[i]
        le_long = (p - a).dot(t)
        if (i == 0 and le_long < -0.3) or (i == len(self.axes) - 1 and le_long > 0.3):
            return False
        return ((p - a) - t * le_long).length < self.rayon + marge

    def hors(self, p, rayon, loin):
        """Champ continu pour couper une face au ras du tube : > 0 dehors, < 0 dans le volume (à moins de « rayon » de l'axe
        et entre les plans des deux bouches) ; loin + 1 si c'est plus loin que « loin »."""
        p = Vector(p)
        _co, i, d = self.arbre.find(p)
        if d > rayon + loin + 2:
            return loin + 1
        a, t = self.axes[i], self.tangentes[i]
        valeur = ((p - a) - t * (p - a).dot(t)).length - rayon
        if i <= 4:
            valeur = max(valeur, -(p - self.axes[0]).dot(self.tangentes[0]))
        if i >= len(self.axes) - 5:
            valeur = max(valeur, (p - self.axes[-1]).dot(self.tangentes[-1]))
        return valeur


def garder_positif(poly, vals):
    """Partie d'un polygone convexe où le champ (donné à chaque sommet, linéaire le long des côtés) est positif. Si le champ
    change de signe plus de deux fois sur le tour (coin entre le tube et le plan de sa bouche), on ne coupe pas en ligne
    droite : le morceau est trop petit pour que ça se voie, on le garde ou on l'enlève d'après la moyenne."""
    changements = sum((v >= 0) != (w >= 0) for v, w in zip(vals, vals[1:] + vals[:1]))
    if changements > 2:
        return poly if sum(vals) > 0 else []
    sortie = []
    for k, (p, v) in enumerate(zip(poly, vals)):
        q, w = poly[k - 1], vals[k - 1]
        if (v >= 0) != (w >= 0):
            t = w / (w - v)
            if 1e-3 < t < 1 - 1e-3:
                sortie.append(q.lerp(p, t))
        if v >= 0:
            sortie.append(p)
    return nettoyer(sortie)


def nettoyer(poly):
    """Retire les sommets confondus (à moins d'1 cm) : l'export les soude, et Unity jette alors toute la face, qu'il croit
    croisée (« self-intersecting » : avant le 2026-12-18, il manquait ainsi des morceaux à l'eau des bassins)."""
    propre = []
    for p in poly:
        if not propre or (p - propre[-1]).length > 0.01:
            propre.append(p)
    while len(propre) > 2 and (propre[0] - propre[-1]).length <= 0.01:
        propre.pop()
    if len(propre) < 3 or abs(aire(propre)) < 1e-3:
        return []
    return propre


class Tunnel:
    def __init__(self, nom, debut, fin, cotes, tapis, bouche):
        self.nom, self.debut, self.fin = nom, debut, fin
        self.cotes, self.tapis, self.bouche = cotes, tapis, bouche


# ---------------------------------------------------------------------------
# Les animaux (chacun dans son objet : le jeu les fait onduler)
# ---------------------------------------------------------------------------
class MatiereParDefaut:
    """Matière des matériaux faits par les fonctions de decor.py et niveau_lagon.py dans ce bloc (« with »)."""

    def __init__(self, nom):
        self.nom = nom

    def __enter__(self):
        self.avant, D.MATIERE_DEFAUT = D.MATIERE_DEFAUT, self.nom

    def __exit__(self, *_):
        D.MATIERE_DEFAUT = self.avant


def eclaircir(hexa, f):
    r, g, b = (int(hexa[k:k + 2], 16) for k in (0, 2, 4))
    return "%02X%02X%02X" % tuple(int(v + (255 - v) * f) for v in (r, g, b))


def banc_simple(lot, centre, direction, nombre, couleur, hasard, taille=1.0):
    """Banc de petits poissons très légers (42 triangles chacun, au lieu de 225 avec decor.banc_de_poissons) : corps en
    fuseau à 6 côtés, dos de la couleur, ventre clair, queue en V, deux yeux sombres."""
    d = Vector(direction).normalized()
    rot0 = Vector((1, 0, 0)).rotation_difference(d)
    dos, ventre = D.mat(couleur, 0.35, 0.5, matiere="plastique"), D.mat(eclaircir(couleur, 0.6), 0.35, 0.5, matiere="plastique")
    oeil = D.mat("12082E", 0.3, 0.2, matiere="plastique")
    sections = [(0.25, 0.16, 0.22), (-0.05, 0.14, 0.21), (-0.3, 0.06, 0.1)]   # (x, demi-largeur, demi-hauteur)
    for _ in range(nombre):
        p = Vector(centre) + Vector((hasard.uniform(-4, 4), hasard.uniform(-4, 4), hasard.uniform(-1.5, 1.5)))
        s = taille * hasard.uniform(0.8, 1.2) * 1.25
        rot = rot0 @ Quaternion((0, 0, 1), hasard.uniform(-0.15, 0.15))

        def ici(x, y, z):
            return p + rot @ Vector((x, y, z)) * s

        rangs = [[ici(x, w * math.sin(2 * math.pi * j / 6), -hh * math.cos(2 * math.pi * j / 6)) for j in range(6)] for x, w, hh in sections]
        nez, bout = ici(0.5, 0, -0.02), ici(-0.42, 0, 0)
        for j in range(6):
            m = ventre if j in (0, 1, 5) else dos
            k = (j + 1) % 6
            axe_p = ici(0.05, 0, 0)
            for pts in ([nez, rangs[0][k], rangs[0][j]], [rangs[0][j], rangs[0][k], rangs[1][k], rangs[1][j]],
                        [rangs[1][j], rangs[1][k], rangs[2][k], rangs[2][j]], [rangs[2][j], rangs[2][k], bout]):
                c_f = E.centre_face(pts)
                E.face_vers(lot, m, pts, c_f - axe_p + (c_f - axe_p).project(rot @ Vector((1, 0, 0))) * -0.9)
        q, haut, bas = ici(-0.36, 0, 0), ici(-0.64, 0, 0.24), ici(-0.64, 0, -0.24)
        lot.face(dos, [q, haut, bas])
        lot.face(dos, [q, bas, haut])
        for cote in (-1, 1):
            o = ici(0.27, cote * 0.135, 0.07)
            e = rot @ Vector((0, cote, 0))
            a, b = rot @ Vector((0.05, 0, 0)) * s, rot @ Vector((0, 0, 0.05)) * s
            pts = [o + a + e * 0.01, o + b, o - a, o - b]
            E.face_vers(lot, oeil, pts, e)


def objet_nageur(lot, centre, nom):
    """Termine un lot dont l'origine est au centre de l'animal (il pivote autour dans le jeu)."""
    o = lot.fin()
    o.data.transform(Matrix.Translation(-Vector(centre)))
    o.location = centre
    o.name = nom
    o["perso"] = "nageur"
    return o


def baleine(centre, longueur, cap, tangage=0.0, nom="Baleine"):
    """Baleine à bosse cartoon (façon Fall Guys) : corps d'une seule pièce (des sections les unes derrière les autres),
    dos bleu, ventre blanc à sillons, gros yeux brillants, grand sourire, joues roses, évent, longues nageoires, queue
    à deux lobes. Avant = +X local. Refaite le 2026-12-11 (avant : des sphères empilées)."""
    lot = D.Lot(nom, [])
    rot = Quaternion((0, 0, 1), cap) @ Quaternion((0, 1, 0), -tangage)
    c = Vector(centre)
    L = longueur
    plein = max(1.0, 1.0 / max(D.QUALITE, 0.25))   # la baleine se voit de près : pas de segments en moins à l'export

    def ici(x, y, z):
        return c + rot @ (Vector((x, y, z)) * L)

    def seg(n):
        return int(round(n * plein))

    bleu, dos = D.mat("3F7BE3", 0.3, 0.6, matiere="plastique"), D.mat("2E5FC4", 0.3, 0.6, matiere="plastique")
    blanc, sillon = D.mat("EEF6FF", 0.35, 0.5, matiere="plastique"), D.mat("C2DBF5", 0.35, 0.5, matiere="plastique")
    nageoire = D.mat("3570D8", 0.3, 0.6, matiere="plastique")

    def section(u):
        """Demi-largeur, demi-hauteur dessus, dessous et hauteur du centre (en fraction de L) ; u = 0 au bout de la
        queue, 1 au bout du nez."""
        R, u0 = 0.17, 0.6   # grosse tête ronde devant, queue longue et fine
        if u >= u0:
            r = R * max(0.0, 1 - ((u - u0) / (1 - u0)) ** 2.2) ** 0.5
            gorge = 1.0 + 0.14 * math.sin(math.pi * (u - u0) / (1 - u0))
        else:
            t = u / u0
            r = 0.02 + (R - 0.02) * (t * t * (3 - 2 * t)) ** 1.25
            gorge = 1.0
        return r * 1.05, r * 0.85, r * 1.05 * gorge, 0.025 * max(0.0, 1 - u / u0)

    def surface(u, a, gonfle=1.0):
        """Point de la peau à 'u' le long du corps, à l'angle 'a' (radians) depuis le dessous, en tournant vers la gauche."""
        w, ht, hb, zc = section(u)
        s, co = math.sin(a), math.cos(a)
        y = w * math.copysign(abs(s) ** 0.9, s)
        z = zc - (hb if co > 0 else ht) * math.copysign(abs(co) ** 0.9, co)
        return ici(u - 0.48, y * gonfle, zc + (z - zc) * gonfle)

    def dehors(u, a):
        return (surface(u, a, 1.05) - surface(u, a, 1.0)).normalized()

    # le corps
    us = [k / 22 for k in range(22)] + [0.965, 0.985, 0.996]
    nv = 24
    angles = [2 * math.pi * j / nv for j in range(nv)]
    rangs = [[surface(u, a) for a in angles] for u in us]
    for i in range(len(us) - 1):
        for j in range(nv):
            um, am = (us[i] + us[i + 1]) / 2, angles[j] + math.pi / nv
            co = math.cos(am)
            if co > 0.35 and 0.3 < um < 0.98:
                m = sillon if (um > 0.6 and co > 0.6 and j % 2 == 0) else blanc
            elif co < -0.85:
                m = dos
            else:
                m = bleu
            quad = [rangs[i][j], rangs[i][(j + 1) % nv], rangs[i + 1][(j + 1) % nv], rangs[i + 1][j]]
            E.face_vers(lot, m, quad, E.centre_face(quad) - ici(um - 0.48, 0, section(um)[3]))
    nez, bout = ici(0.52, 0, 0), ici(-0.49, 0, 0.02)
    for j in range(nv):
        E.face_vers(lot, blanc if math.cos(angles[j] + math.pi / nv) > 0.35 else bleu, [rangs[-1][j], rangs[-1][(j + 1) % nv], nez],
                    nez - ici(0.4, 0, 0))
        E.face_vers(lot, bleu, [rangs[0][j], rangs[0][(j + 1) % nv], bout], bout - ici(-0.4, 0, 0))
    # le sourire : de sous le nez jusqu'au coin de la bouche, qui remonte
    trait = D.mat("1A0B4C", 0.4, 0.2, matiere="plastique")
    for cote in (-1, 1):
        pts = []
        for k in range(10):
            t = k / 9
            u = 0.99 - 0.24 * t
            a = math.radians(48 + 36 * t + 30 * max(0.0, t - 0.7) / 0.3)
            pts.append(surface(u, cote * a) + dehors(u, cote * a) * (L * 0.004))
        tube(lot, trait, pts, L * 0.009, 8)
    # les yeux : gros, brillants, un reflet blanc
    oeil_b, pupille, reflet = D.mat("FFFFFF", 0.15, 0.5, matiere="plastique"), D.mat("12082E", 0.2, 0.3, matiere="plastique"), \
        D.mat("FFFFFF", 0.1, 0.0, emission=1.2, matiere="plastique")
    joue = D.mat("FF8FB8", 0.45, 0.2, matiere="plastique")
    for cote in (-1, 1):
        u, a = 0.8, cote * math.radians(104)
        n = dehors(u, a)
        r_oeil = L * 0.058
        o = surface(u, a) + n * (r_oeil * 0.45)
        lot.sphere(oeil_b, o, r_oeil, segments=seg(20), anneaux=seg(10))
        vers = (n + rot @ Vector((0.35, 0, 0.05))).normalized()
        lot.sphere(pupille, o + vers * (r_oeil * 0.62), r_oeil * 0.55, segments=seg(16), anneaux=seg(8))
        lot.sphere(reflet, o + (vers + rot @ Vector((0.15, 0, 0.45))).normalized() * (r_oeil * 1.02), r_oeil * 0.17,
                   segments=seg(8), anneaux=seg(4))
        nj = dehors(0.73, cote * math.radians(84))
        lot.sphere(joue, surface(0.73, cote * math.radians(84)) + nj * (L * 0.006), L * 0.045, echelle=(1, 1, 0.28),
                   rotation=Vector((0, 0, 1)).rotation_difference(nj), segments=seg(16), anneaux=seg(6))
    # l'évent, la petite bosse du dos
    lot.sphere(D.mat("1C3F8F", 0.5, 0.2, matiere="plastique"), surface(0.8, math.pi, 1.0), L * 0.022, echelle=(1.6, 1.0, 0.35),
               rotation=rot, segments=seg(10), anneaux=seg(5))
    lot.sphere(dos, surface(0.3, math.pi, 0.85), L * 0.05, echelle=(1.5, 0.35, 0.9), rotation=rot @ Quaternion((0, 1, 0), 0.35),
               segments=seg(12), anneaux=seg(6))
    # longues nageoires (baleine à bosse), le dessous clair
    for cote in (-1, 1):
        racine = surface(0.66, cote * math.radians(62), 0.8)
        r_rot = rot @ Quaternion((0, 0, 1), cote * 0.6) @ Quaternion((1, 0, 0), -cote * 0.6)
        centre_n = racine + r_rot @ Vector((0, cote * L * 0.16, 0))
        lot.sphere(nageoire, centre_n, L * 0.18, echelle=(0.32, 1.0, 0.075), rotation=r_rot, segments=seg(14), anneaux=seg(7))
        lot.sphere(blanc, centre_n + r_rot @ Vector((0, cote * L * 0.12, -L * 0.004)), L * 0.055, echelle=(0.75, 1.0, 0.22),
                   rotation=r_rot, segments=seg(10), anneaux=seg(5))
    # la queue : deux lobes balayés vers l'arrière
    for cote in (-1, 1):
        lot.sphere(dos, ici(-0.54, cote * 0.09, 0.025), L * 0.12, echelle=(0.45, 1.0, 0.08),
                   rotation=rot @ Quaternion((0, 0, 1), cote * 0.6), segments=seg(14), anneaux=seg(6))
    o = objet_nageur(lot, c, nom)
    souder_lisse(o)
    return o


def tube(lot, m, pts, rayon, n):
    """Tube continu le long d'une polyligne (bouts arrondis par un cône court). rayon : un nombre ou un par point."""
    rayons = list(rayon) if isinstance(rayon, (list, tuple)) else [rayon] * len(pts)
    rayon = rayons[-1]
    rangs = []
    a = None
    for k, p in enumerate(pts):
        t = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
        a = t.orthogonal().normalized() if a is None else (a - t * a.dot(t)).normalized()   # repère transporté : pas de torsion
        b = t.cross(a)
        rangs.append([p + (a * math.cos(2 * math.pi * j / n) + b * math.sin(2 * math.pi * j / n)) * rayons[k] for j in range(n)])
    for k in range(len(pts) - 1):
        for j in range(n):
            quad = [rangs[k][j], rangs[k + 1][j], rangs[k + 1][(j + 1) % n], rangs[k][(j + 1) % n]]
            E.face_vers(lot, m, quad, E.centre_face(quad) - (pts[k] + pts[k + 1]) / 2)
    for k, vers in ((0, pts[0] - pts[1]), (len(pts) - 1, pts[-1] - pts[-2])):
        bout = pts[k] + vers.normalized() * rayons[k]
        for j in range(n):
            E.face_vers(lot, m, [rangs[k][j], rangs[k][(j + 1) % n], bout], vers)


def algue_legere(lot, base, hauteur, h, m_tige, m_feuille):
    """Grande algue (laminaire) légère : une tige continue à 5 côtés et des feuilles plates à deux faces (~100 triangles,
    au lieu de ~700 avec decor.algue)."""
    phase, ampleur = h.uniform(0, 6.3), h.uniform(0.4, 1.0)
    direction = Vector((math.cos(phase), math.sin(phase), 0))
    n = 7
    pts = [Vector(base) + Vector((0, 0, -0.3)) + direction * ampleur * math.sin(1.7 * k / n * math.pi + phase) * (k / n)
           + Vector((0, 0, hauteur * k / n)) for k in range(n + 1)]
    tube(lot, m_tige, pts, [0.3 * (1 - k / n) + 0.08 for k in range(n + 1)], 5)
    for k in range(1, n):
        cote = 1 if k % 2 else -1
        perp = Vector((-direction.y, direction.x, 0)) * cote
        a = pts[k] + perp * 0.15
        bout = pts[k] + perp * 2.6 + Vector((0, 0, 1.3)) * (1 - 0.5 * k / n)
        milieu = (a + bout) / 2
        large = perp.cross(bout - a).normalized() * 0.65
        feuille = [a, milieu + large, bout, milieu - large]
        normale = (bout - a).cross(large)
        E.face_vers(lot, m_feuille, feuille, normale)
        E.face_vers(lot, m_feuille, feuille, -normale)


def anemone_legere(lot, centre, taille, couleur, bout, h):
    """Anémone aux bouts lumineux, légère (~200 triangles au lieu de ~660)."""
    c = Vector(centre)
    m, m_bout = D.mat(couleur, 0.4, 0.4), D.mat(bout, 0.2, 0.2, emission=4.0)
    lot.sphere(m, c, taille * 0.5, echelle=(1, 1, 0.6), segments=10, anneaux=5)
    for k in range(9):
        a = 2 * math.pi * k / 9 + h.uniform(-0.15, 0.15)
        pied = c + Vector((math.cos(a) * taille * 0.3, math.sin(a) * taille * 0.3, taille * 0.2))
        pointe = pied + Vector((math.cos(a) * 0.5, math.sin(a) * 0.5, 1.0)).normalized() * taille * h.uniform(0.8, 1.3)
        coude = pied.lerp(pointe, 0.72)
        lot.cone(m, pied, coude, taille * 0.09, taille * 0.065, segments=4)
        lot.cone(m_bout, coude, pointe + (pointe - pied).normalized() * taille * 0.05, taille * 0.065, taille * 0.02, segments=4)


def corail_branchu_leger(lot, centre, hauteur, couleur, h):
    """Corail branchu léger : 3 étages de branches au lieu de 4, une boule au bout des branches seulement."""
    m = D.mat(couleur, rugosite=0.45, vernis=0.35)

    def branche(a, direction, longueur, rayon, profondeur):
        b = a + direction * longueur
        lot.cone(m, a, b, rayon, rayon * 0.78, segments=6)
        if profondeur == 0:
            lot.sphere(m, b, rayon * 1.05, segments=6, anneaux=4)
            return
        lot.sphere(m, b, rayon * 0.8, segments=6, anneaux=3)
        for _ in range(h.choice((2, 3, 3))):
            nouvelle = (direction + Vector((h.uniform(-0.9, 0.9), h.uniform(-0.9, 0.9), h.uniform(0.2, 0.7)))).normalized()
            branche(b, nouvelle, longueur * h.uniform(0.66, 0.85), rayon * 0.72, profondeur - 1)

    branche(Vector(centre) - Vector((0, 0, 0.3)), Vector((h.uniform(-0.15, 0.15), h.uniform(-0.15, 0.15), 1)).normalized(),
            hauteur * 0.4, hauteur * 0.08, 2)


def souder_lisse(o):
    """Soude les sommets confondus et lisse (les faces posées une à une ne partagent pas leurs sommets)."""
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(o.data)
    bm.free()


def requin(centre, longueur, cap, tangage=0.0, roulis=0.0, nom="Requin"):
    """Requin cartoon : gris-bleu, ventre blanc, grand sourire plein de dents, aileron. Avant = +X local."""
    lot = D.Lot(nom, [])
    rot = Quaternion((0, 0, 1), cap) @ Quaternion((0, 1, 0), -tangage) @ Quaternion((1, 0, 0), roulis)
    c = Vector(centre)
    L = longueur

    def ici(x, y, z):
        return c + rot @ (Vector((x, y, z)) * L)

    gris, gris2, blanc = D.mat("7E8C99", 0.35, 0.6, matiere="plastique"), D.mat("6A7886", 0.35, 0.6, matiere="plastique"), \
        D.mat("F4F7FF", 0.35, 0.5, matiere="plastique")
    lot.sphere(gris, ici(0.05, 0, 0), L * 0.3, echelle=(1.0, 0.42, 0.42), rotation=rot, segments=32, anneaux=16)
    lot.sphere(blanc, ici(0.08, 0, -0.05), L * 0.27, echelle=(1.0, 0.38, 0.28), rotation=rot, segments=28, anneaux=12)
    lot.cone(gris, ici(-0.22, 0, 0.0), ici(-0.42, 0, 0.02), L * 0.09, L * 0.035, segments=18)
    # queue en croissant (lobe du haut plus grand)
    lot.sphere(gris2, ici(-0.48, 0, 0.1), L * 0.14, echelle=(0.35, 0.08, 1.0), rotation=rot @ Quaternion((0, 1, 0), -0.5),
               segments=16, anneaux=8)
    lot.sphere(gris2, ici(-0.46, 0, -0.06), L * 0.08, echelle=(0.4, 0.08, 1.0), rotation=rot @ Quaternion((0, 1, 0), 0.6),
               segments=14, anneaux=6)
    # aileron dorsal et nageoires
    lot.cone(gris2, ici(0.02, 0, 0.1), ici(-0.06, 0, 0.3), L * 0.08, L * 0.008, segments=4)
    for cote in (-1, 1):
        lot.sphere(gris2, ici(0.06, cote * 0.14, -0.07), L * 0.13, echelle=(0.5, 1.0, 0.07),
                   rotation=rot @ Quaternion((0, 0, 1), -cote * 0.55) @ Quaternion((1, 0, 0), cote * 0.35), segments=16, anneaux=6)
        oeil = ici(0.24, cote * 0.08, 0.05)
        lot.sphere(D.mat("FFFFFF", 0.2, 0.6, matiere="plastique"), oeil, L * 0.04, segments=14, anneaux=8)
        lot.sphere(D.mat("12082E", 0.3, 0.0, matiere="plastique"), oeil + rot @ Vector((0.018, cote * 0.016, 0)) * L, L * 0.022, segments=10, anneaux=6)
        for k in range(3):   # ouïes
            lot.sphere(gris2, ici(0.13 - k * 0.03, cote * 0.115, 0.0), L * 0.045, echelle=(0.12, 0.2, 1.0), rotation=rot,
                       segments=10, anneaux=6)
    # grand sourire : la bouche sombre et une rangée de dents
    lot.sphere(D.mat("8C1E3C", 0.5, 0.1, matiere="plastique"), ici(0.28, 0, -0.06), L * 0.07, echelle=(0.45, 1.25, 0.32), rotation=rot,
               segments=20, anneaux=8)
    dent = D.mat("FFFFFF", 0.2, 0.5, matiere="plastique")
    for k in range(9):
        a = -1.0 + 2.0 * k / 8
        base = ici(0.3 + 0.012 * math.cos(a * 1.5), a * 0.075, -0.045)
        lot.cone(dent, base, base + rot @ Vector((0, 0, -0.03)) * L, L * 0.011, L * 0.001, segments=5)
    return objet_nageur(lot, c, nom)


def raie(lot, centre, envergure, cap):
    """Raie : losange plat bombé, deux yeux sur le dessus, longue queue fine."""
    rot = Quaternion((0, 0, 1), cap)
    c = Vector(centre)
    e = envergure
    dos, ventre = D.mat("6A5E96", 0.4, 0.4, matiere="plastique"), D.mat("F4F0FF", 0.4, 0.3, matiere="plastique")
    lot.sphere(dos, c, e * 0.5, echelle=(0.62, 1.0, 0.09), rotation=rot @ Quaternion((0, 0, 1), 0.0), segments=4, anneaux=8)
    lot.sphere(ventre, c - Vector((0, 0, e * 0.02)), e * 0.47, echelle=(0.6, 1.0, 0.06), rotation=rot, segments=4, anneaux=6)
    for cote in (-1, 1):
        oeil = c + rot @ Vector((e * 0.17, cote * e * 0.06, e * 0.045))
        lot.sphere(D.mat("FFFFFF", 0.2, 0.6, matiere="plastique"), oeil, e * 0.035, segments=10, anneaux=6)
        lot.sphere(D.mat("12082E", 0.3, 0.0, matiere="plastique"), oeil + Vector((0, 0, e * 0.02)), e * 0.018, segments=8, anneaux=4)
    lot.cone(dos, c - rot @ Vector((e * 0.28, 0, 0)), c - rot @ Vector((e * 0.95, 0, -e * 0.02)), e * 0.03, e * 0.006, segments=6)


def meduse(lot, centre, taille, couleur):
    """Méduse lumineuse : cloche et tentacules."""
    c = Vector(centre)
    m, m2 = D.mat(couleur, 0.2, 0.3, emission=2.0, matiere="plastique"), D.mat("FFFFFF", 0.2, 0.3, emission=1.0, matiere="plastique")
    lot.sphere(m, c, taille, echelle=(1, 1, 0.7), segments=16, anneaux=8)
    for k in range(6):
        a = 2 * math.pi * k / 6
        p = c + Vector((math.cos(a), math.sin(a), 0)) * taille * 0.6
        lot.cone(m2, p, p + Vector((math.cos(a) * 0.3, math.sin(a) * 0.3, -2.4)) * taille, taille * 0.07, taille * 0.02, segments=5)


# ---------------------------------------------------------------------------
# Le niveau
# ---------------------------------------------------------------------------
class Niveau:
    def __init__(self, hasard):
        self.hasard = hasard
        c = self.c = E.Trace(controles(), largeur=LARGEUR)
        n_px = len(TRACE_PX)
        self.so = lambda k: c.s_points[(k - DEPART) % n_px]
        so, L = self.so, c.longueur
        self.s_A0, self.s_A1 = so(54) - 2, so(4)          # tunnel des requins
        self.s_B0, self.s_B1 = so(17) + 2, so(24) + 8      # tunnel du récif
        # le mur baleine / requins coupe l'entrée du tunnel des requins en biais (le bassin des requins le pousse) :
        # le tunnel commence 6 m plus tôt pour que tout le mur soit traversé par le tube (sinon il bouche le bas de l'entrée)
        self.tunnels = [Tunnel("Tunnel des requins", self.s_A0 - 6, self.s_A1, ("34506B", "2E4860"), ("2A3242", "252C3B"), LED),
                        Tunnel("Tunnel du recif", self.s_B0, self.s_B1, ("3B5A6E", "345166"), ("2C3240", "272D3A"), "5FE0D0")]
        self.zones = [("baleine", 0.0), ("requins", self.s_A0), ("tortues", self.s_A1), ("recif", self.s_B0), ("baleine", self.s_B1)]
        c.zones = self.zones
        self.cylindres = [Cylindre(c, t.debut, t.fin, R_OUT) for t in self.tunnels]
        info(f"CIRCUIT {L:.0f} m ; requins {self.s_A0:.0f} -> {self.s_A1:.0f} ; recif {self.s_B0:.0f} -> {self.s_B1:.0f}")
        info("points de la photo :", " ".join(f"{k}:{so(k):.0f}/{c.centre(so(k)).z:.1f}" for k in range(n_px)))

    # --- où est-on ? ---------------------------------------------------------------------
    def dans(self, s, debut, fin):
        s %= self.c.longueur
        return debut <= s < fin

    def milieu(self, s):
        """0 : bassin de la baleine, 1 : tunnel des requins, 2 : lagon des tortues, 3 : tunnel du récif."""
        if self.dans(s, self.s_A0, self.s_A1):
            return 1
        if self.dans(s, self.s_A1, self.s_B0):
            return 2
        if self.dans(s, self.s_B0, self.s_B1):
            return 3
        return 0

    def surface(self, s):
        return (BASSINS["baleine"]["eau"], SURFACE_TUNNEL, BASSINS["tortues"]["eau"], SURFACE_TUNNEL)[self.milieu(s)]

    def dans_tunnel(self, p, marge=0.0):
        return any(cy.dedans(p, marge) for cy in self.cylindres)

    def verifier(self):
        c, L = self.c, self.c.longueur
        rayons = sorted((c.rayon_virage(s), s) for s in range(0, int(L), 2))
        info("virages les plus serres :", ", ".join(f"{r:.1f} m a {s}" for r, s in rayons[:6]))
        pire_cote, pire_tube = (1e9, 0, 0, 0), (1e9, 0, 0)
        for i in range(0, c.n, 2):
            p = c.points[i]
            for _co, j, d in c.arbre.find_range((p.x, p.y, 0), 2 * R_OUT + 14):
                ds = abs(i - j) * c.pas
                if min(ds, L - ds) < 70:
                    continue
                q = c.points[j]
                si, sj = i * c.pas, j * c.pas
                if self.milieu(si) in (1, 3) and self.milieu(sj) in (1, 3):
                    d3 = (axe(c, si) - axe(c, sj)).length
                    if d3 < pire_tube[0]:
                        pire_tube = (d3, si, sj)
                elif abs(q.z - p.z) < 14 and d < pire_cote[0]:
                    pire_cote = (d, abs(q.z - p.z), si, sj)
        info(f"pistes voisines au meme niveau : {pire_cote[0]:.1f} m (dz {pire_cote[1]:.1f}) a s = {pire_cote[2]:.0f} / {pire_cote[3]:.0f}")
        info(f"tunnel contre tunnel (axes) : {pire_tube[0]:.1f} m a s = {pire_tube[1]:.0f} / {pire_tube[2]:.0f} (il faut > {2 * R_OUT + 1:.0f})")

    # --- sol des bassins ------------------------------------------------------------------
    def preparer_sol(self):
        c, L = self.c, self.c.longueur
        self.lits = {}
        for nom, (a, b) in {"baleine": (self.s_B1 - L, self.s_A0), "tortues": (self.s_A1, self.s_B0)}.items():
            n = int(b - a) + 1
            pts = [c.centre(a + (b - a) * k / (n - 1)) for k in range(n)]
            t = kdtree.KDTree(n)
            for k, p in enumerate(pts):
                t.insert((p.x, p.y, 0), k)
            t.balance()
            self.lits[nom] = (t, pts)
        self.axes, self.axes_s = [], []
        for tu in self.tunnels:
            s = tu.debut
            while s < tu.fin + 0.5:
                q = min(s, tu.fin)
                tg = c.tangente(q)
                self.axes.append(axe(c, q))
                self.axes_s.append((q, tu.debut, tu.fin, Vector((tg.x, tg.y, 0)).normalized()))
                s += 1.0
        self.arbre_axes = kdtree.KDTree(len(self.axes))
        for k, p in enumerate(self.axes):
            self.arbre_axes.insert((p.x, p.y, 0), k)
        self.arbre_axes.balance()

    def hauteur(self, nom, x, y):
        if nom == HALL:
            return SOL_HALL
        fond = BASSINS[nom]["fond"]
        dunes = 0.8 * noise.noise(Vector((x * 0.045, y * 0.045, 1.7))) + 0.35 * noise.noise(Vector((x * 0.14, y * 0.14, 4.2)))
        z = fond + 0.6 + dunes
        lit = self.lits.get(nom)
        if lit:
            t, pts = lit
            haut, dmin, hmin = -1e9, 1e9, 0.0
            for _co, k, d in t.find_range((x, y, 0), LIT + 14.0 / PENTE):
                h = pts[k].z
                if d < dmin:
                    dmin, hmin = d, h
                haut = max(haut, h - max(0.0, d - LIT) * PENTE)
            if dmin <= LIT:
                z = hmin
            elif haut > -1e8:
                f = NL.lisse((dmin - LIT) / 8.0)
                z = max(fond + (0.6 + dunes) * f, haut)
                if z > fond + 1.5:   # talus de rochers bosselés
                    z += (1.2 * noise.noise(Vector((x * 0.11, y * 0.11, z * 0.08 + 9.1))) + 0.5) * min(1.0, (z - fond - 1.5) / 4.0)
        # sous un tunnel, le sable épouse le tube (0,5 m en dessous) et le rejoint au niveau de la piste sur les côtés :
        # pas de tranchée, donc pas de recoin sous le flanc du tube où un coureur pourrait se coincer
        # Seulement entre les deux bouches : devant une bouche, le sable reste au niveau du plancher du tunnel.
        # Pas les tubes qui passent tout entiers sous le sable d'ici : ils sont dans le bassin d'en dessous (avant le
        # 2026-12-17, le tunnel du récif et le bas de la spirale des requins, 10 à 20 m plus bas, creusaient un trou de
        # 2 à 11 m dans le lagon, juste à la sortie du tunnel des requins).
        rc = R_OUT + 0.5
        z_ici = z
        for _co, k, dh in self.arbre_axes.find_range((x, y, 0), R_OUT + 20.0):
            a = self.axes[k]
            if a.z + rc < z_ici - 0.5:
                continue
            s_k, s_debut, s_fin, th = self.axes_s[k]
            le_long = s_k + (x - a.x) * th.x + (y - a.y) * th.y
            if le_long < s_debut or le_long > s_fin:
                continue
            plafond = a.z - DECAL + max(0.0, dh - rc) * 1.1
            if dh < rc:
                creux = a.z - math.sqrt(rc * rc - dh * dh)
                if min(le_long - s_debut, s_fin - le_long) < BOUCHE_PLEINE:
                    creux = a.z - DECAL - 0.15   # près des bouches : juste sous le plancher (sinon un creux devant)
                plafond = min(plafond, creux)
            z = min(z, plafond)
        return max(z, SOL_HALL - 5.0)

    def z(self, x, y):
        return self.hauteur(self.plan.proprietaire(x, y), x, y)

    def sols(self):
        """Sol des bassins (sable, rochers) et carrelage du hall."""
        pl = self.plan
        terrain = D.Lot("Terrain", [])
        sable = {nom: [D.mat(x, 0.85, 0.0, matiere="sable") for x in SABLE] for nom in ORDRE}
        sable["tortues"] = [D.mat(x, 0.85, 0.0, matiere="sable") for x in SABLE_LAGON]
        sable["requins"] = [D.mat(x, 0.85, 0.0, matiere="sable") for x in SABLE_REQUINS]
        roche = [D.mat(x, 0.9, 0.0, matiere="roche") for x in ROCHE]
        self.morceaux = {}
        for nom in ORDRE:
            morceaux, bords = pl.cases(nom)
            self.morceaux[nom] = (morceaux, bords)
            fond = BASSINS[nom]["fond"]
            for k, pts in enumerate(morceaux):
                q = [Vector((p.x, p.y, self.hauteur(nom, p.x, p.y))) for p in pts]
                zc = sum(p.z for p in q) / len(q)
                raide = max(p.z for p in q) - min(p.z for p in q) > pl.pas * 0.7
                mc = sum(q, Vector()) / len(q)
                if (zc > fond + 2.2 or raide) and zc > fond + 0.4 and not self.sur_le_lit(nom, q):
                    m = roche[int((noise.noise(Vector((mc.x * 0.12, mc.y * 0.12, 3.3))) + 1) * 2.5) % len(roche)]
                else:
                    tache = noise.noise(Vector((mc.x * 0.06, mc.y * 0.06, 7.7)))
                    m = sable[nom][0 if tache < -0.15 else 1 if tache < 0.2 else 2]
                E.face_vers(terrain, m, q, (0, 0, 1))
            info("sol", nom, len(morceaux), "cases")
        self.terrain = terrain.fin(lisse=False)
        hall = D.Lot("Sol du hall", [])
        dalles = [D.mat(x, 0.15, 0.8, matiere="pierre") for x in DALLES]
        morceaux, bords = pl.cases(HALL)
        self.morceaux[HALL] = (morceaux, bords)
        for pts in morceaux:
            m = sum(pts, Vector()) / len(pts)
            E.face_vers(hall, dalles[(int(math.floor(m.x / 6)) + int(math.floor(m.y / 6))) % 2],
                        [Vector((p.x, p.y, SOL_HALL)) for p in pts], (0, 0, 1))
        hall.fin(lisse=False)

    def sur_le_lit(self, nom, q):
        lit = self.lits.get(nom)
        if not lit:
            return False
        m = sum(q, Vector()) / len(q)
        _co, _k, d = lit[0].find((m.x, m.y, 0))
        return d <= LIT - 0.5

    def piste(self):
        """Chemin de sable un peu plus clair et petites balises bleues au bord, là où on nage dans les bassins."""
        c, W, L = self.c, self.c.largeur, self.c.longueur
        pas = 2.0 if EXPORT else 1.0
        bande = D.Lot("Piste", [])
        balises = D.Lot("Balises", [])
        clairs = {"baleine": D.mat("D6C6A2", 0.85, 0.0, matiere="sable"), "tortues": D.mat("F0E0C0", 0.85, 0.0, matiere="sable")}
        lumiere = D.mat("8FDCFF", 0.2, 0.5, emission=4.0, matiere="lampe")
        socle = D.mat("1A2130", 0.4, 0.5, matiere="metal")
        ta, tb = self.tunnels
        for nom, (debut, fin) in (("baleine", (tb.fin - L + 3, ta.debut - 3)), ("tortues", (ta.fin + 3, tb.debut - 3))):
            k = int((fin - debut) / pas)
            abscisses = [debut + (fin - debut) * i / k for i in range(k + 1)]
            rangs = [[c.position(s, u, 0.06) for u in (-W / 2, -W / 4, 0, W / 4, W / 2)] for s in abscisses]
            E.bande(bande, rangs, lambda i, j, nom=nom: clairs[nom])
            s = debut + 1
            while s < fin:
                for cote in (-1, 1):
                    p = c.position(s, cote * (W / 2 + 0.9), 0.0)
                    balises.cone(socle, p - Vector((0, 0, 0.3)), p + Vector((0, 0, 0.3)), 0.4, 0.32, segments=8)
                    balises.sphere(lumiere, p + Vector((0, 0, 0.42)), 0.28, echelle=(1, 1, 0.7), segments=10, anneaux=5)
                s += 5.0
        bande.fin(lisse=False)
        balises.fin()

    # --- murs des bassins --------------------------------------------------------------------
    def murs(self, collision):
        """Vitres sur un socle, montants, main courante en haut ; percés là où passent les tunnels."""
        pl = self.plan
        socle_m = [D.mat("121927", 0.5, 0.3, matiere="beton"), D.mat("161E2E", 0.5, 0.3, matiere="beton")]
        liseré = D.mat(LED, 0.3, 0.5, emission=0.8, matiere="lampe")
        cadre_m = D.mat(SOMBRE, 0.35, 0.6, matiere="metal")
        linteaux = D.Lot("Linteaux", [])
        noir, beton = D.mat(SOMBRE, 0.7, 0.1, matiere="beton"), D.mat("C9D2DC", 0.8, 0.0, matiere="beton")
        verre = D.Lot("Verre bassins", [mat_verre("Verre bassins", "DDF6FF", 0.06)])
        socle = D.Lot("Socles", [])
        cadres = D.Lot("Montants", [])
        self.tours_hall = []   # (bassin, polyligne) : murs qui donnent sur le hall (pour les bancs et les panneaux)
        col = collision.materiaux[0]
        for nom in ORDRE:
            _morceaux, bords = self.morceaux[nom]
            for chaine in chainer(bords):
                # le voisin de chaque segment (à droite)
                voisins = []
                for a, b in zip(chaine, chaine[1:]):
                    d = (b - a)
                    if d.length < 1e-6:
                        voisins.append(None)
                        continue
                    milieu = (a + b) / 2
                    sonde = milieu + sur_le_cote(milieu, d.normalized()) * 0.9
                    voisins.append(pl.proprietaire(sonde.x, sonde.y))
                # morceaux de chaîne qui ont le même voisin
                runs, courant = [], None
                for k, v in enumerate(voisins):
                    if v is None:
                        continue
                    if courant and courant[0] == v and courant[2] == k:
                        courant[1].append(chaine[k + 1])
                        courant[2] = k + 1
                    else:
                        courant = [v, [chaine[k], chaine[k + 1]], k + 1]
                        runs.append(courant)
                if len(runs) > 1 and runs[0][0] == runs[-1][0] and (chaine[0] - chaine[-1]).length < 1e-3:
                    runs[0][1] = runs[-1][1] + runs[0][1][1:]
                    runs.pop()
                for voisin, pts, _k in runs:
                    if voisin != HALL and ORDRE.index(voisin) < ORDRE.index(nom):
                        continue   # mur déjà fait depuis l'autre bassin
                    pts = simplifier(pts, 0.15)
                    fond_v = SOL_HALL if voisin == HALL else BASSINS[voisin]["fond"]
                    haut_v = -1e9 if voisin == HALL else BASSINS[voisin]["haut"]
                    z_socle = max(BASSINS[nom]["fond"], fond_v) + 1.0
                    z_haut = max(BASSINS[nom]["haut"], haut_v)
                    if voisin == HALL:
                        self.tours_hall.append((nom, pts))
                        # au-dessus de la vitre, côté hall : un grand mur noir jusqu'au plafond (comme dans les vrais aquariums)
                        for a, b in zip(pts, pts[1:]):
                            if (b - a).length > 1e-6 and not self.dans_tunnel(Vector(((a.x + b.x) / 2, (a.y + b.y) / 2, z_haut + 1)), 0.5):
                                linteaux.face(beton if nom == "tortues" else noir, [Vector((a.x, a.y, z_haut + 0.35)), Vector((b.x, b.y, z_haut + 0.35)),
                                                     Vector((b.x, b.y, TOIT)), Vector((a.x, a.y, TOIT))])
                    self.un_mur(pts, z_socle, z_haut, socle, socle_m, liseré, verre, cadres, cadre_m, collision, col)
        o = verre.fin(lisse=False)
        o.visible_shadow = False
        self.transparents.append(o)
        socle.fin(lisse=False)
        cadres.fin()
        o = linteaux.fin(lisse=False)
        o["perso"] = "mur"
        o.visible_shadow = False

    def un_mur(self, pts, z_socle, z_haut, socle, socle_m, liseré, verre, cadres, cadre_m, collision, col):
        z_bas = SOL_HALL - 0.6
        e = 0.6   # demi-épaisseur du socle
        # découpe : morceaux de 6 m au plus, et de 0,8 m près des tunnels
        fins = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            lg = (b - a).length
            pas_t = max(1, int(math.ceil(lg / 1.0)))
            proche = any(self.dans_tunnel(Vector((q.x, q.y, z)), 4.0) for q in (a.lerp(b, k / pas_t) for k in range(pas_t + 1))
                         for z in range(-1, 40, 3))
            n = max(1, int(math.ceil(lg / (0.8 if proche else 6.0))))
            for k in range(1, n + 1):
                fins.append(a.lerp(b, k / n))
        cumul = 0.0
        prochain_montant = 0.0
        for a, b in zip(fins, fins[1:]):
            d = b - a
            lg = d.length
            if lg < 1e-6:
                continue
            dn = d / lg
            dr = sur_le_cote(a, dn)
            # bandes en hauteur : socle, puis vitre ; on saute ce qui est dans un tunnel
            proche = self.dans_tunnel(Vector(((a.x + b.x) / 2, (a.y + b.y) / 2, (z_socle + z_haut) / 2)), 9.0) or any(
                self.dans_tunnel(Vector(((a.x + b.x) / 2, (a.y + b.y) / 2, z)), 2.0) for z in range(-2, 40, 2))
            hauteurs_socle = [z_bas + (z_socle - z_bas) * k / max(1, int((z_socle - z_bas) / 0.8)) for k in
                              range(max(1, int((z_socle - z_bas) / 0.8)) + 1)] if proche else [z_bas, z_socle]
            hauteurs_verre = [z_socle + (z_haut - z_socle) * k / max(1, int((z_haut - z_socle) / 0.8)) for k in
                              range(max(1, int((z_haut - z_socle) / 0.8)) + 1)] if proche else [z_socle, z_haut]
            for za, zb in zip(hauteurs_socle, hauteurs_socle[1:]):
                if proche and self.dans_tunnel(Vector(((a.x + b.x) / 2, (a.y + b.y) / 2, (za + zb) / 2)), 0.3):
                    continue
                m = socle_m[int(za / 3) % 2] if zb - za < 1.5 else socle_m[0]
                for cote in (-1, 1):
                    pa, pb = a + dr * e * cote, b + dr * e * cote
                    E.face_vers(socle, m, [Vector((pa.x, pa.y, za)), Vector((pb.x, pb.y, za)), Vector((pb.x, pb.y, zb)),
                                           Vector((pa.x, pa.y, zb))], dr * cote)
            if not (proche and self.dans_tunnel(Vector(((a.x + b.x) / 2, (a.y + b.y) / 2, z_socle)), 0.3)):
                pa1, pb1, pa2, pb2 = a + dr * e, b + dr * e, a - dr * e, b - dr * e
                E.face_vers(socle, liseré, [Vector((pa1.x, pa1.y, z_socle)), Vector((pb1.x, pb1.y, z_socle)),
                                            Vector((pb2.x, pb2.y, z_socle)), Vector((pa2.x, pa2.y, z_socle))], (0, 0, 1))
            for za, zb in zip(hauteurs_verre, hauteurs_verre[1:]):
                if proche and self.dans_tunnel(Vector(((a.x + b.x) / 2, (a.y + b.y) / 2, (za + zb) / 2)), 0.3):
                    continue
                verre.face(verre.materiaux[0], [Vector((a.x, a.y, za)), Vector((b.x, b.y, za)), Vector((b.x, b.y, zb)),
                                                Vector((a.x, a.y, zb))])
            # collision : du sol jusqu'à 6 m au-dessus de la vitre
            niveaux = hauteurs_socle + hauteurs_verre[1:] + [z_haut + 6.0]
            for za, zb in zip(niveaux, niveaux[1:]):
                if proche and self.dans_tunnel(Vector(((a.x + b.x) / 2, (a.y + b.y) / 2, (za + zb) / 2)), 0.3):
                    continue
                # Des deux côtés (2026-12-17) : une face de collision n'arrête un coureur que du côté où elle regarde, et
                # celle-ci regarde le bassin voisin (ou le hall). Au tunnel du récif, les IA qui frôlaient la bouche côté lagon
                # traversaient le mur, plongeaient dans le bassin du récif le long du tube et se coinçaient dessous (repêchées
                # à s = 576-579, déjà avant la refonte du sable aux bouches).
                quad = [Vector((a.x, a.y, za)), Vector((b.x, b.y, za)), Vector((b.x, b.y, zb)), Vector((a.x, a.y, zb))]
                collision.face(col, quad)
                collision.face(col, quad[::-1])
            # main courante en haut de la vitre
            if not self.dans_tunnel(Vector((a.x, a.y, z_haut)), 0.5):
                cadres.cone(cadre_m, Vector((a.x, a.y, z_haut)), Vector((b.x, b.y, z_haut)), 0.4, 0.4, segments=6)
            # montants tous les 8 m
            while prochain_montant <= cumul + lg:
                p = a.lerp(b, (prochain_montant - cumul) / lg)
                if not any(self.dans_tunnel(Vector((p.x, p.y, z)), 0.8) for z in range(int(z_socle), int(z_haut) + 1, 2)):
                    cadres.boite(cadre_m, Vector((p.x, p.y, (z_socle + z_haut) / 2 + 0.2)), (0.16, 0.16, z_haut - z_socle + 0.4),
                                 rotation=Quaternion((0, 0, 1), cap_de(dn)))
                prochain_montant += 12.0
            cumul += lg

    # --- les tunnels de verre ------------------------------------------------------------------
    def autour(self, s, theta, rayon, origine=None):
        """Point du tube à l'abscisse s, à 'theta' degrés du bas (en tournant vers la gauche), à 'rayon' de l'axe."""
        _t, nh, b = E.cadre(self.c, s)
        a = math.radians(theta)
        return (axe(self.c, s) if origine is None else origine) + (nh * math.sin(a) - b * math.cos(a)) * rayon

    def arceau(self, lot, m, s, rayon, epais, prof, a0, a1, n):
        """Arc de section carrée (arceau, cadre de bouche) autour de l'axe, de a0 à a1 degrés depuis le bas."""
        t = self.c.tangente(s)
        o = axe(self.c, s)
        coins = []
        for j in range(n + 1):
            d = self.autour(s, a0 + (a1 - a0) * j / n, 1.0, origine=Vector())
            coins.append([o + d * (rayon - epais / 2) - t * prof / 2, o + d * (rayon + epais / 2) - t * prof / 2,
                          o + d * (rayon + epais / 2) + t * prof / 2, o + d * (rayon - epais / 2) + t * prof / 2])
        for j in range(n):
            d = self.autour(s, a0 + (a1 - a0) * (j + 0.5) / n, 1.0, origine=Vector())
            for q, dehors in enumerate((-t, d, t, -d)):
                E.face_vers(lot, m, [coins[j][q], coins[j + 1][q], coins[j + 1][(q + 1) % 4], coins[j][(q + 1) % 4]], dehors)

    def tunnel(self, tu, collision):
        """Tunnel des visiteurs, inondé, comme dans les vrais aquariums : plancher plat (le tapis roulant) au niveau de la
        piste, murets bas en tôle, voûte de verre tenue par des arceaux noirs. Aux deux bouts, le plancher continue le lit
        de sable du bassin. Avant (jusqu'au 2026-12-11), le tube était rond jusqu'en bas, 4,25 m sous la piste : le lit de
        sable du bassin bouchait le bas des bouches (une dalle de sable en travers de la sortie) et un trou de 5 m
        attendait devant chaque bouche."""
        c = self.c
        debut, fin = tu.debut, tu.fin
        pas = 1.5 if EXPORT else 1.0
        k = max(2, int((fin - debut) / pas))
        abscisses = [debut + (fin - debut) * i / k for i in range(k + 1)]
        th0 = math.degrees(math.acos(PONT / R_VERRE))   # bord du plancher, en degrés depuis le bas du tube
        th1 = th0 + 13.0                                 # haut des murets (1,5 m au-dessus du plancher)
        n_verre = 12 if EXPORT else 18
        angles = [th0, th0 + 6.5, th1] + [th1 + (360 - 2 * th1) * j / n_verre for j in range(1, n_verre)] \
            + [360 - th1, 360 - th0 - 6.5, 360 - th0]
        nom_verre = "Verre " + tu.nom.lower()
        verre = D.Lot(nom_verre, [mat_verre(nom_verre, "E6FBFF", 0.06)])
        fond = D.Lot(tu.nom, [])
        tapis = D.mat(tu.tapis[0], 0.3, 0.5, matiere="tapis")
        paroi = [D.mat(x, 0.45, 0.7, matiere="metal") for x in tu.cotes]
        dessous = D.mat("1A202C", 0.6, 0.2, matiere="beton")
        rangs = [[self.autour(s, th, R_VERRE) for th in angles] for s in abscisses]
        for i in range(k):
            for j in range(len(angles) - 1):
                quad = [rangs[i][j], rangs[i + 1][j], rangs[i + 1][j + 1], rangs[i][j + 1]]
                if j < 2 or j >= len(angles) - 3:
                    fond.face(paroi[int(abscisses[i] / 3.0) % 2], quad)
                else:
                    verre.face(verre.materiaux[0], quad)
        o = verre.fin(lisse=True)
        o.visible_shadow = False
        self.transparents.append(o)
        # le plancher : bord droit, milieu, bord gauche ; coordonnées en mètres (u en travers, v le long) pour le tapis
        w = math.sqrt(R_VERRE ** 2 - PONT ** 2)
        for i in range(k):
            s1, s2 = abscisses[i], abscisses[i + 1]
            r1 = [self.autour(s1, 360 - th0, R_VERRE), self.autour(s1, 0.0, PONT), self.autour(s1, th0, R_VERRE)]
            r2 = [self.autour(s2, 360 - th0, R_VERRE), self.autour(s2, 0.0, PONT), self.autour(s2, th0, R_VERRE)]
            for a in range(2):
                u1, u2 = -w + w * a, w * a
                fond.face(tapis, [r1[a], r2[a], r2[a + 1], r1[a + 1]], uv=[(u1, s1), (u1, s2), (u2, s2), (u2, s1)])
        # dessous du tube et dos des murets, vus du bassin
        bas = [-th1, -th0, -50.0, -25.0, 0.0, 25.0, 50.0, th0, th1]
        for i in range(k):
            for j in range(len(bas) - 1):
                quad = [self.autour(abscisses[i], bas[j], R_VERRE + 0.15), self.autour(abscisses[i + 1], bas[j], R_VERRE + 0.15),
                        self.autour(abscisses[i + 1], bas[j + 1], R_VERRE + 0.15), self.autour(abscisses[i], bas[j + 1], R_VERRE + 0.15)]
                E.face_vers(fond, dessous, quad, E.centre_face(quad) - axe(c, abscisses[i]))
        # aux deux bouts, le dessous du plancher est fermé (sinon on voit l'intérieur du tube sous le tapis)
        for s_bout, vers in ((debut, -1), (fin, 1)):
            pts = [self.autour(s_bout, th, R_VERRE + 0.15) for th in (th0, 40.0, 15.0, 0.0, -15.0, -40.0, -th0)]
            E.face_vers(fond, dessous, pts, c.tangente(s_bout) * vers)
        # flèches lumineuses sur le tapis : on voit dans quel sens nager
        fleche = D.mat("7FD6FF", 0.3, 0.2, emission=1.6, matiere="lampe")
        forme = [(-1.6, 2.0), (-0.1, 0.0), (-1.6, -2.0), (-0.6, -2.0), (0.9, 0.0), (-0.6, 2.0)]
        s = debut + 10
        while s < fin - 8:
            for e in range(2):
                pts = []
                for ds, du in forme:
                    q = s + e * 2.8 + ds
                    _t, nh, b = E.cadre(c, q)
                    pts.append(axe(c, q) - b * (PONT - 0.03) + nh * du)
                E.face_vers(fond, fleche, pts, E.cadre(c, s)[2])
            s += 24
        fond.fin(lisse=True)
        # arceaux noirs, liserés de lumière au pied et en haut des murets, cadres des bouches
        deco = D.Lot(tu.nom + " arceaux", [])
        noir = D.mat("151A24", 0.35, 0.8, matiere="metal")
        led = D.mat(tu.bouche, 0.3, 0.3, emission=2.5, matiere="lampe")
        for th_a, th_b in ((th0 + 1.0, th0 + 2.6), (th1 - 1.6, th1 - 0.2),
                           (360 - th0 - 2.6, 360 - th0 - 1.0), (360 - th1 + 0.2, 360 - th1 + 1.6)):
            for i in range(k):
                deco.face(led, [self.autour(abscisses[i], th_a, R_VERRE - 0.04), self.autour(abscisses[i + 1], th_a, R_VERRE - 0.04),
                                self.autour(abscisses[i + 1], th_b, R_VERRE - 0.04), self.autour(abscisses[i], th_b, R_VERRE - 0.04)])
        s = debut + 2
        while s < fin - 1:
            self.arceau(deco, noir, s, R_VERRE - 0.1, 0.26, 0.28, th0 - 1.5, 361.5 - th0, 10 if EXPORT else 16)
            s += 4.0
        for s_bout in (debut, fin):
            self.arceau(deco, noir, s_bout, R_VERRE + 0.3, 0.9, 1.2, th0 - 3, 363 - th0, 14 if EXPORT else 24)
            self.arceau(deco, led, s_bout, R_VERRE - 0.3, 0.16, 1.24, th0, 360 - th0, 14 if EXPORT else 24)
        # colliers là où le tunnel traverse un mur
        avant = self.plan.proprietaire(axe(c, debut).x, axe(c, debut).y)
        s = debut + 0.5
        while s < fin:
            p = axe(c, s)
            ici = self.plan.proprietaire(p.x, p.y)
            if ici != avant:
                deco.tore(noir, p, R_OUT + 0.5, 0.8, direction=c.tangente(s), segments=(32, 6))
                avant = ici
            s += 0.5
        # piliers sous le tunnel quand il est haut (sauf au-dessus d'un autre tunnel)
        pilier, base = D.mat("2C323D", 0.6, 0.2, matiere="beton"), D.mat("22272F", 0.6, 0.2, matiere="beton")
        s = debut + 12
        while s < fin - 8:
            dessous_p = axe(c, s) - Vector((0, 0, R_VERRE + 0.2))
            zs = self.z(dessous_p.x, dessous_p.y)
            libre = all(not cy.dedans(Vector((dessous_p.x, dessous_p.y, z)), 1.2) for cy in self.cylindres
                        for z in [zs + 1 + kz * 1.5 for kz in range(int(max(0, dessous_p.z - zs - 2) / 1.5))])
            if dessous_p.z - zs > 2.0 and libre:
                deco.cone(pilier, Vector((dessous_p.x, dessous_p.y, zs - 0.5)), dessous_p + Vector((0, 0, 0.8)), 0.9, 0.9, segments=10)
                deco.cone(base, Vector((dessous_p.x, dessous_p.y, zs - 0.3)), Vector((dessous_p.x, dessous_p.y, zs + 0.6)), 2.2, 1.6,
                          segments=12)
            s += 16
        deco.fin()
        # collision : la voûte, le plancher, l'extérieur et les bouches (le dessous du plancher est fermé)
        kc = max(2, int((fin - debut) / 2.0))
        sc = [debut + (fin - debut) * i / kc for i in range(kc + 1)]
        col = collision.materiaux[0]
        c0 = math.degrees(math.acos(PONT / R_IN))
        voute = [c0 + (360 - 2 * c0) * j / 12 for j in range(13)]
        E.bande(collision, [[self.autour(s, th, R_IN) for th in voute] for s in sc], lambda i, j: col)
        E.bande(collision, [[self.autour(s, -c0, R_IN), self.autour(s, c0, R_IN)] for s in sc], lambda i, j: col)
        E.bande(collision, [anneau(c, s, R_OUT, 16, sens=-1) for s in sc], lambda i, j: col)
        for s_bout, vers in ((debut, -1), (fin, 1)):
            for j in range(12):
                E.face_vers(collision, col, [self.autour(s_bout, voute[j], R_IN), self.autour(s_bout, voute[j + 1], R_IN),
                                             self.autour(s_bout, voute[j + 1], R_OUT), self.autour(s_bout, voute[j], R_OUT)],
                            c.tangente(s_bout) * vers)
            E.face_vers(collision, col, [self.autour(s_bout, c0, R_IN)]
                        + [self.autour(s_bout, th, R_OUT) for th in (c0, 40.0, 15.0, 0.0, -15.0, -40.0, -c0)]
                        + [self.autour(s_bout, -c0, R_IN)], c.tangente(s_bout) * vers)
            # Collerette (2026-12-17) : côté lagon, une IA qui frôlait le cadre de la bouche glissait à côté du tube, dans
            # un recoin en pointe fermé par le mur du bassin du récif, et s'y coinçait (ou traversait le mur, voir un_mur).
            dehors = c.position(s_bout + 2.0 * vers, 0, 0)
            if vers < 0 and self.plan.proprietaire(dehors.x, dehors.y) == "tortues":
                tours = [360.0 * j / 16 for j in range(17)]
                for j in range(16):
                    quad = [self.autour(s_bout, tours[j], R_OUT), self.autour(s_bout, tours[j + 1], R_OUT),
                            self.autour(s_bout, tours[j + 1], R_OUT + COLLERETTE), self.autour(s_bout, tours[j], R_OUT + COLLERETTE)]
                    E.face_vers(collision, col, quad, c.tangente(s_bout) * vers)
                    E.face_vers(collision, col, quad, c.tangente(s_bout) * -vers)

    # --- l'eau des bassins (une surface par bassin) ----------------------------------------------
    def eaux(self):
        couleurs = {nom: (TRANSPARENTS["Eau " + nom][0], dessous) for nom, dessous in
                    (("baleine", "9FD8F5"), ("requins", "9FD0F0"), ("tortues", "CFF6F4"), ("recif", "A8E2F5"))}
        self.objets_eau = []
        for nom in ORDRE:
            hexa, dessous = couleurs[nom]
            lot = D.Lot("Eau " + nom, [E.mat_eau("Eau " + nom, hexa, 0.55, dessous)])
            z = BASSINS[nom]["eau"]
            for pts in self.morceaux[nom][0]:
                q = nettoyer([Vector((p.x, p.y, z)) for p in pts])
                if not q:
                    continue
                if self.dans_tunnel(sum(q, Vector()) / len(q), 3.0):
                    self.eau_trouee(lot, q)
                else:
                    E.face_vers(lot, lot.materiaux[0], q, (0, 0, 1))
            o = lot.fin(lisse=False)
            o.visible_shadow = False
            self.objets_eau.append(o)
            self.transparents.append(o)
        # Les tunnels sont pleins d'eau (2026-12-18) : plus de surface d'eau dedans. Avant, une bande d'eau était posée
        # dans le tube au niveau du lagon (de l'air au-dessus) : la caméra roulait juste à cette hauteur et la voyait comme
        # une plaque plate qui coupait le tube, en triangle là où le tube redescend (« l'eau bug à certains endroits »).

    def eau_trouee(self, lot, q):
        """Morceau (convexe) de surface d'eau coupé en petits carrés ; ceux que traverse le verre d'un tunnel sont coupés
        en ligne droite au ras du verre (2026-12-18 : avant, on gardait ou on enlevait des carrés entiers de 50 cm, ce qui
        faisait des dents de scie le long du tube), ceux qui sont dans le tube sont enlevés."""
        z = q[0].z
        x0, x1 = min(p.x for p in q), max(p.x for p in q)
        y0, y1 = min(p.y for p in q), max(p.y for p in q)
        pas = 0.5
        nx, ny = max(1, int(math.ceil((x1 - x0) / pas))), max(1, int(math.ceil((y1 - y0) / pas)))
        for i in range(nx):
            for j in range(ny):
                xa, ya = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
                xb, yb = x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * (j + 1) / ny
                carre = nettoyer(decouper_convexe([Vector((xa, ya, z)), Vector((xb, ya, z)), Vector((xb, yb, z)),
                                                   Vector((xa, yb, z))], q))
                if not carre:
                    continue
                vals = [min(cy.hors(p, R_VERRE, 3.0) for cy in self.cylindres) for p in carre]
                if max(vals) <= 0:
                    continue
                if min(vals) < 0:
                    carre = garder_positif(carre, vals)
                if len(carre) >= 3:
                    E.face_vers(lot, lot.materiaux[0], carre, (0, 0, 1))

    # --- le bâtiment : murs, piliers, plafond et verrière ------------------------------------------
    def batiment(self, collision):
        pl = self.plan
        x0, x1, y0, y1 = pl.x0, pl.x1, pl.y0, pl.y1
        murs = D.Lot("Murs du batiment", [])
        bas, haut = D.mat("111827", 0.6, 0.2, matiere="beton"), [D.mat(SOMBRE, 0.7, 0.1, matiere="beton"), D.mat("0E1420", 0.7, 0.1, matiere="beton")]
        bande = D.mat(LED, 0.4, 0.3, emission=0.8, matiere="lampe")
        coins = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        centre = Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0))
        for (ax, ay), (bx, by) in zip(coins, coins[1:]):
            lg = math.hypot(bx - ax, by - ay)
            nb = int(lg / 12)
            for i in range(nb):
                pa = Vector((ax + (bx - ax) * i / nb, ay + (by - ay) * i / nb, 0))
                pb = Vector((ax + (bx - ax) * (i + 1) / nb, ay + (by - ay) * (i + 1) / nb, 0))
                for za, zb, m in ((SOL_HALL, 5.0, bas), (5.0, 5.25, bande), (5.25, TOIT, haut[i % 2])):
                    quad = [Vector((pa.x, pa.y, za)), Vector((pb.x, pb.y, za)), Vector((pb.x, pb.y, zb)), Vector((pa.x, pa.y, zb))]
                    E.face_vers(murs, m, quad, Vector((centre.x, centre.y, (za + zb) / 2)) - E.centre_face(quad))
        o = murs.fin(lisse=False)
        o.visible_shadow = False
        o["perso"] = "mur"
        self.piliers = []   # pas de piliers : le hall est un grand espace sombre (comme sur les photos)
        # plafond avec poutres ; verrière au-dessus du lagon des tortues
        toit = D.Lot("Plafond", [])
        plafond, poutre = D.mat("0A0E17", 0.7, 0.1, matiere="beton"), D.mat("121826", 0.5, 0.3, matiere="metal")
        spot = D.mat("FFE6BF", 0.3, 0.0, emission=4.0, matiere="lampe")
        verriere = D.Lot("Verre verriere", [mat_verre("Verre verriere", "DDF6FF", 0.2)])
        pas = 12.0
        nx, ny = int(round((x1 - x0) / pas)), int(round((y1 - y0) / pas))
        for i in range(nx):
            for j in range(ny):
                xa, xb = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
                ya, yb = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
                quad = [Vector((xa, ya, TOIT)), Vector((xb, ya, TOIT)), Vector((xb, yb, TOIT)), Vector((xa, yb, TOIT))]
                if pl.profondeur("tortues", (xa + xb) / 2, (ya + yb) / 2) > -6:
                    E.face_vers(verriere, verriere.materiaux[0], quad, (0, 0, -1))
                else:
                    E.face_vers(toit, plafond, quad, (0, 0, -1))
                    toit.cone(spot, ((xa + xb) / 2, (ya + yb) / 2, TOIT - 0.02), ((xa + xb) / 2, (ya + yb) / 2, TOIT - 0.15), 0.45, 0.45,
                              segments=10)
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx
            toit.boite(poutre, (x, (y0 + y1) / 2, TOIT - 0.6), (0.8, y1 - y0, 1.2))
        for j in range(ny + 1):
            y = y0 + (y1 - y0) * j / ny
            toit.boite(poutre, ((x0 + x1) / 2, y, TOIT - 0.6), (x1 - x0, 0.8, 1.2))
        o = toit.fin(lisse=False)
        o["perso"] = "toit"
        o.visible_shadow = False
        o = verriere.fin(lisse=False)
        o["perso"] = "toit"
        o.visible_shadow = False
        self.transparents.append(o)
        self.verriere = o

    # --- décor des bassins ---------------------------------------------------------------------------
    def libre(self, nom, x, y, r, haut, marge=1.0):
        """Place libre pour un objet de rayon r et de hauteur 'haut' (z du sommet) : dans le bassin, loin de la piste
        et des tunnels, pas sur un autre objet."""
        if self.plan.profondeur(nom, x, y) < r + 1.5:
            return False
        if nom in self.lits:
            _co, _k, d = self.lits[nom][0].find((x, y, 0))
            if d < LIT + r + 1.0:
                return False
        for _co, k, dh in self.arbre_axes.find_range((x, y, 0), R_OUT + r + 1.5):
            if self.axes[k].z - R_OUT - 1.0 < haut:
                return False
        return self.occupe.libre(x, y, r, marge)

    # --- la rocaille du bassin de la baleine : on ne coupe plus la boucle ------------------------------
    def champ_rocaille(self, x, y):
        """Positif dans la rocaille. Une crête sur la ligne à mi-chemin entre l'aller et le retour de la boucle (2,8 m
        d'épaisseur, jamais à moins de 6,75 m de l'axe de la piste : elle mord 1,25 m sur le bord là où les deux bouts se
        touchent), et un massif au milieu de la boucle, à 12 m de la piste et plus. Coupé au mur du bassin et autour des
        tubes."""
        _ca, ka, da = self.roc_aller[0].find((x, y, 0))
        _cb, kb, db = self.roc_retour[0].find((x, y, 0))
        d = min(da, db)
        f = -1e9
        if self.roc_retour[1][kb] - self.roc_aller[1][ka] > 60.0:
            demi, pousse = 1.4, 0.0
            if self.degagement > 0:
                # près de l'arche de départ : crête plus fine (1,8 m au lieu de 2,8) et poussée de 0,5 m vers le retour
                le_long = abs((x - self.roc_arche.x) * self.roc_arche_t.x + (y - self.roc_arche.y) * self.roc_arche_t.y)
                k = NL.lisse((14.0 - le_long) / 8.0)
                demi, pousse = 1.4 - 0.5 * k, 0.5 * k
            f = min(demi - abs(da - db - 2 * pousse) / 2, d - 6.75, 14.0 - d)
        if d > 12.0 and dans_polygone(x, y, self.roc_boucle):
            f = max(f, d - 12.0)
        if f < -3.0:
            return f
        # pas de rocher autour de l'anneau du demi-tour (so(40)) : la pointe du massif arrivait à 8 m de lui, à l'intérieur
        # du virage, et vu de la caméra il avait l'air de rentrer dans la roche
        if self.degagement > 0:
            f = min(f, math.hypot(x - self.roc_anneau.x, y - self.roc_anneau.y) - self.degagement)
        f = min(f, self.plan.profondeur("baleine", x, y) + 0.15)
        for _co, k, dh in self.arbre_axes.find_range((x, y, 0), R_OUT + 3.0):
            a = self.axes[k]
            s_k, s_debut, s_fin, th = self.axes_s[k]
            le_long = s_k + (x - a.x) * th.x + (y - a.y) * th.y
            if s_debut <= le_long <= s_fin:
                f = min(f, dh - R_OUT - 0.3)
        return f

    def rocaille(self, collision):
        """Le dégagement de l'anneau (2026-12-17) change la forme de la rocaille, donc ses tirages au sort : on la tire
        d'abord à blanc comme avant, puis on remet le hasard là où il en était, pour que tout le décor posé ensuite
        (rochers, poissons, visiteurs, baleine…) reste à la même place."""
        h = self.hasard
        depart = h.getstate()
        self.degagement = 0.0
        self.batir_rocaille(D.Lot("Brouillon", [collision.materiaux[0]]), brouillon=True)
        apres = h.getstate()
        h.setstate(depart)
        self.degagement = DEGAGEMENT_ANNEAU
        self.batir_rocaille(collision)
        h.setstate(apres)

    def batir_rocaille(self, collision, brouillon=False):
        """Massif de rocaille dans la boucle du bassin de la baleine, et une crête qui le relie au mur du bassin des requins,
        entre l'aller et le retour : elle sort de l'eau, et sa collision monte à 34 m. Avant (jusqu'au 2026-12-11), juste
        après la ligne d'arrivée, on coupait tout droit vers l'entrée du tunnel des requins (les deux bouts de la boucle
        se touchent : 16 m d'axe à axe au plus près)."""
        c, L, h = self.c, self.c.longueur, self.hasard
        s_sommet = self.so(40)

        def arbre(a, b):
            n = int((b - a) * 2) + 1
            ss = [a + (b - a) * k / (n - 1) for k in range(n)]
            t = kdtree.KDTree(n)
            for k, s in enumerate(ss):
                p = c.centre(s)
                t.insert((p.x, p.y, 0), k)
            t.balance()
            return t, ss

        a0, a1 = self.s_B1 - L, self.s_A0
        self.roc_aller, self.roc_retour = arbre(a0, s_sommet), arbre(s_sommet, a1)
        self.roc_anneau = c.centre(s_sommet)   # l'anneau du demi-tour (liste_anneaux)
        self.roc_arche, self.roc_arche_t = c.centre(0.0), c.tangente(0.0).normalized()   # l'arche de départ
        self.roc_boucle = [c.centre(a0 + (a1 - a0) * k / 400) for k in range(401)]
        pas = 1.0
        x0 = min(p.x for p in self.roc_boucle) - 26
        y0 = min(p.y for p in self.roc_boucle) - 26
        nx = int((max(p.x for p in self.roc_boucle) + 26 - x0) / pas)
        ny = int((max(p.y for p in self.roc_boucle) + 26 - y0) / pas)
        val = [[-self.champ_rocaille(x0 + i * pas, y0 + j * pas) for j in range(ny + 1)] for i in range(nx + 1)]
        self.rocaille_cases = [(x0 + i * pas, y0 + j * pas) for i in range(nx + 1) for j in range(ny + 1) if val[i][j] < 1.0]
        tours = []
        for chaine in chainer(bords_champ(val, nx, ny, x0, y0, pas)):
            if len(chaine) < 8 or (chaine[0] - chaine[-1]).length > 1e-3:
                continue
            tour = simplifier(chaine, 0.12)[:-1]
            if aire(tour) > 4.0:
                fin_tour = []   # des côtés de 1,4 m au plus, pour que la falaise se bosselle
                for i, p in enumerate(tour):
                    q = tour[(i + 1) % len(tour)]
                    n = max(1, math.ceil((q - p).length / 1.4))
                    fin_tour += [p.lerp(q, k / n) for k in range(n)]
                tours.append(fin_tour)
        if not brouillon:
            info(f"rocaille : {len(tours)} contour(s), {sum(len(t) for t in tours)} points, {len(self.rocaille_cases)} cases")
        roches = [D.mat(x, 0.9, 0.0, matiere="roche") for x in ROCHE]
        lot = D.Lot("Rocaille", [])
        z_bas = min(self.z(p.x, p.y) for t in tours for p in t) - 1.5
        # anneaux de la falaise : (hauteur, avancée) ; le pied s'étale en éboulis, le haut rentre un peu
        niveaux = [(z_bas, 0.5), (0.4, 0.5), (2.6, 0.25), (6.0, 0.0), (10.0, 0.12), (14.0, -0.05), (18.0, 0.1), (21.5, -0.05),
                   (24.6, 0.05), (26.8, -0.3)]
        haut = []
        for tour in tours:
            n = len(tour)
            normales = []
            for i in range(n):
                a, b, p = tour[i - 1], tour[i], tour[(i + 1) % n]
                n1 = Vector((b.y - a.y, a.x - b.x, 0)).normalized()
                n2 = Vector((p.y - b.y, b.x - p.x, 0)).normalized()
                normales.append((n1 + n2).normalized() if (n1 + n2).length > 1e-6 else n1)
            rangs = []
            for z, avance in niveaux:
                amp = 0.6 if z < 22 else 0.35
                rang = []
                for p, nn in zip(tour, normales):
                    bosse = amp * 1.6 * noise.noise(Vector((p.x * 0.21, p.y * 0.21, z * 0.09 + 7.3)))
                    rang.append(Vector((p.x, p.y, z)) + nn * (avance + bosse))
                rangs.append(rang)
            for r in range(len(rangs) - 1):
                for i in range(n):
                    quad = [rangs[r][i], rangs[r][(i + 1) % n], rangs[r + 1][(i + 1) % n], rangs[r + 1][i]]
                    m = roches[int((noise.noise(E.centre_face(quad) * 0.13) + 1) * 2.6) % len(roches)]
                    E.face_vers(lot, m, quad, normales[i] + normales[(i + 1) % n])
            haut.append(rangs[-1])
        # le dessus (plat, couvert de blocs)
        pts = [p for rang in haut for p in rang]
        for tri in tessellate_polygon([[tuple(p) for p in rang] for rang in haut]):
            E.face_vers(lot, roches[0], [pts[k] for k in tri], Vector((0, 0, 1)))
        dessus = NL.Occupation(6.0)
        for _ in range(6000):
            x, y = h.choice(self.rocaille_cases)
            x, y = x + h.uniform(-0.5, 0.5), y + h.uniform(-0.5, 0.5)
            prof = -self.champ_rocaille(x, y)
            if prof > -0.6:
                continue
            r = min(2.8, 0.9 - prof * 0.6) * h.uniform(0.8, 1.1)
            if not dessus.libre(x, y, r, marge=-0.6 * r):
                continue
            dessus.ajouter(x, y, r)
            lot.ico(h.choice(roches), (x, y, 26.3 + h.uniform(-0.4, 0.8)), r, echelle=(1, h.uniform(0.75, 1.0), h.uniform(0.6, 0.9)),
                    rotation=Quaternion((0, 0, 1), h.uniform(0, 6.3)), subdivisions=1, bosses=0.3, graine=h.uniform(0, 100))
        # quelques coraux et anémones accrochés aux flancs
        avant = D.MATIERE_DEFAUT
        D.MATIERE_DEFAUT = "corail"
        for k in range(9):
            tour = h.choice(tours)
            i = h.randrange(len(tour))
            a, b = tour[i], tour[(i + 1) % len(tour)]
            nn = Vector((b.y - a.y, a.x - b.x, 0)).normalized()
            z = h.uniform(1.0, 19.0)
            q = a.lerp(b, 0.5) + nn * 0.3 + Vector((0, 0, z))
            if k % 3 == 0:
                anemone_legere(lot, q, h.uniform(0.9, 1.4), h.choice(["FF6F91", A.VIOLET, A.ORANGE]), A.JAUNE, h)
            elif k % 3 == 1:
                D.eventail(lot, q, h.uniform(1.4, 2.2), h.choice(D.CORAUX), h)
            else:
                corail_branchu_leger(lot, q, h.uniform(1.6, 2.4), h.choice(D.CORAUX), h)
        D.MATIERE_DEFAUT = avant
        if not brouillon:
            lot.fin(lisse=True)
        # collision : le contour, du sable jusqu'à 34 m (on ne passe pas par-dessus en sautant hors de l'eau)
        col = collision.materiaux[0]
        for tour in tours:
            t2 = simplifier(tour + [tour[0]], 0.3)[:-1]
            for i in range(len(t2)):
                a, b = t2[i], t2[(i + 1) % len(t2)]
                E.face_vers(collision, col, [Vector((a.x, a.y, z_bas)), Vector((b.x, b.y, z_bas)), Vector((b.x, b.y, 34.0)),
                                             Vector((a.x, a.y, 34.0))], Vector((b.y - a.y, a.x - b.x, 0)))

    def semer(self, nom, nombre, r_min, r_max, haut_rel, faire, essais=4000):
        h = self.hasard
        pl = self.plan
        fait = 0
        for _ in range(essais):
            if fait >= nombre:
                break
            x, y = h.uniform(pl.x0, pl.x1), h.uniform(pl.y0, pl.y1)
            r = h.uniform(r_min, r_max)
            if self.plan.proprietaire(x, y) != nom:
                continue
            z = self.hauteur(nom, x, y)
            if not self.libre(nom, x, y, r, z + haut_rel * r):
                continue
            faire(x, y, z, r)
            self.occupe.ajouter(x, y, r)
            fait += 1
        return fait

    def decor_bassins(self):
        h = self.hasard
        self.occupe = NL.Occupation(10.0)
        self.pitons = []
        for x, y in self.rocaille_cases:   # rien dans la rocaille
            self.occupe.ajouter(x, y, 1.0)
        lot = D.Lot("Decor des bassins", [])
        verts = (D.mat("2FA35A", 0.4, 0.4), D.mat("7CF07C", 0.4, 0.4))
        algue_tige, algue_feuille = D.mat("5B6A2A", 0.6, 0.2), D.mat("8A9A3A", 0.6, 0.2)
        # colonne de corail au milieu de la spirale du tunnel des requins
        so = self.so
        pts = [self.c.centre(so(k)) for k in range(61, 72)]
        bx, by = sum(p.x for p in pts) / len(pts), sum(p.y for p in pts) / len(pts)
        r_col, cx, cy = -1.0, bx, by
        for i in range(-12, 13):
            for j in range(-12, 13):
                x, y = bx + i * 0.75, by + j * 0.75
                _co, _k, dh = self.arbre_axes.find((x, y, 0))
                if dh - R_OUT - 1.5 > r_col:
                    r_col, cx, cy = dh - R_OUT - 1.5, x, y
        r_col = max(2.5, min(6.5, r_col))
        self.colonne = Vector((cx, cy, 0))
        z0 = self.hauteur("requins", cx, cy)
        zt = BASSINS["requins"]["eau"] - 1.0
        n = 9
        for k in range(n):
            za, zb = z0 - 1 + (zt - z0) * k / n, z0 - 1 + (zt - z0) * (k + 1) / n
            lot.ico(D.mat(ROCHE[k % len(ROCHE)], 0.85, 0.0, matiere="roche"), (cx, cy, (za + zb) / 2), r_col * (1.15 - 0.25 * (k % 2)),
                    echelle=(1, 1, (zb - za) / r_col * 0.75), subdivisions=2, bosses=0.25, graine=k * 1.7)
        for k in range(18):
            a, z = h.uniform(0, 2 * math.pi), h.uniform(z0 + 2, zt - 2)
            p = Vector((cx + math.cos(a) * r_col * 0.95, cy + math.sin(a) * r_col * 0.95, z))
            if k % 3 == 0:
                anemone_legere(lot, p, 1.4, h.choice(["FF6F91", A.VIOLET]), A.JAUNE, h)
            else:
                with MatiereParDefaut("corail"):
                    corail_branchu_leger(lot, p, h.uniform(2.0, 3.2), h.choice(D.CORAUX), h)
        self.occupe.ajouter(cx, cy, r_col + 1)
        info("colonne de corail", f"r = {r_col:.1f} m")

        def rocher(x, y, z, r, nom=None):
            with MatiereParDefaut("roche"):
                D.rocher(lot, (x, y, z), r, h.choice(ROCHE), h)

        def piton(x, y, z, r):
            """Piton de rocaille (comme dans les grands bassins) : des blocs anguleux qui se chevauchent, de plus en plus fins."""
            hauteur = 3.0 * r
            self.pitons.append((x, y, r))
            for k in range(7):
                t = k / 7
                rr = r * (1 - 0.6 * t) * h.uniform(0.8, 1.1)
                q = (x + h.uniform(-0.35, 0.35) * r * (0.3 + t), y + h.uniform(-0.35, 0.35) * r * (0.3 + t), z + hauteur * t * 0.95)
                lot.ico(D.mat(h.choice(ROCHE), 0.9, 0.0, matiere="roche"), q, rr, echelle=(h.uniform(0.8, 1.1), h.uniform(0.7, 1.0), h.uniform(0.7, 1.0)),
                        rotation=Quaternion((0, 0, 1), h.uniform(0, 6.3)) @ Quaternion((1, 0, 0), h.uniform(-0.3, 0.3)),
                        subdivisions=1, bosses=0.35, graine=h.uniform(0, 100))

        def corail(x, y, z, r):
            with MatiereParDefaut("corail"):
                corail_brut(x, y, z, r)

        def corail_brut(x, y, z, r):
            choix = h.random()
            if choix < 0.25:
                D.corail_cerveau(lot, [D.mat(h.choice(D.CORAUX), 0.6, 0.2, matiere="corail")], (x, y, z), r, h)
            elif choix < 0.5:
                corail_branchu_leger(lot, (x, y, z), r * 1.6, h.choice(D.CORAUX), h)
            elif choix < 0.65:
                D.corail_table(lot, (x, y, z + r * 0.6), r, h.choice(D.CORAUX), h.choice(D.CORAUX), h)
            elif choix < 0.8:
                D.corail_tubes(lot, (x, y, z), r, h.choice(D.CORAUX), h)
            else:
                D.eventail(lot, (x, y, z), r, h.choice(D.CORAUX), h)

        def algue(x, y, z, r):
            for _ in range(h.randint(2, 3)):
                algue_legere(lot, (x + h.uniform(-r, r) * 0.5, y + h.uniform(-r, r) * 0.5, z - 0.2), h.uniform(8, 16), h,
                        algue_tige, algue_feuille)

        def herbier(x, y, z, r):
            for _ in range(h.randint(5, 9)):
                a, d = h.uniform(0, 6.3), h.uniform(0, r)
                q = Vector((x + math.cos(a) * d, y + math.sin(a) * d, z - 0.1))
                lot.cone(h.choice(verts), q, q + Vector((h.uniform(-0.5, 0.5), h.uniform(-0.5, 0.5), h.uniform(1.5, 3.2))), 0.25, 0.05,
                         segments=5)

        compte = {}
        # bassin de la baleine : sable, rochers, forêts d'algues, coraux, raies
        compte["baleine"] = (self.semer("baleine", 7, 3.0, 4.5, 3.6, piton), self.semer("baleine", 30, 2.5, 6.0, 1.0, rocher),
                             self.semer("baleine", 22, 3.0, 5.0, 4.0, algue), self.semer("baleine", 10, 2.0, 3.5, 1.5, corail))
        # bassin des requins : pitons, rochers, quelques coraux
        compte["requins"] = (self.semer("requins", 6, 3.0, 4.5, 3.6, piton), self.semer("requins", 22, 3.0, 7.0, 1.0, rocher),
                             self.semer("requins", 6, 2.0, 3.0, 1.5, corail))
        # lagon : herbiers, rochers, coraux roses
        compte["tortues"] = (self.semer("tortues", 30, 2.0, 4.0, 1.0, herbier), self.semer("tortues", 14, 2.0, 4.5, 1.0, rocher),
                             self.semer("tortues", 10, 1.8, 2.8, 1.5, corail))
        # récif : plein de coraux et d'anémones
        compte["recif"] = (self.semer("recif", 52, 1.8, 3.6, 1.6, corail), self.semer("recif", 10, 2.5, 5.0, 1.0, rocher),
                           self.semer("recif", 14, 1.2, 1.8, 1.5,
                                      lambda x, y, z, r: anemone_legere(lot, (x, y, z + 0.3), r, h.choice(["FF6F91", A.VIOLET, A.ORANGE]),
                                                                   A.JAUNE, h)))
        lot.fin()
        info("decor des bassins", compte)

    def animaux(self):
        h, pl, c = self.hasard, self.plan, self.c
        so = self.so
        self.nageurs = []
        # la baleine : entre la piste et la grande vitre, dans le sens de la course (le milieu de la boucle est en rocaille)
        m, dn, _dr = self.vitre
        s_vitre = c.distance(m.x, m.y)[1] * c.pas
        L_b, z_b = 24.0, 13.0
        meilleur = None
        for ds in range(-60, 61, 3):
            s = s_vitre + ds
            t = c.tangente(s)
            plat = Vector((t.x, t.y, 0)).normalized()
            for lat in range(11, 22):
                for cote in (-1, 1):
                    p = c.position(s, cote * lat)
                    if (p - m).length > (c.centre(s) - m).length:
                        continue   # du côté de la vitre seulement
                    marge = 1e9
                    for k in range(-5, 6):
                        q = p + plat * (L_b * 0.5 * k / 5)
                        # (pas au-dessus d'un piton de rocaille : ils montent jusqu'à 13 m)
                        if pl.proprietaire(q.x, q.y) != "baleine" or self.champ_rocaille(q.x, q.y) > -2.0 \
                                or any((q.x - px) ** 2 + (q.y - py) ** 2 < (pr + 3.5) ** 2 for px, py, pr in self.pitons):
                            marge = -1
                            break
                        marge = min(marge, pl.profondeur("baleine", q.x, q.y) - 5.0, c.distance(q.x, q.y)[0] - 12.0)
                    if marge >= 0 and (meilleur is None or marge - abs(ds) * 0.05 > meilleur[0]):
                        meilleur = (marge - abs(ds) * 0.05, p, plat, s)
        if meilleur is None:   # repli : à l'ancienne place
            info("ATTENTION : pas de place pour la baleine le long de la vitre")
            meilleur = (0, c.position(so(40), 14.0), Vector((1, 0, 0)), so(40))
        _sc, p, plat, s_b = meilleur
        self.nageurs.append(baleine(Vector((p.x, p.y, z_b)), L_b, cap_de(plat), tangage=0.05))
        self.place_baleine = (Vector((p.x, p.y, z_b)), plat, s_b)
        info(f"baleine en ({p.x:.0f}, {p.y:.0f}), s = {s_b:.0f}, a {c.distance(p.x, p.y)[0]:.0f} m de la piste")
        # requins autour de la spirale : loin des tunnels et des murs
        places = []
        for _ in range(3000):
            if len(places) >= 5:
                break
            x, y = h.uniform(pl.x0, pl.x1), h.uniform(pl.y0, pl.y1)
            if pl.proprietaire(x, y) != "requins" or pl.profondeur("requins", x, y) < 7:
                continue
            z = h.uniform(6, 31)
            p = Vector((x, y, z))
            if self.dans_tunnel(p, 6.5) or (Vector((x, y, 0)) - self.colonne).length < 11:
                continue
            if any((p - q).length < 14 for q in places):
                continue
            places.append(p)
        for k, p in enumerate(places):
            vers = (p - self.colonne)
            cap = cap_de(Vector((-vers.y, vers.x, 0))) + h.uniform(-0.3, 0.3)
            self.nageurs.append(requin(p, h.uniform(8.0, 11.0), cap, tangage=h.uniform(-0.12, 0.12), roulis=h.uniform(-0.15, 0.15),
                                       nom=f"Requin {k + 1}"))
        info(len(places), "requins")
        # tortues dans le lagon
        n = 0
        for _ in range(3000):
            if n >= 7:
                break
            x, y = h.uniform(pl.x0, pl.x1), h.uniform(pl.y0, pl.y1)
            if pl.proprietaire(x, y) != "tortues" or pl.profondeur("tortues", x, y) < 2.5:
                continue
            zs = self.hauteur("tortues", x, y)
            z = h.uniform(zs + 2.5, BASSINS["tortues"]["eau"] - 1.0)
            if z < zs + 2.0:
                continue
            _co, _k, d = self.lits["tortues"][0].find((x, y, 0))
            if d < LIT or not self.occupe.libre(x, y, 2.5, 0.5):
                continue
            lot = D.Lot(f"Tortue {n + 1}", [])
            D.tortue(lot, (x, y, z), h.uniform(2.2, 3.2), h.uniform(0, 2 * math.pi), h, tangage=h.uniform(-0.2, 0.2))
            self.nageurs.append(objet_nageur(lot, Vector((x, y, z)), f"Tortue {n + 1}"))
            self.occupe.ajouter(x, y, 3.0)
            n += 1
        info(n, "tortues")
        # raies sur le sable, bancs de poissons, méduses
        lot = D.Lot("Poissons", [])
        for nom, nombre in (("baleine", 5), ("requins", 3)):
            fait = 0
            for _ in range(2000):
                if fait >= nombre:
                    break
                x, y = h.uniform(pl.x0, pl.x1), h.uniform(pl.y0, pl.y1)
                if pl.proprietaire(x, y) != nom:
                    continue
                z = self.hauteur(nom, x, y) + h.uniform(1.0, 4.0)
                if not self.libre(nom, x, y, 3.5, z + 1):
                    continue
                raie(lot, (x, y, z), h.uniform(5.0, 7.5), h.uniform(0, 2 * math.pi))
                self.occupe.ajouter(x, y, 3.5)
                fait += 1
        couleurs = {"baleine": ["C8D4DC", "A9BCC9", "C8D4DC", "FFD23F"],
                    "recif": ["FF6F91", "FFE500", "0FCFFE", "FF9400", "B98CFF", "7CF07C"],
                    "tortues": ["FFD23F", "8FD8F0"], "requins": ["C8D4DC", "9FB3C2"]}
        nombres = {"baleine": 15, "recif": 20, "tortues": 8, "requins": 9}
        for nom, nombre in nombres.items():
            fait = 0
            for _ in range(4000):
                if fait >= nombre:
                    break
                x, y = h.uniform(pl.x0, pl.x1), h.uniform(pl.y0, pl.y1)
                if pl.proprietaire(x, y) != nom or pl.profondeur(nom, x, y) < 6:
                    continue
                zs = self.hauteur(nom, x, y)
                z = h.uniform(zs + 3, min(BASSINS[nom]["eau"] - 2, zs + 18))
                p = Vector((x, y, z))
                if self.dans_tunnel(p, 5.5):
                    continue
                if nom in self.lits:
                    _co, _k, d = self.lits[nom][0].find((x, y, 0))
                    if d < LIT + 3 and z < zs + 9:
                        continue
                a = h.uniform(0, 2 * math.pi)
                grand = nom in ("baleine", "requins")
                banc_simple(lot, p, (math.cos(a), math.sin(a), 0), h.randint(14, 22) if grand else h.randint(7, 12),
                                   h.choice(couleurs[nom]), h, taille=h.uniform(0.7, 1.1) if grand else h.uniform(0.9, 1.5))
                fait += 1
        fait = 0
        for _ in range(3000):
            if fait >= 14:
                break
            x, y = h.uniform(pl.x0, pl.x1), h.uniform(pl.y0, pl.y1)
            if pl.proprietaire(x, y) != "recif" or pl.profondeur("recif", x, y) < 3:
                continue
            p = Vector((x, y, h.uniform(8, 30)))
            if self.dans_tunnel(p, 3.5):
                continue
            meduse(lot, p, h.uniform(0.9, 1.6), h.choice(["FF9AC8", "C9B6FF", "C5FAFE"]))
            fait += 1
        lot.fin()

    # --- le lagon : îlot, palmier, rayons de soleil ------------------------------------------------------
    def ilot(self):
        """Petit îlot de sable avec un palmier, au milieu de la boucle du lagon (les tortues y font la sieste)."""
        h, pl, c, so = self.hasard, self.plan, self.c, self.so
        pts = [c.centre(s) for s in range(int(so(8)), int(so(17)), 2)]
        meilleur = None
        for p in pts:
            for i in range(-10, 11):
                for j in range(-10, 11):
                    x, y = p.x + i * 2.0, p.y + j * 2.0
                    if pl.proprietaire(x, y) != "tortues":
                        continue
                    d = min(c.distance(x, y)[0] - LIT, pl.profondeur("tortues", x, y))
                    if meilleur is None or d > meilleur[0]:
                        meilleur = (d, x, y)
        d, x, y = meilleur
        r = max(2.5, min(7.0, d - 2.5))
        info(f"ilot en ({x:.0f}, {y:.0f}), rayon {r:.1f} m")
        lot = D.Lot("Ilot", [])
        eau = BASSINS["tortues"]["eau"]
        zs = self.hauteur("tortues", x, y)
        demi = (eau + 1.4 - zs) / 2 + 0.5
        lot.sphere(D.mat("FBE7C6", 0.8, 0.0, matiere="sable"), (x, y, zs - 0.5 + demi), r, echelle=(1, 1, demi / r), segments=28, anneaux=14)
        lot.sphere(D.mat("F6DDB5", 0.8, 0.0, matiere="sable"), (x, y, eau + 0.4), r * 0.7, echelle=(1, 1, 0.3), segments=24, anneaux=10)
        D.palmier(lot, (x + 0.6, y, eau + 1.0), 9.0, h)
        D.tortue(lot, (x - r * 0.5, y + r * 0.2, eau + 1.2), 1.6, 0.8, h, tangage=0.0)
        lot.fin()
        self.occupe.ajouter(x, y, r + 1)

    # --- le hall des visiteurs --------------------------------------------------------------------------
    def hall(self):
        h, pl = self.hasard, self.plan
        lot = D.Lot("Mobilier du hall", [])
        gens = D.Lot("Visiteurs", [])
        z0 = SOL_HALL
        self.ecran = D.mat("CFEFFF", 0.3, 0.2, emission=3.0, matiere="lampe")
        led = D.mat(LED, 0.3, 0.3, emission=2.0, matiere="lampe")
        interdits = []   # (centre, rayon) : gradins, accueil, boutique

        def dans_hall(p, r):
            q = Vector((p.x, p.y, 0))
            return pl.profondeur(HALL, p.x, p.y) > r and all((q - c).length > r + rc for c, rc in interdits)

        def milieu_de(pts):
            total = sum((b - a).length for a, b in zip(pts, pts[1:]))
            cumul = 0.0
            for a, b in zip(pts, pts[1:]):
                lg = (b - a).length
                if lg > 1e-6 and cumul + lg >= total / 2:
                    dn = (b - a) / lg
                    p = a.lerp(b, (total / 2 - cumul) / lg)
                    return Vector((p.x, p.y, 0)), Vector((dn.x, dn.y, 0)), sur_le_cote(a, dn)
                cumul += lg

        # la grande vitre de la baleine : l'endroit le plus proche de la piste qui a de la place derrière pour des gradins
        def place_derriere(p, dr):
            d = 0
            while d < 24:
                q = p + dr * (d + 1)
                if pl.profondeur(HALL, q.x, q.y) < 0.5 or not (pl.x0 + 2 < q.x < pl.x1 - 2 and pl.y0 + 2 < q.y < pl.y1 - 2):
                    break
                d += 1
            return d

        meilleur = None
        for nom, pts in self.tours_hall:
            if nom != "baleine":
                continue
            for a, b in zip(pts, pts[1:]):
                lg = (b - a).length
                if lg < 1e-6:
                    continue
                dn = Vector(((b - a).x / lg, (b - a).y / lg, 0))
                dr = sur_le_cote(a, dn)
                for k in range(int(lg / 2.0) + 1):
                    p = a.lerp(b, min(1.0, k * 2.0 / lg))
                    p = Vector((p.x, p.y, 0))
                    d_piste = self.c.distance(p.x, p.y)[0]
                    if meilleur is not None and d_piste >= meilleur[0]:
                        continue
                    if min(place_derriere(p + dn * u, dr) for u in (-13, 0, 13)) >= 18:
                        meilleur = (d_piste, p, dn, dr)
        if meilleur is None:
            vitres = [(sum((b - a).length for a, b in zip(pts, pts[1:])), pts) for nom, pts in self.tours_hall if nom == "baleine"]
            m, dn, dr = milieu_de(max(vitres, key=lambda v: v[0])[1])
        else:
            _d, m, dn, dr = meilleur
        info(f"grande vitre en ({m.x:.0f}, {m.y:.0f}), a {self.c.distance(m.x, m.y)[0]:.0f} m de la piste")
        self.rangs_gradins = self.gradins(lot, gens, led, m, dn, dr)
        self.vitre = (m, dn, dr)
        if self.rangs_gradins:
            interdits.append((m + dr * (6.0 + self.rangs_gradins * 1.25), 14.5))
        # l'accueil et la boutique : aux endroits les plus loin des bassins
        places = []
        for i in range(0, pl.nx + 1, 2):
            for j in range(0, pl.ny + 1, 2):
                x, y = pl.x0 + i * pl.pas, pl.y0 + j * pl.pas
                d = pl.profondeur(HALL, x, y)
                if d > 9 and x > pl.x0 + 14 and x < pl.x1 - 14 and y > pl.y0 + 14 and y < pl.y1 - 14 and dans_hall(Vector((x, y, 0)), 9):
                    places.append((d, x, y))
        places.sort(reverse=True)
        choisies = []
        for d, x, y in places:
            if all(math.hypot(x - a, y - b) > 45 for _d, a, b in choisies):
                choisies.append((d, x, y))
            if len(choisies) >= 2:
                break
        if choisies:
            _d, x, y = choisies[0]
            self.accueil(lot, Vector((x, y, z0)))
            interdits.append((Vector((x, y, 0)), 14.0))
        if len(choisies) > 1:
            _d, x, y = choisies[1]
            self.boutique(lot, Vector((x, y, z0)))
            interdits.append((Vector((x, y, 0)), 14.0))
        # des visiteurs le long des vitres (seuls ou en petits groupes), tournés vers les bassins
        debout = []
        bancs = 0
        bois, pied = D.mat("3A2E26", 0.6, 0.2, matiere="bois"), D.mat("0E131E", 0.4, 0.6, matiere="metal")
        for nom, pts in self.tours_hall:
            if BASSINS[nom]["fond"] > 5:
                continue
            cumul, prochain, prochain_banc = 0.0, h.uniform(1, 4), 12.0
            for a, b in zip(pts, pts[1:]):
                lg = (b - a).length
                if lg < 1e-6:
                    continue
                dn = (b - a) / lg
                dr = sur_le_cote(a, dn)
                while prochain <= cumul + lg:
                    p = a.lerp(b, (prochain - cumul) / lg)
                    if h.random() < 0.55:
                        base = Vector((p.x, p.y, 0)) + dr * h.uniform(1.6, 4.5)
                        for _g in range(h.choice([1, 1, 2, 2, 3])):
                            q = base + Vector((dn.x, dn.y, 0)) * h.uniform(-1.3, 1.3) + dr * h.uniform(-0.4, 0.6)
                            if not dans_hall(q, 0.8) or any((q - o).length < 0.8 for o in debout):
                                continue
                            enfant = h.random() < 0.25
                            pose = h.choice(["montre", "montre", "repos"]) if enfant else h.choice(["repos", "repos", "repos", "photo", "montre"])
                            self.visiteur(gens, Vector((q.x, q.y, z0)), cap_de(-dr) + h.uniform(-0.4, 0.4),
                                          h.uniform(1.2, 1.4) if enfant else h.uniform(1.75, 2.05), pose=pose)
                            debout.append(q)
                    prochain += h.uniform(4.0, 7.0)
                while prochain_banc <= cumul + lg:
                    p = a.lerp(b, (prochain_banc - cumul) / lg)
                    q = Vector((p.x, p.y, 0)) + dr * 9.0
                    if dans_hall(q, 3.5):
                        rot = Quaternion((0, 0, 1), cap_de(dn))
                        lot.boite(bois, Vector((q.x, q.y, z0 + 0.9)), (5.0, 1.4, 0.3), rotation=rot)
                        lot.boite(pied, Vector((q.x, q.y, z0 + 0.4)), (4.4, 1.0, 0.8), rotation=rot)
                        bancs += 1
                    prochain_banc += 26.0
                cumul += lg
        lot.fin()
        o = gens.fin()
        o.visible_shadow = True
        info(f"hall : {len(debout)} visiteurs debout, {self.rangs_gradins} rangs de gradins, {bancs} bancs")
        # panneaux suspendus au-dessus de chaque bassin
        couleurs = {"baleine": LED, "requins": "8FB3D9", "recif": "5FE0D0", "tortues": "9FE870"}
        for nom in ORDRE:
            tours = [pts for b, pts in self.tours_hall if b == nom]
            if not tours:
                continue
            pts = max(tours, key=lambda q: sum((b - a).length for a, b in zip(q, q[1:])))
            k = len(pts) // 2
            a, b = pts[k - 1], pts[k]
            dn = (b - a).normalized()
            dr = sur_le_cote(a, dn)
            p = (a + b) / 2 + dr * 3.0
            self.panneau(Vector((p.x, p.y, min(BASSINS[nom]["haut"] + 6.0, TOIT - 8))), cap_de(dn), BASSINS[nom]["titre"], couleurs[nom])

    def visiteur(self, lot, pied, cap, taille, assis=False, pose="repos"):
        """Visiteur tout simple (jambes, corps, bras, tête, cheveux) tourné vers 'cap' ; assis : 'pied' est le point du siège."""
        h, H = self.hasard, taille
        f = Vector((math.cos(cap), math.sin(cap), 0))
        l = Vector((-math.sin(cap), math.cos(cap), 0))
        z = Vector((0, 0, 1))
        rot = Quaternion((0, 0, 1), cap)
        bassin = pied + z * ((0.03 if assis else 0.47) * H)

        def P(av, lat, haut):
            return bassin + f * (av * H) + l * (lat * H) + z * (haut * H)

        haut_m, bas_m = D.mat(h.choice(HAUTS), 0.7, 0.1, matiere="tissu"), D.mat(h.choice(BAS), 0.7, 0.1, matiere="tissu")
        peau, cheveux, chaussure = D.mat(h.choice(PEAUX), 0.55, 0.1), D.mat(h.choice(CHEVEUX), 0.6, 0.1), D.mat("15151A", 0.5, 0.2)
        for s in (-1, 1):
            hanche = P(0, s * 0.06, 0.0)
            if assis:
                genou, cheville = P(0.25, s * 0.07, 0.02), P(0.27, s * 0.07, -0.22)
                lot.cone(bas_m, hanche, genou, 0.065 * H, 0.055 * H, segments=8)
                lot.cone(bas_m, genou, cheville, 0.055 * H, 0.045 * H, segments=8)
            else:
                cheville = P(0, s * 0.065, -0.44)
                lot.cone(bas_m, hanche, cheville, 0.065 * H, 0.045 * H, segments=8)
            lot.sphere(chaussure, cheville + f * (0.03 * H) - z * (0.02 * H), 0.045 * H, echelle=(1.6, 0.9, 0.6), rotation=rot,
                       segments=8, anneaux=4)
        manteau = not assis and h.random() < 0.3
        lot.cone(haut_m, P(0, 0, -0.2 if manteau else -0.02), P(0, 0, 0.31), (0.16 if manteau else 0.125) * H, 0.15 * H, segments=10)
        lot.sphere(haut_m, P(0, 0, 0.31), 0.15 * H, echelle=(0.7, 1.0, 0.42), rotation=rot, segments=10, anneaux=6)
        tete = P(0, 0, 0.415)
        lot.cone(peau, P(0, 0, 0.33), P(0, 0, 0.38), 0.035 * H, 0.035 * H, segments=6)
        lot.sphere(peau, tete, 0.075 * H, echelle=(1.0, 0.92, 1.1), segments=12, anneaux=8)
        lot.sphere(cheveux, tete - f * (0.025 * H) + z * (0.025 * H), 0.074 * H, echelle=(1.0, 0.98, 0.9), segments=12, anneaux=8)
        epaules = [P(0, s * 0.15, 0.29) for s in (-1, 1)]
        if pose == "photo":
            mains = [P(0.26, -0.035, 0.4), P(0.26, 0.035, 0.4)]
            lot.boite(self.ecran, P(0.29, 0, 0.42), (0.015 * H, 0.045 * H, 0.08 * H), rotation=rot)
        elif pose == "montre":
            mains = [P(0.03, -0.17, -0.02), P(0.24, 0.12, 0.62)]
        else:
            mains = [P(0.03, s * 0.18, -0.03) for s in (-1, 1)]
        for e, m in zip(epaules, mains):
            lot.cone(haut_m, e, m, 0.045 * H, 0.035 * H, segments=6)
            lot.sphere(peau, m, 0.035 * H, segments=6, anneaux=4)

    def gradins(self, lot, gens, led, m, dn, dr):
        """Gradins face à la grande vitre de la baleine, avec du monde assis dessus. Renvoie le nombre de rangs."""
        h, pl = self.hasard, self.plan
        rot = Quaternion((0, 0, 1), cap_de(dn))
        marches = [D.mat("161C29", 0.6, 0.2, matiere="beton"), D.mat("1B2231", 0.6, 0.2, matiere="beton")]
        largeur, prof = 26.0, 2.5
        n = 0
        for k in range(4):
            haut = 0.45 + 0.55 * k
            c0 = m + dr * (6.0 + k * prof)
            coins = [c0 + dn * (u * largeur / 2) + dr * (v * prof / 2) for u in (-1, 1) for v in (-1, 1)]
            if not all(pl.profondeur(HALL, q.x, q.y) > 0.8 and pl.x0 + 3 < q.x < pl.x1 - 3 and pl.y0 + 3 < q.y < pl.y1 - 3
                       for q in coins):
                break
            lot.boite(marches[k % 2], Vector((c0.x, c0.y, SOL_HALL + haut / 2)), (largeur, prof, haut), rotation=rot)
            avant = c0 - dr * (prof / 2 - 0.05)
            lot.boite(led, Vector((avant.x, avant.y, SOL_HALL + haut - 0.04)), (largeur - 0.4, 0.1, 0.08), rotation=rot)
            u = -largeur / 2 + h.uniform(0.6, 2.0)
            while u < largeur / 2 - 0.8:
                if h.random() < 0.45:
                    siege = c0 + dn * u - dr * (prof / 2 - 0.45)
                    self.visiteur(gens, Vector((siege.x, siege.y, SOL_HALL + haut)), cap_de(-dr) + h.uniform(-0.2, 0.2),
                                  h.uniform(1.75, 2.05), assis=True)
                u += h.uniform(1.1, 2.2)
            n += 1
        return n

    def panneau(self, p, cap, texte, couleur):
        lot = D.Lot("Panneau " + texte, [])
        rot = Quaternion((0, 0, 1), cap)
        largeur = 2.2 * len(texte) + 4
        lot.boite(D.mat("0E131E", 0.4, 0.3, matiere="metal"), p, (largeur, 0.6, 4.4), rotation=rot)
        lot.boite(D.mat(couleur, 0.4, 0.3, emission=1.5, matiere="lampe"), p + Vector((0, 0, -2.3)), (largeur, 0.7, 0.15), rotation=rot)
        for dx in (-largeur / 2 + 1, largeur / 2 - 1):
            q = p + rot @ Vector((dx, 0, 0))
            lot.cone(D.mat("1A202C", 0.4, 0.6, matiere="metal"), q + Vector((0, 0, 2.2)), Vector((q.x, q.y, TOIT)), 0.08, 0.08, segments=5)
        lot.fin()
        face = rot @ Vector((0, -1, 0))
        for sens in (-1, 1):
            f = face * sens
            t = A.etiquette(texte, p + f * 0.35 - Vector((0, 0, 1.1)), taille=2.6, hexa="DDF4FF")
            t.rotation_euler = (math.radians(90), 0, cap_de(f) + math.pi / 2)
            t.data.extrude = 0.05

    def accueil(self, lot, p):
        """Comptoir d'accueil sombre, liseré lumineux, tourniquets et le nom de l'aquarium."""
        lot.boite(D.mat("1A2233", 0.4, 0.4, matiere="bois"), p + Vector((0, 0, 1.5)), (16.0, 3.0, 3.0))
        lot.boite(D.mat("2A3346", 0.3, 0.5, matiere="pierre"), p + Vector((0, 0, 3.1)), (16.4, 3.4, 0.3))
        lot.boite(D.mat(LED, 0.4, 0.3, emission=2.0, matiere="lampe"), p + Vector((0, -1.55, 2.6)), (15.0, 0.1, 0.12))
        for k in range(5):
            q = p + Vector((-10 + 5 * k, -9.0, 0))
            lot.cone(D.mat("3A414D", 0.25, 0.9, matiere="metal"), q, q + Vector((0, 0, 2.6)), 0.6, 0.6, segments=10)
            lot.boite(D.mat("3A414D", 0.25, 0.9, matiere="metal"), q + Vector((1.2, 0, 2.0)), (2.2, 0.15, 0.15))
        o = A.etiquette("ACCUEIL", p + Vector((0, -1.6, 5.0)), taille=2.2, hexa="DDF4FF")
        o.rotation_euler = (math.radians(90), 0, 0)
        o.data.extrude = 0.05
        o = A.etiquette(NOM, p + Vector((0, 0, 14.0)), taille=4.0, hexa="DDF4FF")
        o.rotation_euler = (math.radians(90), 0, 0)
        o.data.extrude = 0.2
        lot.boite(D.mat("0E131E", 0.4, 0.3, matiere="metal"), p + Vector((0, 0.5, 15.4)), (62.0, 0.6, 7.0))
        lot.boite(D.mat(LED, 0.4, 0.3, emission=1.5, matiere="lampe"), p + Vector((0, 0.2, 11.8)), (62.0, 0.5, 0.15))
        for dx in (-29, 29):
            lot.cone(D.mat("1A202C", 0.4, 0.6, matiere="metal"), p + Vector((dx, 0.5, 18.9)), p + Vector((dx, 0.5, TOIT - SOL_HALL)), 0.1, 0.1, segments=5)

    def boutique(self, lot, p):
        """Boutique : étagères sombres pleines de peluches (baleines, requins, tortues, poissons-globes)."""
        h = self.hasard
        etagere = D.mat("1E2433", 0.4, 0.3, matiere="metal")
        for k in range(3):
            q = p + Vector((-12 + 12 * k, 0, 0))
            lot.boite(etagere, q + Vector((0, 0, 3.0)), (9.0, 2.4, 6.0))
            for niveau in (2.2, 4.4, 6.6):
                lot.boite(D.mat("FFE6BF", 0.3, 0.0, emission=1.5, matiere="lampe"), q + Vector((0, -1.0, niveau - 0.15)), (8.6, 0.3, 0.06))
                for i in range(4):
                    r = h.uniform(0.6, 0.9)
                    m = D.mat(h.choice(["3D6FD6", "7E8C99", "2E9E62", A.JAUNE, "FF6F91"]), 0.6, 0.1, matiere="papier")
                    lot.sphere(m, q + Vector((-3.2 + i * 2.1, -1.3, niveau + r * 0.5)), r, echelle=(1.3, 1, 1), segments=12, anneaux=6)
        o = A.etiquette("BOUTIQUE", p + Vector((0, -1.5, 9.5)), taille=2.4, hexa="DDF4FF")
        o.rotation_euler = (math.radians(90), 0, 0)
        o.data.extrude = 0.05

    # --- éléments de jeu ----------------------------------------------------------------------------------
    def cerceau(self):
        """Cerceau à moitié dans l'eau du lagon : on le traverse en surfant à la surface."""
        c = self.c
        s = self.so(11)
        plat = sens_plat(c, s)
        centre = c.position(s, 0)
        centre.z = BASSINS["tortues"]["eau"] + 1.5
        R = 5.5
        lot = D.Lot("Cerceau du lagon", [])
        lot.tore(D.mat(A.ORANGE, 0.25, 0.6, emission=1.5, matiere="plastique"), centre, R, 0.7, direction=plat, segments=(48, 12))
        jaune = D.mat(A.JAUNE, 0.25, 0.6, emission=1.5, matiere="plastique")
        e1, e2 = c.normale(s), Vector((0, 0, 1))
        for k in range(10):
            a = 2 * math.pi * k / 10
            p1 = centre + (e1 * math.cos(a - 0.14) + e2 * math.sin(a - 0.14)) * R
            p2 = centre + (e1 * math.cos(a + 0.14) + e2 * math.sin(a + 0.14)) * R
            lot.cone(jaune, p1, p2, 0.75, 0.75, segments=16)
        lot.fin()
        return centre, plat, R

    def bouees(self):
        """Bouées le long de la piste dans le lagon (on voit où passer à la surface)."""
        c, W = self.c, self.c.largeur
        lot = D.Lot("Bouees du lagon", [])
        couleurs = [A.ORANGE, "FF6F91", A.CYAN, A.VIOLET]
        eau = BASSINS["tortues"]["eau"]
        s, k = self.s_A1 + 16, 0
        while s < self.s_B0 - 8:
            for cote in (-1, 1):
                p = c.position(s, cote * (W / 2 + 2.0))
                D.bouee_anneau(lot, (p.x, p.y, eau + 0.05), 0.8, couleurs[k % 4])
            s, k = s + 10, k + 1
        lot.fin()

    # --- éclairage du jeu (cuit dans Unity : ConstructeurEclairage) -------------------------------------
    def profondeur(self, x, y, z):
        """Mètres d'eau au-dessus d'un point du décor (0 au sec) : le jeu y dessine les caustiques et teinte la lumière.
        Dans un tunnel (plancher, murets, arceaux) : < 0, caustiques mais pas d'absorption (la lumière vient des lampes du
        tunnel)."""
        p = Vector((x, y, z))
        for cy in self.cylindres:
            _co, i, d = cy.arbre.find(p)
            if d < R_VERRE + 0.05 and cy.dedans(p, R_VERRE + 0.05 - cy.rayon):
                return -5.0
        nom = self.plan.proprietaire(x, y)
        if nom == HALL:
            return 0.0
        return max(0.0, BASSINS[nom]["eau"] - z)

    def eclairage_jeu(self):
        """Section « eclairage » du JSON : soleil par la verrière, lampes dans les bassins (à mi-hauteur, loin des tunnels et
        des vitres : une lampe cuite trop près d'une surface la brûle), lampes dans les tunnels, sondes de reflets."""
        pl, c = self.plan, self.c
        # lampes presque blanches : le bleu de l'eau, c'est l'absorption du shader du décor et la brume ; une lampe bleue
        # teintait aussi les persos (le poisson-globe sortait kaki)
        couleurs = {"baleine": "FFF4E6", "requins": "F4F7FF", "recif": "FFF8EC", "tortues": "FFF3DC"}
        lampes = []
        # Unity (pipeline intégré) cuit les lampes avec l'atténuation « legacy » 1 / (1 + 25 d² / portée²) : très plate, une
        # lampe qui porte loin éclaire presque autant à 30 m qu'à 10 m. Portée courte (un peu plus que la hauteur d'eau), et la
        # force de chaque bassin est calculée pour que le sable reçoive LUMIERE_SABLE en lumière directe (les rebonds
        # s'ajoutent). Avec 4,5 et des portées de 70 m, les sondes montaient à 10-20 (l'égout est vers 1).
        # Et le projet compte l'intensité des lumières en gamma (GraphicsSettings : m_LightsUseLinearIntensity à 0, à ne pas
        # changer : les autres circuits sont réglés comme ça) : Unity l'élève à la puissance 2,2. On écrit donc force^(1/2,2).
        LUMIERE_SABLE = 0.9

        def gamma(force):
            return round(force ** (1 / 2.2), 3)

        def recue(lps, q, portee):
            total = 0.0
            for lp in lps:
                v = lp - q
                d = v.length
                if d < portee:
                    total += max(0.0, v.z / max(d, 1e-3)) / (1 + 25 * (d / portee) ** 2)
            return total

        for nom in ("baleine", "requins", "recif"):
            fond, eau = BASSINS[nom]["fond"], BASSINS[nom]["eau"]
            z = eau - 4.0      # sous la surface : la lumière des rampes du plafond, qui traverse l'eau
            pas = 16.0
            portee = (z - fond) + 12.0
            ici = []
            for i in range(int((pl.x1 - pl.x0) / pas) + 1):
                for j in range(int((pl.y1 - pl.y0) / pas) + 1):
                    x, y = pl.x0 + pas / 2 + i * pas, pl.y0 + pas / 2 + j * pas
                    if pl.proprietaire(x, y) != nom or pl.profondeur(nom, x, y) < 5.0:
                        continue
                    if nom == "baleine" and self.champ_rocaille(x, y) > -3.0:
                        continue
                    p = Vector((x, y, z))
                    if any(cy.arbre.find(p)[2] < R_OUT + 2.5 for cy in self.cylindres):
                        continue
                    ici.append(p)
            # la piste d'abord : une lampe au-dessus d'elle partout où la grille n'en a pas mis à moins de 12 m (le départ, entre
            # la rocaille et la vitre, restait dans le noir)
            s = 0.0
            while s < c.longueur:
                q = c.centre(s)
                if pl.proprietaire(q.x, q.y) == nom and not self.dans_tunnel(Vector((q.x, q.y, q.z + 3.0)), 1.0):
                    p = Vector((q.x, q.y, z))
                    if all((Vector((l.x, l.y, 0)) - Vector((q.x, q.y, 0))).length > 12.0 for l in ici) \
                            and (nom != "baleine" or self.champ_rocaille(q.x, q.y) < -3.0) \
                            and not any(cy.arbre.find(p)[2] < R_OUT + 2.5 for cy in self.cylindres):
                        ici.append(p)
                s += 4.0
            # force : moyenne de la lumière reçue par le sable sous les lampes (là où il y en a)
            mesures = [recue(ici, Vector((q.x + dx, q.y + dy, fond)), portee) for q in ici for dx, dy in ((0, 0), (pas / 2, pas / 2))]
            force = LUMIERE_SABLE / max(1e-3, sum(mesures) / max(1, len(mesures)))
            force = min(force, 8.0)
            for p in ici:
                lampes.append({"position": [round(p.x, 2), round(p.y, 2), round(p.z, 2)], "couleur": couleurs[nom],
                               "intensite": gamma(force), "portee": round(portee, 1)})
            info(f"eclairage : {len(ici)} lampes dans le bassin {nom}, force {force:.2f}, portee {portee:.0f} m")
        for tu in self.tunnels:
            s = tu.debut + 5.0
            while s < tu.fin - 3.0:
                p = axe(c, s) + E.cadre(c, s)[2] * 3.0
                lampes.append({"position": [round(p.x, 2), round(p.y, 2), round(p.z, 2)], "couleur": "FFF6EA", "intensite": gamma(2.0),
                               "portee": 16.0})
                s += 12.0
        # sondes de reflets : chaque bassin, des tronçons de tunnel, le hall
        sondes = []
        for nom in ORDRE:
            xs, ys = [], []
            for i in range(pl.nx + 1):
                for j in range(pl.ny + 1):
                    if pl.champs[nom][i][j] <= 0:
                        xs.append(pl.x0 + i * pl.pas)
                        ys.append(pl.y0 + j * pl.pas)
            fond, eau = BASSINS[nom]["fond"], BASSINS[nom]["eau"]
            bmin, bmax = [min(xs), min(ys), fond - 2.0], [max(xs), max(ys), BASSINS[nom]["haut"] + 4.0]
            centre = [(bmin[0] + bmax[0]) / 2, (bmin[1] + bmax[1]) / 2, (fond + eau) / 2]
            sondes.append({"centre": centre, "min": bmin, "max": bmax, "boite": True, "importance": 1})
        for tu in self.tunnels:
            k = max(1, int(round((tu.fin - tu.debut) / 40.0)))   # une sonde (cubemap HDR) tous les 40 m : la mémoire de la borne
            for i in range(k):
                a, b = tu.debut + (tu.fin - tu.debut) * i / k, tu.debut + (tu.fin - tu.debut) * (i + 1) / k
                pts = [axe(c, a + (b - a) * q / 6) for q in range(7)]
                r = R_VERRE + 0.5
                bmin = [min(p.x for p in pts) - r, min(p.y for p in pts) - r, min(p.z for p in pts) - r]
                bmax = [max(p.x for p in pts) + r, max(p.y for p in pts) + r, max(p.z for p in pts) + r]
                m = axe(c, (a + b) / 2)
                sondes.append({"centre": [m.x, m.y, m.z], "min": bmin, "max": bmax, "boite": True, "importance": 2})
        sondes.append({"centre": [(pl.x0 + pl.x1) / 2, (pl.y0 + pl.y1) / 2, 6.0], "min": [pl.x0, pl.y0, SOL_HALL],
                       "max": [pl.x1, pl.y1, TOIT], "boite": True, "importance": 0})
        arrondir = lambda v: [round(x, 2) for x in v]
        for o in sondes:
            for cle in ("centre", "min", "max"):
                o[cle] = arrondir(o[cle])
        soleil = (Euler((math.radians(14), math.radians(6), math.radians(160))).to_matrix() @ Vector((0, 0, -1))).normalized()
        return {
            "soleil": {"direction": [round(soleil.x, 4), round(soleil.y, 4), round(soleil.z, 4)], "couleur": "FFE7C2", "intensite": gamma(2.6)},
            "ciel": "B8D4EE",
            "lampes": lampes,
            "sondes": sondes,
            # lumière absorbée par mètre d'eau (r, g, b) : les grands bassins en bas, le lagon (moins profond, turquoise) au-dessus
            "absorption": {"bas": [0.06, 0.022, 0.012], "haut": [0.075, 0.016, 0.02], "separation": 18.0},
        }

    def construire(self):
        self.transparents = []
        collision = D.Lot("Collision", [D.mat("FF00FF", 0.5, 0.0)])
        self.preparer_sol()
        self.plan = Plan(self, 3.0 if EXPORT else 2.0)
        self.sols()
        self.piste()
        self.murs(collision)
        info("murs")
        for tu in self.tunnels:
            self.tunnel(tu, collision)
        info("tunnels")
        self.rocaille(collision)
        info("rocaille")
        self.eaux()
        self.batiment(collision)
        info("batiment")
        self.decor_bassins()
        with MatiereParDefaut("plastique"):
            self.ilot()
        self.hall()   # avant les animaux : la baleine se place le long de la grande vitre
        with MatiereParDefaut("plastique"):
            self.animaux()
        info("hall")
        NL.NOM = NOM
        avant, D.MATIERE_DEFAUT = D.MATIERE_DEFAUT, "plastique"
        NL.depart(self.c, rayon=ARCHE_RAYON, decalage=ARCHE_DECALAGE, epaisseur=ARCHE_EPAISSEUR)
        so = self.so
        self.liste_anneaux = [(so(40), 3.0, 0.0), (so(65), DECAL, 0.0), (so(7), 3.0, 0.0)]
        NL.anneaux_turbo(self.c, self.liste_anneaux)
        self.cerceau_jeu = self.cerceau()
        self.bouees()
        eau_t = BASSINS["tortues"]["eau"]
        self.lignes_perles = [(so(30), -3.0, 1.3), (so(34), 3.0, 1.3), (so(38), -2.5, 1.3), (so(43), 2.5, 1.3), (so(49), 0.0, 1.3),
                              (so(57), 0.0, 1.3), (so(62), 0.0, 1.3), (so(70), 0.0, 1.3), (so(5), -3.0, 1.3), (so(9), 3.0, 1.3),
                              (so(14), 0.0, None), (so(20), 0.0, 1.3), (so(22), 3.0, 1.3)]
        self.lignes_perles = [(s, u, hh if hh is not None else eau_t + 0.3 - self.c.centre(s).z) for s, u, hh in self.lignes_perles]
        NL.perles(self.c, self.lignes_perles)
        D.MATIERE_DEFAUT = avant
        o = collision.fin(lisse=False)
        o["perso"] = "collision"
        o.hide_render = True
        self.collision = o
        info("jeu", len(o.data.polygons), "faces de collision")
        if EXPORT:   # enseignes : des lettres moins découpées (48 000 triangles de texte sinon), on ne les voit qu'à travers les vitres
            for o in bpy.context.scene.objects:
                if o.type == "FONT":
                    o.data.resolution_u = 3


# ---------------------------------------------------------------------------
# Export vers Unity
# ---------------------------------------------------------------------------
TRANSPARENTS = {"Eau baleine": ("1F74AE", 0.7), "Eau requins": ("1B6299", 0.7), "Eau tortues": ("1F98B8", 0.82),
                "Eau recif": ("2389B5", 0.7), "Verre bassins": ("DDF6FF", 0.1), "Verre tunnel des requins": ("E6FBFF", 0.12),
                "Verre tunnel du recif": ("F2E8FF", 0.12), "Verre verriere": ("DDF6FF", 0.3)}


def exporter(niv, dossier):
    import export_unity as X
    c = niv.c
    X.PROFONDEUR = niv.profondeur
    scene = bpy.context.scene
    speciaux = []
    for obj in niv.transparents:
        hexa, alpha = TRANSPARENTS[obj.name]
        couleur = A.couleur(hexa)[:3] + (alpha,)
        NL.colorer_sommets(obj, lambda i, co, couleur=couleur: couleur)
        X.un_seul_materiau(obj)
        speciaux.append(obj)
    collision = niv.collision
    X.un_seul_materiau(collision)
    exclus = {"Perles"}
    autres = [o for o in scene.objects if o.type in ("MESH", "CURVE", "FONT") and o not in speciaux and o is not collision
              and o.name not in exclus and o.get("perso") not in ("rayon", "brume")]
    prets = X.preparer(autres)
    a_part = [o for o in prets if o.get("perso") == "nageur"]
    # Découpe en carreaux de 80 m : seulement les objets lourds (visiteurs, décor des bassins, poissons, plus de 15 000
    # triangles). Le sol du hall, le plafond, les socles, les montants, le sable et les balises (5 000 à 12 000 triangles
    # chacun) restent d'un seul tenant : découpés, ils coûtaient 5 à 8 dessins chacun pour presque rien d'évité (mesuré le
    # 2026-12-18 : 118 dessins en moyenne par image contre 80 à l'égout). Les eaux et les verres restent découpés au seuil
    # habituel : un verre d'un seul tenant serait trié comme un seul objet transparent contre les eaux.
    objets = X.decouper([o for o in prets if o not in a_part], taille=80.0, minimum=DECOUPE_MINIMUM) \
        + X.decouper(speciaux + [collision], taille=80.0) + a_part
    X.uv_lightmap([o for o in objets if o.get("perso") != "nageur"])   # les animaux bougent : éclairés par les sondes
    print(f"DECOUPE -> {len(objets)} objets", flush=True)
    X.exporter_fbx(objets, os.path.join(dossier, "Modeles", "Niveaux", FICHIER + ".fbx"))

    def v(p):
        return [round(p[0], 3), round(p[1], 3), round(p[2], 3)]

    centre, direction, rayon = niv.cerceau_jeu
    so, L = niv.so, c.longueur
    donnees = {
        "nom": NOM,
        "repere": "Blender (x, y, z), z vers le haut ; fond des bassins z = 0, surface du lagon z = 27.5",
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
        # par point du tracé : hauteur de l'eau et milieu (0 baleine, 1 tunnel des requins, 2 lagon, 3 tunnel du récif)
        "surfaces": [round(niv.surface(i * c.pas), 2) for i in range(c.n)],
        "milieux": [niv.milieu(i * c.pas) for i in range(c.n)],
        "ambiances": [
            # (brume plus profonde depuis l'éclairage cuit : les eaux claires d'avant faisaient un voile laiteux)
            {"nom": "baleine", "eau": "1D6CA6", "densite": 0.019, "air": "E9E2F6", "densite_air": 0.002},
            {"nom": "tunnel des requins", "eau": "2580B6", "densite": 0.015, "air": "BFD7E6", "densite_air": 0.004},
            {"nom": "lagon", "eau": "27A2B6", "densite": 0.015, "air": "F3EEFF", "densite_air": 0.0015},
            {"nom": "tunnel du recif", "eau": "278BAE", "densite": 0.015, "air": "BFD7E6", "densite_air": 0.004},
        ],
        # courants (m/s le long de la piste) : les tapis roulants des tunnels ; la baleine qui souffle pousse dans sa boucle
        "courants": [
            {"debut": round(niv.s_A0 + 6, 1), "fin": round(niv.s_A1 - 4, 1), "force": 3.0, "chasse": False},
            {"debut": round(niv.s_B0 + 4, 1), "fin": round(niv.s_B1 - 4, 1), "force": 3.0, "chasse": False},
            {"debut": round(so(33), 1), "fin": round(so(46), 1), "force": 9.0, "chasse": True},
        ],
        "chasse": {"periode": 24.0, "duree": 4.5, "annonce": "LA BALEINE SOUFFLE !"},
        "eclairage": niv.eclairage_jeu(),
    }
    chemin = os.path.join(dossier, "Donnees", FICHIER + ".json")
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(donnees, f)
    info("export", chemin)


# ---------------------------------------------------------------------------
# Vues
# ---------------------------------------------------------------------------
def brume(nom, morceaux, z0, z1, hexa, densite, lueur=0.0):
    """Volume d'eau trouble qui a la forme du bassin (pour les rendus)."""
    lot = D.Lot("Brume " + nom, [])
    m = bpy.data.materials.new("Brume " + nom)
    try:
        m.use_nodes = True
    except Exception:
        pass
    m.node_tree.nodes.clear()
    sortie = m.node_tree.nodes.new("ShaderNodeOutputMaterial")
    volume = m.node_tree.nodes.new("ShaderNodeVolumePrincipled")
    volume.inputs["Color"].default_value = A.couleur(hexa)
    volume.inputs["Density"].default_value = densite
    volume.inputs["Anisotropy"].default_value = 0.3
    if lueur > 0:
        volume.inputs["Emission Color"].default_value = A.couleur("1F72BE")
        volume.inputs["Emission Strength"].default_value = lueur
    m.node_tree.links.new(volume.outputs["Volume"], sortie.inputs["Volume"])
    morceaux_, bords = morceaux
    for pts in morceaux_:
        E.face_vers(lot, m, [Vector((p.x, p.y, z1)) for p in pts], (0, 0, 1))
        E.face_vers(lot, m, [Vector((p.x, p.y, z0)) for p in pts], (0, 0, -1))
    for a, b in bords:
        d = b - a
        E.face_vers(lot, m, [Vector((a.x, a.y, z0)), Vector((b.x, b.y, z0)), Vector((b.x, b.y, z1)), Vector((a.x, a.y, z1))],
                    Vector((d.y, -d.x, 0)))
    o = lot.fin(lisse=False)
    o["perso"] = "brume"
    return o


def main():
    global EXPORT
    args = sys.argv[sys.argv.index("--") + 1:]
    dossier = os.path.abspath(args[0])
    vues = args[1].split(",") if len(args) > 1 and args[1] else ["plan", "aerienne", "depart", "vitre", "dedans", "requins",
                                                                  "tortues", "recif"]
    rapide = "rapide" in args[2:]
    EXPORT = "export" in vues
    if EXPORT:
        D.QUALITE = 0.5
    os.makedirs(dossier, exist_ok=True)
    hasard = random.Random(2027)
    scene = A.nouvelle_scene()
    D.vider_cache()
    A.debut("decor")
    niv = Niveau(hasard)
    c = niv.c
    niv.verifier()
    if vues == ["verif"]:
        niv.preparer_sol()
        niv.plan = Plan(niv, 2.0)
        return
    niv.construire()
    if EXPORT:
        exporter(niv, dossier)
        return

    pl = niv.plan
    monde = bpy.data.worlds.new("Hall")
    scene.world = monde
    try:
        monde.use_nodes = True
    except Exception:
        pass
    monde.node_tree.nodes.clear()
    fond = monde.node_tree.nodes.new("ShaderNodeBackground")
    fond.inputs["Color"].default_value = A.couleur("0B1426")
    fond.inputs["Strength"].default_value = 0.35
    monde.node_tree.links.new(fond.outputs["Background"], monde.node_tree.nodes.new("ShaderNodeOutputWorld").inputs["Surface"])
    # le soleil n'entre que par la verrière du lagon : le toit et les murs du bâtiment font de l'ombre
    soleil = NL.soleil(scene)
    soleil.rotation_euler = (math.radians(25), math.radians(8), math.radians(160))
    soleil.data.energy = 3.2
    for o in scene.objects:
        if o.get("perso") in ("toit", "mur") and not o.name.startswith("Verre"):
            o.visible_shadow = True
    # des projecteurs au-dessus des bassins (comme les rampes d'éclairage des vrais aquariums)
    n_spots = 0
    for i in range(int((pl.x1 - pl.x0) / 26) + 1):
        for j in range(int((pl.y1 - pl.y0) / 26) + 1):
            x, y = pl.x0 + 13 + i * 26, pl.y0 + 13 + j * 26
            nom = pl.proprietaire(x, y)
            if nom in ("baleine", "requins", "recif") and pl.profondeur(nom, x, y) > 4:
                lumiere = bpy.data.lights.new("Projecteur", "SPOT")
                lumiere.energy = 26000.0
                lumiere.spot_size = math.radians(85)
                lumiere.spot_blend = 0.6
                lumiere.color = A.couleur("CFEAFF")[:3]
                lumiere.shadow_soft_size = 2.0
                o = bpy.data.objects.new("Projecteur", lumiere)
                o.location = (x, y, TOIT - 4.0)
                scene.collection.objects.link(o)
                n_spots += 1
    info(n_spots, "projecteurs")
    v = niv.verriere
    coins = [v.matrix_world @ Vector(b) for b in v.bound_box]
    vx0, vx1 = min(p.x for p in coins), max(p.x for p in coins)
    vy0, vy1 = min(p.y for p in coins), max(p.y for p in coins)
    ciel = D.Lot("Ciel", [D.mat("8CC8F2", 0.5, 0.0, emission=1.2)])
    marge = 120.0
    ciel.face(ciel.materiaux[0], [Vector((vx0 - marge, vy0 - marge, TOIT + 60)), Vector((vx1 + marge, vy0 - marge, TOIT + 60)),
                                  Vector((vx1 + marge, vy1 + marge, TOIT + 60)), Vector((vx0 - marge, vy1 + marge, TOIT + 60))])
    o = ciel.fin(lisse=False)
    o.visible_shadow = False
    o["perso"] = "toit"
    lumiere = bpy.data.lights.new("Jour", "AREA")
    lumiere.shape, lumiere.size, lumiere.size_y = "RECTANGLE", vx1 - vx0, vy1 - vy0
    lumiere.energy = 9000.0
    lumiere.color = A.couleur("D8ECFF")[:3]
    o = bpy.data.objects.new("Jour", lumiere)
    o.location = ((vx0 + vx1) / 2, (vy0 + vy1) / 2, TOIT - 1.5)
    scene.collection.objects.link(o)
    # eau trouble qui brille un peu (les bassins éclairent le hall)
    brumes = {"baleine": ("4FA8E0", 0.013, 0.018), "requins": ("4A9CD8", 0.014, 0.018), "tortues": ("6FD6E0", 0.005, 0.0),
              "recif": ("55B8E0", 0.012, 0.018)}
    for nom in ORDRE:
        hexa, densite, lueur = brumes[nom]
        brume(nom, niv.morceaux[nom], BASSINS[nom]["fond"] - 4.0, BASSINS[nom]["eau"], hexa, densite, lueur)
    for attribut, valeur in (("volumetric_start", 0.5), ("volumetric_end", 450.0), ("volumetric_tile_size", "8"),
                             ("volumetric_samples", 64), ("volumetric_light_clamp", 0.0), ("use_volumetric_shadows", True),
                             ("volumetric_shadow_samples", 16)):
        try:
            setattr(scene.eevee, attribut, valeur)
        except Exception:
            pass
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
    caches = {"toit": [o for o in scene.objects if o.get("perso") == "toit"],
              "mur": [o for o in scene.objects if o.get("perso") == "mur"],
              "brume": [o for o in scene.objects if o.get("perso") == "brume"],
              "eau": [o for o in scene.objects if o.name.startswith("Eau ")]}

    def montrer(quoi, oui):
        for o in caches[quoi]:
            o.hide_render = not oui

    def rendre(nom):
        A.rendre(scene, os.path.join(dossier, nom))
        info("rendu", nom)

    def peloton(s0, hauteur=1.31, niveau=None):
        for nom, ds, u, roulis in NL.PLACEMENT:
            E.poser(groupes[nom], nom, c, s0 + ds, u, roulis, niveau=niveau, hauteur=hauteur)

    if "plan" in vues:
        montrer("toit", False)
        montrer("brume", False)
        montrer("eau", False)
        peloton(10.0)
        cam_d.type, cam_d.ortho_scale = "ORTHO", max(pl.x1 - pl.x0, (pl.y1 - pl.y0) * 16 / 9) * 1.01
        cam.location = ((pl.x0 + pl.x1) / 2, (pl.y0 + pl.y1) / 2, 400)
        cam.rotation_euler = (0, 0, 0)
        rendre("plan.png")
        montrer("brume", True)
        montrer("eau", True)
        montrer("toit", True)

    if "aerienne" in vues:
        montrer("toit", False)
        montrer("brume", False)
        montrer("mur", False)
        montrer("eau", False)
        fond.inputs["Strength"].default_value = 2.0
        peloton(10.0)
        cam_d.type, cam_d.lens = "PERSP", 24
        NL.viser(cam, Vector((pl.x1 + 40, pl.y0 - 120, 190)), Vector(((pl.x0 + pl.x1) / 2, (pl.y0 + pl.y1) / 2 + 5, 0)))
        rendre("vue_aerienne.png")
        montrer("brume", True)
        montrer("mur", True)
        montrer("toit", True)
        montrer("eau", True)
        fond.inputs["Strength"].default_value = 0.35

    m, dn, dr = niv.vitre
    s_vitre = c.distance(m.x, m.y)[1] * c.pas
    if "vitre" in vues:
        # depuis le haut des gradins, derrière les visiteurs : la grande vitre de la baleine (comme sur la photo)
        peloton(s_vitre)
        rangs = max(1, niv.rangs_gradins)
        q = m + dr * (6.0 + rangs * 2.5 - 0.6)
        cam_d.type, cam_d.lens = "PERSP", 18
        NL.viser(cam, Vector((q.x, q.y, SOL_HALL + 0.45 + 0.55 * (rangs - 1) + 1.6)), Vector((m.x - dr.x * 12, m.y - dr.y * 12, 6.0)))
        rendre("vue_vitre.png")

    if "dedans" in vues:
        # dans le bassin de la baleine : les coureurs passent devant la vitre, les visiteurs regardent
        peloton(s_vitre - 8)
        vers = (m - c.centre(s_vitre)).normalized()
        q = c.centre(s_vitre - 22) - Vector((vers.x, vers.y, 0)) * 3.0
        cam_d.type, cam_d.lens = "PERSP", 26
        NL.viser(cam, Vector((q.x, q.y, q.z + 4.0)), Vector((m.x + dr.x * 2, m.y + dr.y * 2, 3.0)))
        rendre("vue_dedans.png")

    if "depart" in vues:
        peloton(-30.0)
        cam_d.type, cam_d.lens = "PERSP", 22
        q, cible = c.position(-50, 2.5), c.position(10, -1.0)
        NL.viser(cam, Vector((q.x, q.y, q.z + 5.0)), Vector((cible.x, cible.y, cible.z + 7.0)))
        rendre("vue_depart.png")

    if "requins" in vues:
        s0 = so(64)
        peloton(s0)
        cam_d.type, cam_d.lens = "PERSP", 20
        NL.viser(cam, axe(c, s0 - 10) - Vector((0, 0, 0.5)), axe(c, s0 + 18) - Vector((0, 0, 1.5)))
        rendre("vue_requins.png")

    if "tortues" in vues:
        s0 = so(9)
        eau = BASSINS["tortues"]["eau"]
        peloton(s0, niveau=eau)
        cam_d.type, cam_d.lens = "PERSP", 22
        q, cible = c.position(s0 - 16, 2.5), c.position(s0 + 30, -2.0)
        NL.viser(cam, Vector((q.x, q.y, eau + 3.0)), Vector((cible.x, cible.y, eau + 3.5)))
        rendre("vue_tortues.png")

    if "sortie" in vues:
        s0 = niv.s_A1 - 30
        peloton(s0 + 8)
        cam_d.type, cam_d.lens = "PERSP", 20
        NL.viser(cam, axe(c, s0) + Vector((0, 0, 1.5)), axe(c, s0 + 30) + Vector((0, 0, 0.5)))
        rendre("vue_sortie.png")

    if "entree" in vues:   # l'entrée du tunnel des requins, depuis le bassin de la baleine
        s0 = niv.tunnels[0].debut - 16
        peloton(s0 + 9)
        cam_d.type, cam_d.lens = "PERSP", 22
        NL.viser(cam, c.position(s0, 0, 4.5), axe(c, s0 + 22) + Vector((0, 0, -1.0)))
        rendre("vue_entree.png")

    if "recif" in vues:
        s0 = so(20)
        peloton(s0)
        cam_d.type, cam_d.lens = "PERSP", 20
        NL.viser(cam, axe(c, s0 - 10) - Vector((0, 0, 0.3)), axe(c, s0 + 18) - Vector((0, 0, 2.0)))
        rendre("vue_recif.png")


if __name__ == "__main__":
    main()
