# Circuit "Tout à l'égout" : course dans des toilettes géantes et dans les égouts en dessous
# (tracé fait à l'élastique : Tracé/IMG_9645.jpg).
# On part dans le canal des égouts, on remonte par un tuyau de cuivre qui crache dans la cuvette, on fait le tour
# de la cuvette, on plonge dans le siphon, on passe dans le tuyau en S derrière les toilettes, puis on redescend
# dans les égouts. Le tracé se croise deux fois : là, les tuyaux passent l'un au-dessus de l'autre.
#   blender.exe -b -P niveau_egouts.py -- <dossier de sortie> [plan,aerienne,cuvette,chute,egout,tuyau] [rapide]
#   blender.exe -b -P niveau_egouts.py -- <Assets/Plouf du projet Unity> export
# Repère Blender (z vers le haut) : eau des égouts z = 0, sol de la salle de bain z = 14, eau de la cuvette z = 24.
# Les tuyaux sont pleins d'eau : on y nage dans tous les sens.
import json
import math
import os
import random
import sys
import time

import bpy
from mathutils import Matrix, Quaternion, Vector, kdtree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atelier as A  # noqa: E402
import decor as D  # noqa: E402
import niveau_lagon as NL  # noqa: E402
import seabob as S  # noqa: E402

NOM = "TOUT À L'ÉGOUT"
FICHIER = "tout_a_l_egout"
LARGEUR = 16.0
K = 0.16                       # mètres par pixel de la photo (2000 x 1500)
CENTRE_PX = (1265, 640)        # centre de la cuvette sur la photo -> origine
EAU_EGOUT, SOL, EAU_CUVETTE = 0.0, 14.0, 24.0
SURFACE_TUYAU = 1000.0         # les tuyaux sont pleins : la surface est très haut
DECAL, R_IN, R_OUT = 4.0, 8.0, 9.0   # axe des tuyaux au-dessus de la piste, rayon intérieur, rayon extérieur
BEC = 8.0                      # le tuyau de cuivre sort de la paroi de la cuvette en bec, sur BEC m le long de la piste
# canal des égouts (coupe) : chenal, quais, murs, voûte
CHENAL, QUAI, FOND_CANAL, Z_QUAI, Z_MUR, VOUTE = 10.0, 13.0, -6.0, 1.5, 4.0, 9.0
# salle de bain
MURS = (-125.0, 175.0, -150.0, 165.0)  # x min, x max, y min, y max
PLAFOND = 240.0
# soleil qui entre par la fenêtre (direction où va la lumière) : une grande tache dorée sur le sol et la cuvette
SOLEIL = Vector((-0.35, -0.75, -0.56)).normalized()
# gerbes : les tuyaux pleins qui débouchent à l'air crachent leur eau (balistique : la gerbe s'élargit un peu en tombant)
GRAVITE, ETALEMENT = 9.81, 0.12

# tracé relevé sur la photo, dans l'ordre du tour (pixels), et hauteur de la piste à chaque point
TRACE_PX = [(480, 625), (598, 648), (700, 715), (850, 778), (945, 730), (1005, 600), (1065, 495), (1200, 448), (1390, 402),
            (1458, 455), (1472, 600), (1452, 800), (1380, 880), (1270, 880), (1160, 790), (1060, 660), (1005, 600), (900, 545),
            (770, 518), (665, 538), (608, 585), (598, 648), (612, 780), (705, 895), (800, 995), (770, 1110), (600, 1110),
            (440, 1010), (340, 860), (330, 720), (400, 640)]
HAUTEURS = [0.0, 4.0, 10.0, 20.0, 26.0, 25.0, 23.6, 23.6, 23.6, 23.6, 23.6, 23.6, 23.6, 23.6, 22.0, 12.0, 6.0, 12.0, 19.0,
            24.0, 27.0, 29.0, 25.0, 14.0, 5.0, 1.0, -1.0, -1.0, -1.0, -1.0, -1.0]
DEPART = 27   # la ligne de départ est dans le canal (point 27 de la photo)
# croisements : 1 (tuyau de cuivre, sous le sol) / 21 (tuyau en S, en l'air) ; 5 (on vole dans la cuvette) / 16 (siphon)

# coupe de la cuvette : (rayon relatif, z) ; 1.0 = ligne d'eau. Intérieur, lèvre du bord, puis pied jusqu'au sol.
INTERIEUR = [(0.0, 12.0), (0.12, 12.2), (0.25, 12.8), (0.38, 13.8), (0.5, 15.0), (0.6, 16.3), (0.7, 17.9), (0.8, 19.7),
             (0.88, 21.4), (0.94, 22.8), (0.98, 23.6), (1.0, 24.0), (1.025, 25.6), (1.05, 27.6), (1.08, 30.3), (1.11, 33.2),
             (1.135, 36.0), (1.155, 38.3), (1.17, 40.0)]
LEVRE = [(1.19, 41.0), (1.22, 41.4), (1.25, 41.0), (1.27, 40.0)]
PIED = [(1.29, 37.0), (1.30, 32.0), (1.27, 26.5), (1.17, 21.5), (1.02, 17.8), (0.9, 15.4), (0.86, SOL)]
PROFIL = INTERIEUR + LEVRE + PIED
N_INTERIEUR = len(INTERIEUR)

DEBUT = time.time()
EXPORT = False


def info(*texte):
    print(f"[{time.time() - DEBUT:6.1f} s]", *texte, flush=True)


def interpoler(table, x):
    """Interpolation linéaire dans une liste de (x, y) triée."""
    if x <= table[0][0]:
        return table[0][1]
    for (x0, y0), (x1, y1) in zip(table, table[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return table[-1][1]


# ---------------------------------------------------------------------------
# Tracé : spline par les points de la photo, puis lissée (virages assez larges pour les tuyaux)
# ---------------------------------------------------------------------------
def _cumul(points):
    cumul = [0.0]
    for i in range(1, len(points) + 1):
        cumul.append(cumul[-1] + (points[i % len(points)] - points[i - 1]).length)
    return cumul


def _reechantillonner(points, cumul, pas, n):
    res, j = [], 0
    for i in range(n):
        s = i * pas
        while cumul[j + 1] < s:
            j += 1
        t = (s - cumul[j]) / max(1e-9, cumul[j + 1] - cumul[j])
        res.append(points[j].lerp(points[(j + 1) % len(points)], t))
    return res


def _flou(valeurs, sigma):
    r = int(3 * sigma)
    poids = [math.exp(-0.5 * (k / sigma) ** 2) for k in range(-r, r + 1)]
    total = sum(poids)
    n = len(valeurs)
    return [sum(poids[k + r] * valeurs[(i + k) % n] for k in range(-r, r + 1)) / total for i in range(n)]


class Trace(NL.Circuit):
    """Comme le circuit du lagon, mais lissé (xy et z à part) et avec ses propres zones (en mètres)."""

    def __init__(self, controles, zones=(("depart", 0.0),), largeur=LARGEUR, pas=1.0, flou_xy=4.0, flou_z=5.0):
        pts = [Vector(p) for p in controles]
        n, dense = len(pts), []
        for i in range(n):
            p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
            for k in range(30):
                t = k / 30
                dense.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
        cumul = _cumul(dense)
        m = int(cumul[-1])
        brut = _reechantillonner(dense, cumul, cumul[-1] / m, m)
        indices = [round(cumul[i * 30] / (cumul[-1] / m)) % m for i in range(n)]
        xs, ys, zs = _flou([p.x for p in brut], flou_xy), _flou([p.y for p in brut], flou_xy), _flou([p.z for p in brut], flou_z)
        lisse = [Vector((x, y, z)) for x, y, z in zip(xs, ys, zs)]
        cumul = _cumul(lisse)
        self.s_points = [cumul[k] for k in indices]
        self.longueur = cumul[-1]
        self.n = int(self.longueur / pas)
        self.pas = self.longueur / self.n
        self.points = _reechantillonner(lisse, cumul, self.pas, self.n)
        self.largeur = largeur
        self.zones = list(zones)
        self.arbre = kdtree.KDTree(self.n)
        for i, p in enumerate(self.points):
            self.arbre.insert((p.x, p.y, 0), i)
        self.arbre.balance()

    def zone(self, s):
        s = s % self.longueur
        nom = self.zones[0][0]
        for z, debut in self.zones:
            if s >= debut:
                nom = z
        return nom

    def bornes(self):
        debuts = [(nom, d / self.longueur) for nom, d in self.zones]
        return [(nom, f, debuts[i + 1][1] if i + 1 < len(debuts) else 1.0) for i, (nom, f) in enumerate(debuts)]

    def rayon_virage(self, s, ecart=5.0):
        a, b, c = self.centre(s - ecart), self.centre(s), self.centre(s + ecart)
        a.z = b.z = c.z = 0
        ab, bc, ca = (b - a).length, (c - b).length, (a - c).length
        aire = ((b - a).cross(c - a)).length / 2
        return ab * bc * ca / (4 * aire) if aire > 1e-6 else 1e9


def controles():
    pts = []
    for k in list(range(DEPART, len(TRACE_PX))) + list(range(DEPART)):
        px, py = TRACE_PX[k]
        pts.append(((px - CENTRE_PX[0]) * K, -(py - CENTRE_PX[1]) * K, HAUTEURS[k]))
    return pts


def axe(c, s):
    return c.centre(s) + Vector((0, 0, DECAL))


def cadre(c, s):
    t = c.tangente(s)
    nh = c.normale(s)
    return t, nh, t.cross(nh).normalized()


def anneau(c, s, rayon, n, sens=1):
    """n + 1 points autour de l'axe (le dernier = le premier) ; sens 1 : en partant du bas, vers la gauche."""
    _t, nh, b = cadre(c, s)
    o = axe(c, s)
    return [o + (nh * math.cos(a) + b * math.sin(a)) * rayon for a in (sens * 2 * math.pi * j / n - math.pi / 2 for j in range(n + 1))]


class Cylindre:
    """Volume d'un tuyau entre deux abscisses : pour percer la cuvette et le sol là où il passe."""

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

    def dedans(self, p):
        p = Vector(p)
        _co, i, d = self.arbre.find(p)
        if d > self.rayon + 3:
            return False
        a, t = self.axes[i], self.tangentes[i]
        le_long = (p - a).dot(t)
        if (i == 0 and le_long < 0) or (i == len(self.axes) - 1 and le_long > 0):
            return False
        return ((p - a) - t * le_long).length < self.rayon

    def distance(self, p, loin):
        """Distance de p à l'axe, dans la longueur du tuyau ; loin + 1 si c'est plus loin que « loin » ou au-delà des bouts."""
        p = Vector(p)
        _co, i, d = self.arbre.find(p)
        if d > loin + 2:
            return loin + 1
        a, t = self.axes[i], self.tangentes[i]
        le_long = (p - a).dot(t)
        if (i == 0 and le_long < 0) or (i == len(self.axes) - 1 and le_long > 0):
            return loin + 1
        return ((p - a) - t * le_long).length

    def hors(self, p, rayon, loin):
        """Champ continu pour couper une face au ras du tuyau : > 0 dehors, < 0 dans le volume (à moins de « rayon » de l'axe
        et entre les plans des deux bouts) ; loin + 1 si c'est plus loin que « loin »."""
        p = Vector(p)
        _co, i, d = self.arbre.find(p)
        if d > loin + 2:
            return loin + 1
        a, t = self.axes[i], self.tangentes[i]
        valeur = ((p - a) - t * (p - a).dot(t)).length - rayon
        if i <= 4:
            valeur = max(valeur, -(p - self.axes[0]).dot(self.tangentes[0]))
        if i >= len(self.axes) - 5:
            valeur = max(valeur, (p - self.axes[-1]).dot(self.tangentes[-1]))
        return valeur


# ---------------------------------------------------------------------------
# Faces orientées et bandes avec une couleur par face
# ---------------------------------------------------------------------------
def bande(lot, rangs, couleur, ferme=False, garder=None, uv=None, poser=None):
    """Quadrilatères entre des rangées de points ; couleur(i, j) -> matériau ; garder(points) -> False pour sauter une face ;
    uv(i, j) -> coordonnées de texture (en mètres) du point j de la rangée i ; poser(lot, matériau, points, uv) : pose la face
    (par défaut lot.face ; Niveau.percer la découpe au ras des tuyaux qui la traversent)."""
    n, k = len(rangs), len(rangs[0])
    for i in range(n if ferme else n - 1):
        a, b = rangs[i], rangs[(i + 1) % n]
        for j in range(k - 1):
            quad = [a[j], b[j], b[j + 1], a[j + 1]]
            if garder is not None and not garder(quad):
                continue
            coins = None if uv is None else [uv(i, j), uv(i + 1, j), uv(i + 1, j + 1), uv(i, j + 1)]
            if poser is None:
                lot.face(couleur(i, j), quad, uv=coins)
            else:
                poser(lot, couleur(i, j), quad, coins)


def bilineaire(coins, u, v):
    """Point (ou uv) d'un quadrilatère [a, b, c, d] : a en (0, 0), b en (1, 0), c en (1, 1), d en (0, 1)."""
    a, b, c, d = coins
    return tuple(a[k] * (1 - u) * (1 - v) + b[k] * u * (1 - v) + c[k] * u * v + d[k] * (1 - u) * v for k in range(len(a)))


def face_vers(lot, m, points, direction, uv=None):
    """Face tournée vers 'direction' (on inverse l'ordre des sommets si besoin)."""
    p = [Vector(q) for q in points]
    normale = (p[1] - p[0]).cross(p[-1] - p[0])
    if len(p) > 3:
        normale += (p[2] - p[1]).cross(p[0] - p[1])
    if normale.dot(Vector(direction)) >= 0:
        lot.face(m, p, uv=uv)
    else:
        lot.face(m, list(reversed(p)), uv=None if uv is None else list(reversed(uv)))


def longueurs(profil):
    """Distance cumulée le long d'une coupe (u, z) : coordonnée de texture qui suit la paroi."""
    d = [0.0]
    for (u0, z0), (u1, z1) in zip(profil, profil[1:]):
        d.append(d[-1] + math.hypot(u1 - u0, z1 - z0))
    return d


def tour_uv(rayon, echelle=6.0):
    """Tour d'un tuyau en mètres, arrondi à un nombre entier de répétitions de la texture (pas de raccord)."""
    return max(1, round(2 * math.pi * rayon / echelle)) * echelle


def centre_face(quad):
    return sum((Vector(q) for q in quad), Vector()) / len(quad)


def rogner(points, valeurs, attaches):
    """Partie d'un polygone où valeurs >= 0, coupée en ligne droite sur chaque côté (valeurs : une par coin) ; attaches
    (coordonnées de texture...) suivent la même coupe. Renvoie (points, attaches) ; moins de 3 points : rien ne reste."""
    res, res_a, n = [], [], len(points)
    for k in range(n):
        k2 = (k + 1) % n
        if valeurs[k] >= 0:
            res.append(points[k])
            res_a.append(attaches[k])
        if valeurs[k] * valeurs[k2] < 0:
            f = valeurs[k] / (valeurs[k] - valeurs[k2])
            res.append(points[k] + (points[k2] - points[k]) * f)
            res_a.append(tuple(a + (b - a) * f for a, b in zip(attaches[k], attaches[k2])))
    return res, res_a


# ---------------------------------------------------------------------------
# Matériaux
# ---------------------------------------------------------------------------
def mat_eau(nom, hexa, alpha, dessous):
    """Eau simple pour les rendus : couleur non éclairée + transparence + reflets ; plus claire vue d'en dessous."""
    m = bpy.data.materials.new(nom)
    try:
        m.use_nodes = True
    except Exception:
        pass
    arbre = m.node_tree
    arbre.nodes.clear()
    sortie = arbre.nodes.new("ShaderNodeOutputMaterial")
    geo = arbre.nodes.new("ShaderNodeNewGeometry")
    teinte = NL._melange(arbre, "RGBA", geo.outputs["Backfacing"], A.couleur(hexa), A.couleur(dessous))
    lumiere = arbre.nodes.new("ShaderNodeEmission")
    arbre.links.new(teinte, lumiere.inputs["Color"])
    lumiere.inputs["Strength"].default_value = 0.9
    filtre = arbre.nodes.new("ShaderNodeBsdfTransparent")
    filtre.inputs["Color"].default_value = A.couleur(hexa)
    voile = arbre.nodes.new("ShaderNodeMixShader")
    voile.inputs["Fac"].default_value = alpha
    arbre.links.new(filtre.outputs["BSDF"], voile.inputs[1])
    arbre.links.new(lumiere.outputs["Emission"], voile.inputs[2])
    p = arbre.nodes.new("ShaderNodeBsdfPrincipled")
    p.inputs["Base Color"].default_value = (0, 0, 0, 1)
    p.inputs["Roughness"].default_value = 0.08
    A._entree(p, ["Specular IOR Level", "Specular"], 0.25)
    coord = arbre.nodes.new("ShaderNodeTexCoord")
    vagues = arbre.nodes.new("ShaderNodeTexNoise")
    vagues.inputs["Scale"].default_value = 0.2
    vagues.inputs["Detail"].default_value = 4.0
    arbre.links.new(coord.outputs["Object"], vagues.inputs["Vector"])
    relief = arbre.nodes.new("ShaderNodeBump")
    relief.inputs["Strength"].default_value = 0.2
    arbre.links.new(vagues.outputs["Fac"], relief.inputs["Height"])
    arbre.links.new(relief.outputs["Normal"], p.inputs["Normal"])
    somme = arbre.nodes.new("ShaderNodeAddShader")
    arbre.links.new(voile.outputs["Shader"], somme.inputs[0])
    arbre.links.new(p.outputs["BSDF"], somme.inputs[1])
    arbre.links.new(somme.outputs["Shader"], sortie.inputs["Surface"])
    for attribut, valeur in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
        try:
            setattr(m, attribut, valeur)
            break
        except Exception:
            pass
    try:
        m.use_backface_culling = False
    except Exception:
        pass
    return m


def lampe(scene, nom, position, energie, hexa, rayon=1.0):
    donnees = bpy.data.lights.new(nom, "POINT")
    donnees.energy, donnees.color, donnees.shadow_soft_size = energie, A.couleur(hexa)[:3], rayon
    try:
        donnees.use_shadow = False
    except Exception:
        pass
    obj = bpy.data.objects.new(nom, donnees)
    scene.collection.objects.link(obj)
    obj.location = position
    return obj


# ---------------------------------------------------------------------------
# La cuvette : rayon de l'eau et de l'île selon la direction
# ---------------------------------------------------------------------------
class Cuvette:
    def __init__(self, c, debut, fin, secteurs=72):
        """Rayon de l'eau = bord extérieur de la piste + 5 m ; île = bord intérieur - 4 m (secteurs de 5°)."""
        self.n = secteurs
        loin, pres = [None] * secteurs, [None] * secteurs
        s = debut
        while s < fin:
            p = c.centre(s)
            k = int(((math.atan2(p.y, p.x) + 2 * math.pi) % (2 * math.pi)) / (2 * math.pi) * secteurs) % secteurs
            r = math.hypot(p.x, p.y)
            loin[k] = r if loin[k] is None else max(loin[k], r)
            pres[k] = r if pres[k] is None else min(pres[k], r)
            s += 1.0

        def boucher(v):  # secteurs sans piste : interpolation entre les voisins
            res = list(v)
            for k in range(secteurs):
                if res[k] is None:
                    a = next(j for j in range(1, secteurs) if v[(k - j) % secteurs] is not None)
                    b = next(j for j in range(1, secteurs) if v[(k + j) % secteurs] is not None)
                    res[k] = v[(k - a) % secteurs] + (v[(k + b) % secteurs] - v[(k - a) % secteurs]) * a / (a + b)
            return res

        loin, pres = boucher(loin), boucher(pres)
        eau = _flou([r + 13 for r in loin], 2.0)
        eau = _flou([max(e, r + 11) for e, r in zip(eau, loin)], 1.0)
        ile = _flou([r - 12 for r in pres], 2.0)
        ile = _flou([min(i, r - 10) for i, r in zip(ile, pres)], 1.0)
        self.eau, self.ile = eau, ile

    def _lire(self, table, angle):
        f = ((angle % (2 * math.pi)) / (2 * math.pi)) * self.n - 0.5
        k = math.floor(f)
        t = f - k
        return table[k % self.n] * (1 - t) + table[(k + 1) % self.n] * t

    def r_eau(self, angle):
        return self._lire(self.eau, angle)

    def r_ile(self, angle):
        return self._lire(self.ile, angle)

    def point(self, angle, rho, z):
        r = self.r_eau(angle) * rho
        return Vector((math.cos(angle) * r, math.sin(angle) * r, z))

    def z_porcelaine(self, x, y):
        """Hauteur du fond de la cuvette sous (x, y) (dans la ligne d'eau)."""
        rho = math.hypot(x, y) / self.r_eau(math.atan2(y, x))
        return interpoler(INTERIEUR[:N_INTERIEUR - 7], rho)

    def z_interieur(self, x, y):
        """Hauteur de la surface intérieure de la cuvette (fond, puis paroi) au-dessus de (x, y) ; plus loin que le haut de la
        paroi : le haut du bord (on est dans la porcelaine)."""
        rho = math.hypot(x, y) / self.r_eau(math.atan2(y, x))
        return interpoler(INTERIEUR, rho) if rho <= INTERIEUR[-1][0] else LEVRE[1][1]

    def rayon_paroi(self, angle, z):
        """Rayon de la paroi intérieure à la hauteur z (au-dessus de l'eau)."""
        rho = interpoler([(zz, rr) for rr, zz in INTERIEUR[N_INTERIEUR - 8:]], z)
        return self.r_eau(angle) * rho


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------
class Niveau:
    def __init__(self, hasard):
        self.hasard = hasard
        c = self.c = Trace(controles())
        self.so = lambda k: c.s_points[(k - DEPART) % len(TRACE_PX)]
        so, L = self.so, c.longueur
        self.s_c1 = so(30) + 4                  # fin du canal : entrée du tuyau de cuivre
        self.s_c0 = so(25) + 8                  # le tuyau qui descend crache dans le canal
        self.cuvette = Cuvette(c, so(5), so(15))
        cu = self.cuvette
        # bouche du tuyau de cuivre : BEC m après que son axe a traversé la paroi de la cuvette. Le tuyau entre en biais
        # dans la paroi (qui penche) : quand la bouche était au ras de la paroi, son bas restait dedans, et on ressortait
        # du tuyau dans le creux de la porcelaine. En bec, toute la bouche est dans la cuvette (le reste : voir goulotte).
        s = so(3)
        while s < so(6):
            a = axe(c, s)
            if math.hypot(a.x, a.y) < cu.rayon_paroi(math.atan2(a.y, a.x), max(a.z, EAU_CUVETTE)):
                break
            s += 0.25
        self.s_bec = s + BEC
        # trou du siphon : là où l'axe du tuyau passe sous la porcelaine
        s = so(14)
        while s < so(17):
            a = axe(c, s)
            if a.z < cu.z_porcelaine(a.x, a.y):
                break
            s += 0.25
        self.s_trou = s
        self.zones = [("egouts", 0.0), ("cuivre", self.s_c1), ("cuvette", self.s_bec), ("siphon", self.s_trou),
                      ("tuyau en S", so(17)), ("descente", so(22)), ("canal", self.s_c0)]
        c.zones = self.zones
        self.tuyaux = [  # (début, fin, nom)
            (self.s_c1, self.s_bec, "Tuyau de cuivre"),
            (self.s_trou - 3, self.s_c0, "Siphon"),
        ]
        self.trous = [Cylindre(c, d, f, R_OUT + 0.4) for d, f, _n in self.tuyaux]
        self.interieurs = [Cylindre(c, d, f, R_IN + 0.3) for d, f, _n in self.tuyaux]
        info(f"CIRCUIT {L:.0f} m ; canal -> {self.s_c1:.0f} ; bouche {self.s_bec:.0f} ; siphon {self.s_trou:.0f} ; canal {self.s_c0:.0f}")
        info("points de la photo :", " ".join(f"{k}:{so(k):.0f}/{c.centre(so(k)).z:.1f}" for k in range(len(TRACE_PX))))
        rmin = min((c.rayon_virage(s), s) for s in range(0, int(L), 2))
        info(f"virage le plus serre : {rmin[0]:.1f} m a s = {rmin[1]}")
        info(f"cuvette : eau {min(cu.eau):.0f}-{max(cu.eau):.0f} m, ile {min(cu.ile):.0f}-{max(cu.ile):.0f} m")

    # --- où est-on ? --------------------------------------------------------------
    def dans(self, s, debut, fin):
        s %= self.c.longueur
        return debut <= s < fin

    def milieu(self, s):
        """0 : égouts, 1 : tuyau, 2 : cuvette."""
        if self.dans(s, self.s_c1, self.s_bec) or self.dans(s, self.s_trou, self.s_c0):
            return 1
        if self.dans(s, self.s_bec, self.s_trou):
            return 2
        return 0

    def surface(self, s):
        return (EAU_EGOUT, SURFACE_TUYAU, EAU_CUVETTE)[self.milieu(s)]

    def profondeur(self, x, y, z):
        """Mètres d'eau au-dessus d'un point du décor (0 au sec) : le jeu y dessine les caustiques et teinte la lumière."""
        p = Vector((x, y, z))
        if any(t.dedans(p) for t in self.interieurs):
            return -5.0                     # tuyaux pleins : caustiques, mais la lumière vient des néons (< 0 : pas d'absorption)
        if z < EAU_CUVETTE and any(g.distance(p, R_IN + 2) < R_IN + 0.6 for g in getattr(self, "cylindres_goulottes", [])):
            return EAU_CUVETTE - z          # goulotte (sous le fond de la cuvette) : l'eau de la cuvette, comme le fond
        if z < EAU_EGOUT:
            return EAU_EGOUT - z
        cu = self.cuvette
        if z < EAU_CUVETTE and math.hypot(x, y) < cu.r_eau(math.atan2(y, x)) * 1.05 and z > cu.z_porcelaine(x, y) - 0.6:
            return EAU_CUVETTE - z
        return 0.0

    def percer_creuse(self, lot, m, quad, uv=None):
        """Comme percer, et en plus le fond de la cuvette s'ouvre sur les goulottes qui mènent aux bouches des tuyaux."""
        self.percer(lot, m, quad, uv, goulottes=True)

    def percer(self, lot, m, quad, uv=None, pas=0.45, goulottes=False):
        """Pose une face (cuvette, sol, eau, collision) percée au ras des tuyaux qui la traversent. Près d'un tuyau, la face
        est coupée en quatre, encore et encore, mais seulement là où passe le bord du tuyau (morceaux de « pas » m au plus) ;
        les morceaux du bord sont coupés en ligne droite au milieu de l'épaisseur de la paroi (R_IN + 0,5 m) et au plan de la
        bouche : le bord reste caché dans la paroi, et en travers d'une bouche (l'eau de la cuvette) c'est un trait net. Avant,
        on gardait ou retirait des morceaux entiers : des dents de scie, qu'on voyait sur l'eau à l'entrée du siphon.
        goulottes : le fond s'ouvre aussi au-dessus des goulottes (voir goulotte), coupé le long de la jointure (5 cm de
        recouvrement, sous le rebord)."""
        points = [Vector(q) for q in quad]
        sillons = getattr(self, "cylindres_goulottes", []) if goulottes else []
        cylindres = self.trous + sillons

        def distance(q, loin):
            return min(t.distance(q, loin) for t in cylindres)

        def morceau(u0, v0, u1, v1):
            uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            pts = [Vector(bilineaire(points, u, v)) for u, v in uvs]
            centre = centre_face(pts)
            cote_u = max((pts[1] - pts[0]).length, (pts[2] - pts[3]).length)
            cote_v = max((pts[3] - pts[0]).length, (pts[2] - pts[1]).length)
            cote = max(cote_u, cote_v)
            loin = R_OUT + cote + 1
            if min(distance(q, loin) for q in pts + [centre]) > R_OUT + cote:
                lot.face(m, pts, uv=None if uv is None else [bilineaire(uv, u, v) for u, v in uvs])   # loin des tuyaux : entière
                return
            if cote <= pas:   # > 0 : à garder (hors des tuyaux et des goulottes)
                hors = [min([t.hors(q, R_IN + 0.5, R_OUT + 2) for t in self.trous] +
                            [g.hors(q, R_IN - 0.05, R_IN + 2) for g in sillons]) for q in pts]
                if max(hors) <= 0:
                    return
                if min(hors) < 0:
                    pts, uvs = rogner(pts, hors, uvs)
                    if len(pts) < 3:
                        return
                lot.face(m, pts, uv=None if uv is None else [bilineaire(uv, u, v) for u, v in uvs])
                return
            us = (u0, (u0 + u1) / 2, u1) if cote_u > pas else (u0, u1)
            vs = (v0, (v0 + v1) / 2, v1) if cote_v > pas else (v0, v1)
            for a, b in zip(us, us[1:]):
                for c, d in zip(vs, vs[1:]):
                    morceau(a, c, b, d)

        morceau(0.0, 0.0, 1.0, 1.0)

    # --- canal des égouts ---------------------------------------------------------------
    def profil_canal(self):
        """Coupe (u, z) en boucle, dans l'ordre qui tourne les faces vers l'intérieur (voir la doc de bande)."""
        voute = [(QUAI * math.cos(t), Z_MUR + VOUTE * math.sin(t)) for t in (math.pi * k / 12 for k in range(13))]
        return [(-QUAI, Z_MUR), (-QUAI, Z_QUAI), (-CHENAL, Z_QUAI), (-CHENAL, FOND_CANAL), (-CHENAL / 2, FOND_CANAL), (0, FOND_CANAL),
                (CHENAL / 2, FOND_CANAL), (CHENAL, FOND_CANAL), (CHENAL, Z_QUAI), (QUAI, Z_QUAI)] + voute

    def coupe(self, s, profil):
        p, nh = self.c.centre(s), self.c.normale(s)
        return [Vector((p.x + nh.x * u, p.y + nh.y * u, z)) for u, z in profil]

    def canal(self, collision):
        c, L = self.c, self.c.longueur
        profil = self.profil_canal()
        k_voute = 10  # les points 10 et suivants sont la voûte
        # les briques, dalles et la vase viennent des textures (outils/textures.py) : une couleur par zone suffit
        brique, voute_m = D.mat("6B4A7A", 0.8, 0.0, matiere="brique"), D.mat("5B4270", 0.8, 0.0, matiere="brique")
        # parois du chenal : les briques descendent jusqu'à l'eau, verdies par l'humidité (la vase, tachée d'algues,
        # ne reste qu'au fond, sous l'eau)
        vase, fond = D.mat("4F7062", 0.8, 0.0, matiere="brique"), D.mat("285C44", 0.5, 0.3, matiere="vase")
        quai_m, bord_m = D.mat("6E6A88", 0.7, 0.0, matiere="pierre"), D.mat(A.JAUNE, 0.5, 0.2, matiere="plastique")
        debut, fin = self.s_c0, self.s_c1 + L
        pas = 1.5 if EXPORT else 1.0
        n = int((fin - debut) / pas)
        abscisses = [debut + (fin - debut) * i / n for i in range(n + 1)]
        rangs = [self.coupe(s, profil) for s in abscisses]
        arc = longueurs(profil)

        def couleur(i, j):
            if j >= k_voute:
                return voute_m
            if j in (0, 9):     # murs au-dessus des quais
                return brique
            if j in (2, 7):     # bords du chenal
                return vase
            if j in (1, 8):     # quais
                return quai_m
            return fond         # fond du chenal

        murs = D.Lot("Canal", [])
        bande(murs, [r[:k_voute + 1] for r in rangs], couleur, uv=lambda i, j: (abscisses[i], arc[j]))
        murs.fin(lisse=False)
        toit = D.Lot("Voute du canal", [])
        bande(toit, [r[k_voute:] for r in rangs], lambda i, j: couleur(i, j + k_voute), uv=lambda i, j: (abscisses[i], arc[j + k_voute]))
        toit.fin(lisse=True)["perso"] = "toit"
        # liserés jaunes au bord des quais, lampes, petits tuyaux sous la voûte
        deco = D.Lot("Canal deco", [])
        lampe_m, ferraille = D.mat("D7FF8A", 0.3, 0.2, emission=4.0, matiere="lampe"), D.mat("8C86A8", 0.4, 0.6, matiere="metal")
        lampes = []
        for i in range(n):
            s0, s1 = abscisses[i], abscisses[i + 1]
            for cote in (-1, 1):
                a0, a1 = self.coupe(s0, [(cote * CHENAL, Z_QUAI + 0.02), (cote * (CHENAL + 0.6), Z_QUAI + 0.02)])
                b0, b1 = self.coupe(s1, [(cote * CHENAL, Z_QUAI + 0.02), (cote * (CHENAL + 0.6), Z_QUAI + 0.02)])
                face_vers(deco, bord_m, [a0, b0, b1, a1], (0, 0, 1))
        s, k = debut + 6, 0
        while s < fin - 4:
            cote = 1 if k % 2 else -1
            p = self.coupe(s, [(cote * (QUAI - 0.4), Z_MUR - 0.6)])[0]
            deco.boite(lampe_m, p, (0.8, 0.8, 0.8))
            lampes.append(self.coupe(s, [(cote * (CHENAL - 1.5), Z_MUR + 1.2)])[0])
            s, k = s + 16, k + 1
        for cote in (-1, 1):
            u = cote * (QUAI - 2.2)
            z = Z_MUR + VOUTE * math.sqrt(max(0.0, 1 - (u / QUAI) ** 2)) - 0.9
            s = debut
            while s < fin - 3:
                a, b = self.coupe(s, [(u, z)])[0], self.coupe(min(s + 3, fin), [(u, z)])[0]
                deco.cone(ferraille, a, b, 0.45, 0.45, segments=8)
                s += 3
        deco.fin()
        self.lampes_canal = lampes
        # eau du canal
        eau = D.Lot("Eau egout", [mat_eau("Eau egout", "2E7D62", 0.88, "8FE3C0")])
        rangs_eau = [self.coupe(s, [(-CHENAL, EAU_EGOUT), (0, EAU_EGOUT), (CHENAL, EAU_EGOUT)]) for s in abscisses]
        eau.grille(eau.materiaux[0], rangs_eau, ferme=False)
        o = eau.fin()
        o.visible_shadow = False
        self.objets_eau.append(o)
        # bouts du canal : murs percés par les tuyaux
        for s_bout, vers in ((debut, 1), (fin, -1)):
            self.mur_perce(s_bout % L, profil, vers, murs_lot=None, collision=collision)
        # collision (plus grossière)
        rangs_col = [self.coupe(debut + (fin - debut) * i / int((fin - debut) / 3), profil) for i in range(int((fin - debut) / 3) + 1)]
        bande(collision, rangs_col, lambda i, j: collision.materiaux[0])

    def mur_perce(self, s, profil, vers, murs_lot=None, collision=None, n=None):
        """Mur au bout du canal, avec le trou rond du tuyau (bouche intérieure). vers : 1 = vers l'avant de la piste."""
        c = self.c
        n = n or (36 if EXPORT else 28)
        o = axe(c, s)
        zc = o.z
        t, nh, b = cadre(c, s)
        # coupe du canal vue depuis l'axe du tuyau : rayon dans chaque direction
        pts = profil + [profil[0]]

        def rayon_vers(a):
            d = (math.cos(a), math.sin(a))
            meilleur = 1e9
            for (u0, z0), (u1, z1) in zip(pts, pts[1:]):
                ex, ez = u1 - u0, z1 - z0
                det = d[0] * (-ez) - d[1] * (-ex)
                if abs(det) < 1e-9:
                    continue
                wx, wz = u0 - 0.0, z0 - zc
                tt = (wx * (-ez) - wz * (-ex)) / det
                uu = (d[0] * wz - d[1] * wx) / det
                if tt > 0 and -1e-6 <= uu <= 1 + 1e-6:
                    meilleur = min(meilleur, tt)
            return meilleur

        m = D.mat("5A3D6A", 0.8, 0.0, matiere="brique")
        lot = D.Lot("Bout du canal", [])
        direction = c.tangente(s) * vers
        p = c.centre(s)
        for j in range(n):
            a0, a1 = 2 * math.pi * j / n - math.pi / 2, 2 * math.pi * (j + 1) / n - math.pi / 2
            ext = [Vector((p.x, p.y, zc)) + Vector((nh.x, nh.y, 0)) * (rayon_vers(a) * math.cos(a)) + Vector((0, 0, rayon_vers(a) * math.sin(a)))
                   for a in (a0, a1)]
            inte = [o + (nh * math.cos(a) + b * math.sin(a)) * R_IN for a in (a0, a1)]
            quad = [ext[0], ext[1], inte[1], inte[0]]
            face_vers(lot, m, quad, direction)
            if collision is not None:
                face_vers(collision, collision.materiaux[0], quad, direction)
        # cerclage autour de la bouche
        lot.tore(D.mat("8C86A8", 0.4, 0.6, matiere="metal"), o, R_IN + 0.3, 0.6, direction=t, segments=(32, 8))
        lot.fin(lisse=False)

    # --- tuyaux ---------------------------------------------------------------------------
    def couleurs_tuyau(self, s):
        """(base, joint, bande lumineuse, matière) selon l'endroit."""
        so = self.so
        if self.dans(s, self.s_c1, self.s_bec):
            return "D9743A", "8E451C", "FFC46B", "cuivre"
        if self.dans(s, self.s_trou - 5, so(16) + 6):
            return "F2EFE8", "B9C6D8", "9FF7FF", "porcelaine"   # dans les toilettes
        if self.dans(s, so(16) + 6, so(22)):
            return "3B82E0", "1F4FA0", "C5FAFE", "pvc"          # le S bleu derrière les toilettes
        return "4B3570", "2B1C45", "FFB35A", "fonte"            # la descente vers les égouts

    def goulotte(self, lot, collision, s_bout, vers, n, tour, mat, mat_fond, mat_rebord):
        """Bouche d'un tuyau dont le bas est sous le fond de la cuvette (le siphon y plonge à 23°, le bas du bec de cuivre
        entre dans la paroi) : le bas du tuyau continue en GOULOTTE creusée dans la porcelaine, jusqu'à ce qu'il en ressorte,
        comme une bonde. La bouche reste un rond entier (avant : une pente en biais, et avant elle un mur plat, coupaient le
        tuyau). Même polygone que le tuyau (raccord exact à la bouche), coupé à la hauteur du fond ; le fond de la cuvette est
        percé au-dessus (percer_creuse) et un rebord arrondi suit la jointure. Visible et en collision : on ne ressort jamais
        sous le décor ni dans le creux de la porcelaine."""
        c, cu = self.c, self.cuvette

        def ecart(p):   # > 0 : au-dessus du fond de la cuvette (3 cm de recouvrement avec la porcelaine)
            return p.z - (cu.z_interieur(p.x, p.y) + 0.03)

        def bas(s):   # point le plus enfoncé de la coupe du tuyau (le fond de la cuvette penche : pas toujours le point du bas)
            return min(ecart(q) for q in anneau(c, s, R_IN, 48)[:-1])

        if bas(s_bout) > -0.05:
            return
        a, b = 0.0, 40.0
        if bas(s_bout + vers * b) < 0:
            info(f"goulotte au bout {s_bout:.0f} : le bas du tuyau ne ressort pas du fond en 40 m")
            return
        for _ in range(40):
            mi = (a + b) / 2
            if bas(s_bout + vers * mi) < 0:
                a = mi
            else:
                b = mi
        longueur = b
        nl = max(4, math.ceil(longueur / 0.5))
        abscisses = [s_bout + vers * longueur * i / nl for i in range(nl + 1)]
        rangs = [anneau(c, s, R_IN, n) for s in abscisses]
        if not hasattr(self, "cylindres_goulottes"):
            self.cylindres_goulottes = []
        debut, fin = s_bout - vers * 0.5, abscisses[-1]
        self.cylindres_goulottes.append(Cylindre(c, min(debut, fin), max(debut, fin), R_IN, pas=0.25))

        # --- la goulotte : les quadrilatères du tuyau prolongé, coupés à la hauteur du fond ---
        faces = 0
        for i in range(nl):
            centre_axe = axe(c, (abscisses[i] + abscisses[i + 1]) / 2)
            for j in range(n):
                quad = [rangs[i][j], rangs[i + 1][j], rangs[i + 1][j + 1], rangs[i][j + 1]]
                uvs = [(tour * j / n, abscisses[i]), (tour * j / n, abscisses[i + 1]),
                       (tour * (j + 1) / n, abscisses[i + 1]), (tour * (j + 1) / n, abscisses[i])]
                pts, pts_uv = rogner(quad, [-ecart(q) for q in quad], uvs)
                if len(pts) < 3:
                    continue
                angle = math.degrees(2 * math.pi * (j + 0.5) / n - math.pi / 2)
                m = mat_fond if abs((angle + 90 + 180) % 360 - 180) < 14 else mat   # la bande sombre du fond continue
                vers_axe = centre_axe - centre_face(pts)
                face_vers(lot, m, pts, vers_axe, uv=pts_uv)
                face_vers(collision, collision.materiaux[0], pts, vers_axe)
                faces += 1

        # --- jointure : sur chaque rangée, l'arc du tuyau qui est sous le fond (autour de son point le plus enfoncé, pas
        # forcément le bas : le fond penche) ; ses deux bouts, à la hauteur du fond, de chaque côté de la goulotte ---
        def arc_sous_le_fond(s):
            o = axe(c, s)
            _t, nh, bb = cadre(c, s)

            def point(phi, r=R_IN):
                return o + (nh * math.cos(phi) + bb * math.sin(phi)) * r

            nb = 180
            pas_a = 2 * math.pi / nb
            phis = [-math.pi / 2 + pas_a * k for k in range(nb)]
            e = [ecart(point(ph)) for ph in phis]
            k0 = min(range(nb), key=lambda k: e[k])
            phi0 = phis[k0]
            if e[k0] >= 0:
                return [(point(phi0), phi0, phi0, point)] * 2
            bouts = []
            for sens in (1, -1):
                k = 0
                while e[(k0 + sens * (k + 1)) % nb] < 0 and k < nb // 2:
                    k += 1
                lo, hi = phi0 + sens * pas_a * k, phi0 + sens * pas_a * (k + 1)
                for _ in range(25):
                    mi = (lo + hi) / 2
                    if ecart(point(mi)) < 0:
                        lo = mi
                    else:
                        hi = mi
                bouts.append((point(hi), hi, phi0, point))
            return bouts

        arcs = [arc_sous_le_fond(s) for s in abscisses]
        tour_joint = [arcs[i][0] for i in range(nl + 1)] + [arcs[i][1] for i in range(nl, -1, -1)]
        # le rebord : bourrelet arrondi posé sur la jointure, en U autour de la goulotte. Coupe : sur la porcelaine (50 cm
        # dehors), dessus (7 cm), bord (45 cm au-dessus de la goulotte), puis il redescend sur la paroi de la goulotte (48 cm
        # le long du rond). « dedans » : à plat, en travers de la jointure, du côté de la goulotte
        haut = Vector((0, 0, 1))
        fonds = [arcs[i][0][3](arcs[i][0][2]) for i in range(nl + 1)]
        pos = [j[0] for j in tour_joint]
        coupes = []
        for k, (p, phi, phi0, point) in enumerate(tour_joint):
            a, b = k - 1, k + 1
            le_long = pos[min(b, len(pos) - 1)] - pos[max(a, 0)]
            while Vector((le_long.x, le_long.y)).length < 1e-3 and (a > 0 or b < len(pos) - 1):
                a, b = max(a - 1, 0), min(b + 1, len(pos) - 1)
                le_long = pos[b] - pos[a]
            dedans = Vector((-le_long.y, le_long.x, 0.0)).normalized()
            rang = k if k <= nl else 2 * nl + 1 - k
            vers_fond = fonds[max(0, rang - 4)] - p     # point le plus bas de la goulotte, 2 m vers la bouche
            if dedans.dot(Vector((vers_fond.x, vers_fond.y, 0.0))) < 0:
                dedans = -dedans
            cote_porcelaine = p - dedans * 0.5
            cote_porcelaine.z = cu.z_interieur(cote_porcelaine.x, cote_porcelaine.y) + 0.025
            dessus = p + haut * 0.07 + dedans * 0.1
            bord = p + dedans * 0.45 + haut * 0.02
            descente = 0.06 if phi > phi0 else -0.06
            paroi = point(phi0 if abs(phi - phi0) < 0.06 else phi - descente, R_IN - 0.02)
            coupes.append((cote_porcelaine, dessus, bord, paroi, p))
        for k in range(len(coupes) - 1):
            a0, a1 = coupes[k], coupes[k + 1]
            if (a0[4] - a1[4]).length < 1e-4:
                continue
            for e in range(3):
                quad = [a0[e], a1[e], a1[e + 1], a0[e + 1]]
                vers_dehors = haut if e < 2 else centre_face(quad) - (a0[4] + a1[4]) / 2
                face_vers(lot, mat_rebord, quad, vers_dehors)
        # bouts du rebord à la bouche : fermés, tournés vers l'intérieur du tuyau
        for coupe in (coupes[0], coupes[-1]):
            face_vers(lot, mat_rebord, list(coupe[:4]), c.tangente(s_bout) * -vers)
        info(f"goulotte au bout {s_bout:.0f} : {longueur:.1f} m, {faces} faces, rebord de {len(coupes)} points")

    def tuyau(self, debut, fin, nom, collision):
        c = self.c
        n = 36 if EXPORT else 28
        pas = 1.5 if EXPORT else 1.0
        k = max(2, int((fin - debut) / pas))
        abscisses = [debut + (fin - debut) * i / k for i in range(k + 1)]
        rangs = [anneau(c, s, R_IN, n) for s in abscisses]
        tour = 48.0   # m de texture autour du tuyau : multiple de l'échelle de chaque matière (pas de raccord)
        cache = {}

        def m(hexa, matiere, emission=0.0, rugosite=0.35):
            if (hexa, matiere, emission) not in cache:
                cache[(hexa, matiere, emission)] = D.mat(hexa, rugosite, 0.5, emission=emission, matiere=matiere)
            return cache[(hexa, matiere, emission)]

        def couleur(i, j):
            s = (abscisses[i] + abscisses[i + 1]) / 2
            base, joint, lumiere, matiere = self.couleurs_tuyau(s)
            if (s - debut) % 24 < 1.3:
                return m(joint, "metal")      # bague de raccord
            a = math.degrees(2 * math.pi * (j + 0.5) / n - math.pi / 2)
            if abs(a - 48) < 7 or abs(a - 132) < 7:
                return m(lumiere, "lampe", 1.6, 0.2)
            if abs((a + 90 + 180) % 360 - 180) < 14:
                return m(joint, matiere)      # fond du tuyau un peu plus sombre
            return m(base, matiere)

        def uv_tuyau(i, j):
            return (tour * j / n, abscisses[i])

        lot = D.Lot(nom, [])
        bande(lot, rangs, couleur, uv=uv_tuyau)
        lot.fin(lisse=True)
        # lampes (cuites) sous les bandes lumineuses, tous les 12 m : les bandes seules éclairaient à peine le tuyau ;
        # en course, des flaques de lumière défilent
        if not hasattr(self, "lampes_tuyaux"):
            self.lampes_tuyaux = []
        s = debut + 6.0
        while s < fin - 3.0:
            _t, _nh, haut = cadre(c, s)
            _b, _j, lumiere, matiere = self.couleurs_tuyau(s)
            # le cuivre renvoie presque toute la lumière (métal) : lampes plus douces, sinon il brûle à l'image
            force = {"cuivre": 1.3, "porcelaine": 2.0, "pvc": 2.4, "fonte": 2.8}[matiere]
            self.lampes_tuyaux.append((axe(c, s) + haut * (R_IN * 0.55), lumiere, force))
            s += 12.0
        # paroi extérieure (seulement là où on peut la voir : au-dessus du sol, ou dans la cuvette)
        dehors = D.Lot(nom + " dehors", [])
        rangs_ext = [anneau(c, s, R_OUT, n, sens=-1) for s in abscisses]
        visibles = [axe(c, s).z + R_OUT > SOL - 1 for s in abscisses]

        def couleur_ext(i, j):
            s = abscisses[i]
            base, joint, _l, matiere = self.couleurs_tuyau(s)
            return m(joint, "metal") if (s - debut) % 24 < 1.3 else m(base, matiere)

        for i in range(k):
            if visibles[i] or visibles[i + 1]:
                bande(dehors, rangs_ext[i:i + 2], lambda _i, j, i=i: couleur_ext(i, j), uv=lambda di, j, i=i: (tour * j / n, abscisses[i + di]))
        # colliers tous les 24 m
        s = debut + 0.6
        while s < fin:
            if axe(c, s).z + R_OUT > SOL - 1:
                joint = self.couleurs_tuyau(s)[1]
                dehors.tore(m(joint, "metal"), axe(c, s), R_OUT + 0.2, 0.7, direction=c.tangente(s), segments=(32, 8))
            s += 24
        # bord du tuyau aux bouches qui débouchent dans la cuvette (anneau entre l'intérieur et l'extérieur) ; couleur prise
        # un peu dans le tuyau (au bout exact, on est déjà dans la zone suivante : le bord du bec de cuivre sortait violet)
        if not hasattr(self, "bouches_cuvette"):
            self.bouches_cuvette = []
        for s_bout, vers in ((debut, -1), (fin, 1)):
            if self.milieu(s_bout + vers * 2) == 2:
                self.bouches_cuvette.append((s_bout, -vers))
                ri, re = anneau(c, s_bout, R_IN, n), anneau(c, s_bout, R_OUT, n)
                base, joint, _l, matiere = self.couleurs_tuyau(s_bout - vers * 0.5)
                for j in range(n):
                    face_vers(dehors, m(base, matiere), [ri[j], ri[j + 1], re[j + 1], re[j]], c.tangente(s_bout) * vers)
                self.goulotte(dehors, collision, s_bout, vers, n, tour, m(base, matiere), m(joint, matiere),
                              D.mat("E4E9F0", 0.25, 0.8, matiere="porcelaine"))
        dehors.fin(lisse=True)
        # flèches au fond : on voit dans quel sens nager
        fleches = D.Lot(nom + " fleches", [D.mat(A.JAUNE, 0.3, 0.2, emission=2.0, matiere="lampe")])
        forme = [(-1.6, 2.0), (-0.1, 0.0), (-1.6, -2.0), (-0.6, -2.0), (0.9, 0.0), (-0.6, 2.0)]
        s = debut + 10
        while s < fin - 8:
            for e in range(2):
                pts = []
                for ds, du in forme:
                    q = s + e * 2.8 + ds
                    _t, nh, b = cadre(c, q)
                    a = du / (R_IN - 0.08) - math.pi / 2
                    pts.append(axe(c, q) + (nh * math.cos(a) + b * math.sin(a)) * (R_IN - 0.08))
                face_vers(fleches, fleches.materiaux[0], pts, cadre(c, s)[2])
            s += 18
        fleches.fin(lisse=False)
        # collision : l'intérieur, et l'extérieur près des bouches dans la cuvette
        kc = max(2, int((fin - debut) / 2.0))
        sc = [debut + (fin - debut) * i / kc for i in range(kc + 1)]
        bande(collision, [anneau(c, s, R_IN, 16) for s in sc], lambda i, j: collision.materiaux[0])
        suites, suite = [], []
        for s in sc:
            a = axe(c, s)
            # près de la cuvette, partout où le tuyau peut la percer (le siphon passe sous son fond, plus bas que le sol)
            if math.hypot(a.x, a.y) < self.cuvette.r_eau(math.atan2(a.y, a.x)) * 1.32 and a.z + R_OUT > SOL - 1:
                suite.append(s)
            elif suite:
                suites.append(suite)
                suite = []
        suites.append(suite)
        for suite in suites:
            if len(suite) > 1:
                bande(collision, [anneau(c, s, R_OUT, 16, sens=-1) for s in suite], lambda i, j: collision.materiaux[0])
        return abscisses

    # --- la cuvette -------------------------------------------------------------------------
    def les_toilettes(self, collision):
        cu, c = self.cuvette, self.c
        n = 72 if EXPORT else 120
        angles = [2 * math.pi * j / n for j in range(n + 1)]
        rangs = [[cu.point(a, rho, z) for a in angles] for rho, z in PROFIL]
        blanc, ombre = D.mat("E4E9F0", 0.25, 0.8, matiere="porcelaine"), D.mat("CBD3E2", 0.3, 0.7, matiere="porcelaine")
        bleu = D.mat("9ED9F5", 0.25, 0.8, matiere="porcelaine")
        r_moyen = sum(cu.eau) / len(cu.eau)
        arc = longueurs([(rho * r_moyen, z) for rho, z in PROFIL])
        tour = tour_uv(r_moyen, 24.0)

        def couleur(i, j):
            rho = PROFIL[i][0]
            if i >= N_INTERIEUR + len(LEVRE) - 1:
                return ombre
            if 0.97 <= rho <= 1.04 and i < N_INTERIEUR:
                return bleu   # trace du bloc WC à la ligne d'eau
            return blanc

        def garder(quad):
            m = centre_face(quad)
            r = math.hypot(m.x, m.y)
            return r >= cu.r_ile(math.atan2(m.y, m.x)) - 4   # caché sous l'île

        lot = D.Lot("Cuvette", [])
        bande(lot, rangs, couleur, garder=garder, uv=lambda i, j: (tour * j / n, arc[i]), poser=self.percer_creuse)
        lot.fin(lisse=True)
        # collision : intérieur et lèvre (pas le pied)
        nc = 48
        ac = [2 * math.pi * j / nc for j in range(nc + 1)]
        profil_col = INTERIEUR[::2] + [INTERIEUR[-1]] + LEVRE
        bande(collision, [[cu.point(a, rho, z) for a in ac] for rho, z in profil_col], lambda i, j: collision.materiaux[0],
              garder=garder, poser=self.percer_creuse)
        # mur invisible au-dessus du bord : on ne sort pas de la cuvette par un saut (faces vers l'intérieur, comme la paroi)
        bande(collision, [[cu.point(a, 1.17, z) for a in ac] for z in (40.0, 52.0, 64.0, 76.0)],
              lambda i, j: collision.materiaux[0], poser=self.percer)
        # l'île au milieu (mousse de savon) : empêche de couper par le centre
        ile = D.Lot("Ile de mousse", [])
        etages = [(0.0, 31.0), (0.35, 30.4), (0.65, 28.6), (0.85, 26.4), (0.97, 24.6), (1.06, 22.0)]
        rangs_ile = []
        for f, z in etages:
            rang = []
            for a in angles:
                r = cu.r_ile(a) * f
                x, y = math.cos(a) * r, math.sin(a) * r
                rang.append(Vector((x, y, min(z, cu.z_porcelaine(x, y) - 0.5) if f > 1.0 else z)))
            rangs_ile.append(rang)
        mousse = [D.mat("FFFFFF", 0.6, 0.2, matiere="mousse"), D.mat("E3F6FF", 0.6, 0.2, matiere="mousse")]
        # percée au ras des tuyaux : le bord de l'île entrait dans le haut de l'entrée du siphon (une plaque de mousse dans
        # le tuyau, et sa collision avec)
        bande(ile, rangs_ile, lambda i, j: mousse[(j // 6) % 2], poser=self.percer)
        h = self.hasard
        for _ in range(70):   # bulles de mousse (pas dans un tuyau)
            a = h.uniform(0, 2 * math.pi)
            f = h.uniform(0.2, 1.0)
            r = cu.r_ile(a) * f
            z = interpoler([(ff, zz) for ff, zz in etages], f)
            m_bulle, centre_bulle, rayon_bulle = h.choice(mousse), Vector((math.cos(a) * r, math.sin(a) * r, z)), h.uniform(1.5, 3.5)
            if any(tr.distance(centre_bulle, R_OUT + 4) < R_OUT + rayon_bulle for tr in self.trous):
                continue
            ile.sphere(m_bulle, centre_bulle, rayon_bulle, segments=14, anneaux=7)
        # savon rose géant et canards de bain sur l'île
        ile.boite(D.mat("FF9AC8", 0.25, 0.8), (0, 0, 33.5), (16, 9, 5))
        ile.sphere(D.mat("FF9AC8", 0.25, 0.8), (0, 0, 33.5), 1.0, echelle=(8.5, 4.6, 2.6), segments=24, anneaux=10)
        for k, a in enumerate((0.6, 2.4, 4.2)):
            r = cu.r_ile(a) * 0.55
            D.canard_geant(ile, Vector((math.cos(a) * r, math.sin(a) * r, 29.4)), 2.2 + 0.4 * k, cap=a + 1.6, inclinaison=0.1)
        ile.fin(lisse=True)
        bande(collision, [[Vector((p.x, p.y, p.z)) for p in rang[::max(1, n // 48)]] for rang in rangs_ile], lambda i, j: collision.materiaux[0],
              poser=self.percer)
        # eau de la cuvette (disque à la ligne d'eau), et son tourbillon d'écume
        eau = D.Lot("Eau cuvette", [mat_eau("Eau cuvette", "2FB4F0", 0.72, "BFF4FF")])
        rangs_eau = [[cu.point(a, rho, EAU_CUVETTE) for a in angles] for rho in (0.3, 0.6, 0.8, 0.9, 0.97, 1.0)]
        # percée au ras des tuyaux comme la porcelaine : le haut de l'entrée du siphon et le bas du bec de cuivre passent la
        # ligne d'eau, et la surface plate de la cuvette se voyait en travers de l'intérieur des tuyaux (pleins d'eau)
        for r0, r1 in zip(rangs_eau, rangs_eau[1:]):
            for j in range(len(r0) - 1):
                self.percer(eau, eau.materiaux[0], [r0[j], r1[j], r1[j + 1], r0[j + 1]])
        o = eau.fin()
        o.visible_shadow = False
        self.objets_eau.append(o)
        r_in = max(cu.ile) + 2.5
        r_out = min(cu.eau) - 2.5
        tour = D.Lot("Tourbillon", [D.mat("FFFFFF", 0.3, 0.3, emission=0.6, matiere="mousse")])
        for bras in range(4):
            rang_g, rang_d = [], []
            for k in range(41):
                t = k / 40
                a = 2 * math.pi * bras / 4 + t * 2.4
                r = r_in + (r_out - r_in) * t
                largeur = 1.6 * (1 - t) + 0.4
                for rang, dr in ((rang_g, -largeur), (rang_d, largeur)):
                    rang.append(Vector((math.cos(a) * (r + dr), math.sin(a) * (r + dr), 0.12)))
            tour.grille(tour.materiaux[0], [[d, g] for g, d in zip(rang_g, rang_d)], ferme=False)
        o = tour.fin(lisse=False)
        o.location = (0, 0, EAU_CUVETTE)
        o["perso"] = "tourbillon"
        info(f"tourbillon entre {r_in:.0f} et {r_out:.0f} m")
        # lunette violette posée sur le bord, abattant relevé derrière, réservoir contre le mur
        lunette = D.Lot("Lunette", [D.mat(A.VIOLET, 0.25, 0.8)])
        coupe = [(1.165, 41.6), (1.19, 43.3), (1.24, 43.6), (1.285, 42.6), (1.29, 41.3), (1.165, 41.6)]
        rangs_l = [[cu.point(a, rho, z) for a in angles] for rho, z in coupe]
        bande(lunette, rangs_l, lambda i, j: lunette.materiaux[0])
        lunette.fin(lisse=True)
        self.abattant()
        self.bloc_wc()

    def abattant(self):
        cu = self.cuvette
        r_dos = cu.r_eau(math.pi) * 1.25
        largeur = cu.r_eau(math.pi / 2) + cu.r_eau(-math.pi / 2)
        hauteur = 2 * cu.r_eau(0) * 1.15
        penche = math.radians(12)
        base = Vector((-r_dos - 3, 0, 43.0))
        haut = Vector((-math.sin(penche), 0, math.cos(penche)))
        centre = base + haut * (hauteur / 2)
        lot = D.Lot("Abattant", [])
        violet = D.mat(A.VIOLET, 0.25, 0.8)
        rotation = Matrix.Rotation(-penche, 3, "Y").to_quaternion()
        lot.sphere(violet, centre, 1.0, echelle=(2.4, largeur * 0.62, hauteur / 2), rotation=rotation, segments=48, anneaux=24)
        lot.sphere(D.mat(A.VIOLET_FONCE, 0.3, 0.6), centre + Vector((1.0, 0, 0)), 1.0, echelle=(1.8, largeur * 0.5, hauteur * 0.4),
                   rotation=rotation, segments=40, anneaux=20)
        for cote in (-1, 1):  # charnières
            lot.cone(D.mat("D8E2F0", 0.2, 0.9, matiere="metal"), base + Vector((0, cote * largeur * 0.22 - 4, 0)), base + Vector((0, cote * largeur * 0.22 + 4, 0)),
                     2.2, 2.2, segments=16)
        lot.fin()["perso"] = "toit"
        devant = Vector((math.cos(penche), 0, math.sin(penche)))
        texte = A.etiquette("PLOUF !", centre + devant * 3.4 + haut * 12, taille=19, hexa=A.JAUNE)
        texte.rotation_euler = (Matrix.Rotation(-penche, 4, "Y") @ Matrix.Rotation(math.pi / 2, 4, "Z")
                                @ Matrix.Rotation(math.pi / 2, 4, "X")).to_euler()
        texte.data.extrude = 0.8
        texte["perso"] = "toit"
        self.texte_abattant = texte

    def bloc_wc(self):
        """Bloc WC accroché au bord : c'est lui qui rend l'eau bleue."""
        cu = self.cuvette
        a = math.radians(40)
        bord = cu.point(a, 1.2, 41.8)
        lot = D.Lot("Bloc WC", [])
        dedans = cu.point(a, 1.09, 32.0)
        lot.cone(D.mat("F2F2F2", 0.3, 0.6), bord + Vector((0, 0, 1.5)), dedans + Vector((0, 0, 3)), 0.5, 0.5, segments=8)
        lot.boite(D.mat("FFFFFF", 0.3, 0.6), dedans, (5.0, 5.0, 6.0))
        lot.boite(D.mat("1FA8F0", 0.2, 0.6, emission=1.5, matiere="lampe"), dedans, (4.0, 4.0, 5.0))
        lot.fin(lisse=False)

    # --- salle de bain ------------------------------------------------------------------------
    def salle_de_bain(self):
        x0, x1, y0, y1 = MURS
        cu = self.cuvette
        pas = 4.0
        carreaux = [D.mat("E4E8F2", 0.35, 0.5, matiere="carrelage"), D.mat("A6D5EA", 0.35, 0.5, matiere="carrelage")]
        uv_carreau = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]   # un carreau de la texture par face

        def sous_toilettes(p):
            r = math.hypot(p.x, p.y)
            return r < cu.r_eau(math.atan2(p.y, p.x)) * 0.86

        sol = D.Lot("Sol", [])
        nx, ny = int((x1 - x0) / pas), int((y1 - y0) / pas)
        for i in range(nx):
            for j in range(ny):
                quad = [Vector((x0 + i * pas, y0 + j * pas, SOL)), Vector((x0 + (i + 1) * pas, y0 + j * pas, SOL)),
                        Vector((x0 + (i + 1) * pas, y0 + (j + 1) * pas, SOL)), Vector((x0 + i * pas, y0 + (j + 1) * pas, SOL))]
                m = centre_face(quad)
                if sous_toilettes(m):
                    continue
                self.percer(sol, carreaux[(int(i * pas // 12) + int(j * pas // 12)) % 2], quad, uv_carreau)
        sol.fin(lisse=False)["perso"] = "toit"
        # murs carrelés (frise violette) jusqu'au plafond, percés de la fenêtre au nord
        murs = D.Lot("Murs", [])
        menthe = D.mat("94DCC6", 0.3, 0.6, matiere="carrelage")
        blanc = D.mat("E2EDEA", 0.3, 0.6, matiere="carrelage")
        frise = D.mat(A.VIOLET, 0.3, 0.6, matiere="carrelage")
        coins = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        t = 12.0
        nh = int((PLAFOND - SOL) / t)
        tz = (PLAFOND - SOL) / nh
        fenetre_i, fenetre_j = (7, 15), (8, 15)   # carreaux retirés du mur nord (3e côté, de (x1, y1) vers (x0, y1))
        for k, ((ax, ay), (bx, by)) in enumerate(zip(coins, coins[1:])):
            nl = int(math.hypot(bx - ax, by - ay) / t)
            if k == 2:
                fx0, fx1 = ax + (bx - ax) * fenetre_i[1] / nl, ax + (bx - ax) * fenetre_i[0] / nl
            for i in range(nl):
                for j in range(nh):
                    if k == 2 and fenetre_i[0] <= i < fenetre_i[1] and fenetre_j[0] <= j < fenetre_j[1]:
                        continue
                    p = [Vector((ax + (bx - ax) * i / nl, ay + (by - ay) * i / nl, SOL + j * tz)),
                         Vector((ax + (bx - ax) * (i + 1) / nl, ay + (by - ay) * (i + 1) / nl, SOL + j * tz)),
                         Vector((ax + (bx - ax) * (i + 1) / nl, ay + (by - ay) * (i + 1) / nl, SOL + (j + 1) * tz)),
                         Vector((ax + (bx - ax) * i / nl, ay + (by - ay) * i / nl, SOL + (j + 1) * tz))]
                    z = SOL + (j + 0.5) * tz
                    m = frise if 60 < z < 72 else (menthe if (i + j) % 2 else blanc) if z < 60 else blanc
                    face_vers(murs, m, p, Vector(((x0 + x1) / 2, (y0 + y1) / 2, z)) - centre_face(p), uv=uv_carreau)
        fz0, fz1 = SOL + fenetre_j[0] * tz, SOL + fenetre_j[1] * tz
        peinture = D.mat("E6E3F0", 0.5, 0.2, matiere="defaut")
        plafond = [Vector((x0, y0, PLAFOND)), Vector((x1, y0, PLAFOND)), Vector((x1, y1, PLAFOND)), Vector((x0, y1, PLAFOND))]
        face_vers(murs, peinture, plafond, (0, 0, -1))
        # épaisseur du mur autour de la fenêtre (embrasure)
        e = 8.0
        for quad, vers in (([(fx0, y1, fz0), (fx1, y1, fz0), (fx1, y1 + e, fz0), (fx0, y1 + e, fz0)], (0, 0, 1)),
                           ([(fx0, y1, fz1), (fx1, y1, fz1), (fx1, y1 + e, fz1), (fx0, y1 + e, fz1)], (0, 0, -1)),
                           ([(fx0, y1, fz0), (fx0, y1 + e, fz0), (fx0, y1 + e, fz1), (fx0, y1, fz1)], (1, 0, 0)),
                           ([(fx1, y1, fz0), (fx1, y1 + e, fz0), (fx1, y1 + e, fz1), (fx1, y1, fz1)], (-1, 0, 0))):
            face_vers(murs, peinture, quad, vers)
        o = murs.fin(lisse=False)
        o["perso"] = "toit"
        o.visible_shadow = False
        self.murs = o
        self.fenetre = (fx0, fx1, fz0, fz1, y1)
        # le dehors : un grand ciel lumineux derrière la fenêtre (il éclaire la pièce, sans faire d'ombre au soleil)
        dehors = D.Lot("Ciel fenetre", [])
        ciel = D.mat("BFE9FF", 0.2, 0.2, emission=1.5, matiere="lampe")
        face_vers(dehors, ciel, [Vector((fx0 - 260, y1 + 70, SOL - 40)), Vector((fx1 + 260, y1 + 70, SOL - 40)),
                                 Vector((fx1 + 260, y1 + 70, PLAFOND + 320)), Vector((fx0 - 260, y1 + 70, PLAFOND + 320))], (0, -1, 0))
        dehors.fin(lisse=False)["perso"] = "ciel"
        # fenêtre : cadre, croisillons et rebord ; lampe au plafond
        deco = D.Lot("Salle de bain", [])
        cadre_m = D.mat("FFFFFF", 0.3, 0.6, matiere="plastique")
        yc = y1 + e * 0.55
        for x in (fx0 + 1.5, (fx0 + fx1) / 2, fx1 - 1.5):
            deco.boite(cadre_m, (x, yc, (fz0 + fz1) / 2), (3.0, 2.5, fz1 - fz0))
        for z in (fz0 + 1.5, (fz0 + fz1) / 2, fz1 - 1.5):
            deco.boite(cadre_m, ((fx0 + fx1) / 2, yc, z), (fx1 - fx0, 2.5, 3.0))
        deco.boite(cadre_m, ((fx0 + fx1) / 2, y1 - 2.5, fz0 - 1.0), (fx1 - fx0 + 10, 7.0, 2.0))   # rebord
        deco.cone(D.mat("D8E2F0", 0.3, 0.8, matiere="metal"), (25, 0, PLAFOND), (25, 0, PLAFOND - 14), 0.4, 0.4, segments=8)
        deco.sphere(D.mat("FFF2C9", 0.2, 0.3, emission=6.0, matiere="lampe"), (25, 0, PLAFOND - 22), 9, segments=24, anneaux=12)
        deco.sphere(D.mat(A.VIOLET, 0.3, 0.6, matiere="plastique"), (25, 0, PLAFOND - 16), 1.0, echelle=(12, 12, 5), segments=24, anneaux=8)
        # rouleau de papier toilette sur le mur sud
        rx, rz = 70.0, 78.0
        chrome = D.mat("D8E2F0", 0.15, 0.9, matiere="metal")
        papier = D.mat("FFFFFF", 0.7, 0.0, matiere="papier")
        deco.cone(chrome, (rx - 16, y0 + 0.5, rz), (rx - 16, y0 + 16, rz), 0.9, 0.9, segments=10)
        deco.cone(chrome, (rx - 16, y0 + 16, rz), (rx + 16, y0 + 16, rz), 0.9, 0.9, segments=10)
        deco.cone(papier, (rx - 13, y0 + 16, rz), (rx + 13, y0 + 16, rz), 12.0, 12.0, segments=32)
        deco.cone(D.mat("C68A4E", 0.8, 0.0, matiere="papier"), (rx - 13.2, y0 + 16, rz), (rx + 13.2, y0 + 16, rz), 3.5, 3.5, segments=16)
        deco.boite(papier, (rx, y0 + 4.2, rz - 26), (25.5, 0.5, 52))
        # ventouse dans un coin, balayette à côté des toilettes, tapis devant
        deco.sphere(D.mat("FF4B4B", 0.3, 0.6, matiere="plastique"), (140, 135, SOL), 1.0, echelle=(13, 13, 9), segments=24, anneaux=12)
        deco.cone(D.mat("C68A4E", 0.6, 0.1, matiere="bois"), (140, 135, SOL + 8), (158, 155, SOL + 95), 2.0, 2.0, segments=12)
        deco.cone(D.mat("FFFFFF", 0.3, 0.6, matiere="plastique"), (-40, -112, SOL), (-40, -112, SOL + 34), 11, 12.5, segments=24)
        deco.cone(D.mat(A.VIOLET, 0.3, 0.6, matiere="plastique"), (-40, -112, SOL + 30), (-44, -114, SOL + 90), 1.6, 1.6, segments=10)
        deco.sphere(D.mat(A.VIOLET_FONCE, 0.3, 0.6, matiere="plastique"), (-44, -114, SOL + 92), 3.2, segments=12, anneaux=6)
        deco.sphere(D.mat("FF9AC8", 0.9, 0.0, matiere="tissu"), (112, 0, SOL), 1.0, echelle=(30, 52, 1.8), segments=32, anneaux=8)
        # réservoir de la chasse d'eau contre le mur ouest, avec son bouton
        reservoir = D.mat("F7F5F0", 0.25, 0.8, matiere="porcelaine")
        deco.boite(reservoir, (x0 + 15, 0, 98), (30, 86, 76))
        deco.boite(reservoir, (x0 + 16, 0, 137.5), (33, 90, 3))
        deco.cone(chrome, (x0 + 16, 0, 139), (x0 + 16, 0, 141.5), 9, 9, segments=24)
        deco.cone(D.mat(A.CYAN, 0.2, 0.6, emission=0.8, matiere="lampe"), (x0 + 16, 0, 141.5), (x0 + 16, 0, 143), 7, 7, segments=24)
        deco.fin()["perso"] = "toit"
        self.lampe_plafond = Vector((25, 0, PLAFOND - 22))
        self.rayons = self.rayons_soleil()

    def rayons_soleil(self):
        """Rayons de soleil visibles dans l'air de la salle de bain : un prisme par carreau de la fenêtre, étiré le long
        du soleil jusqu'à la hauteur de l'eau de la cuvette. Dessinés en additif par Plouf/Rayons (bords et bout fondus) :
        u = 0 à la fenêtre, 1 au bout ; v = 0..1 en travers de chaque face. Pas de lightmap, pas d'ombre."""
        fx0, fx1, fz0, fz1, y1 = self.fenetre
        xm, zm = (fx0 + fx1) / 2, (fz0 + fz1) / 2
        carreaux = [(a, b, c, d) for a, b in ((fx0 + 3.0, xm - 1.5), (xm + 1.5, fx1 - 3.0))
                    for c, d in ((fz0 + 3.0, zm - 1.5), (zm + 1.5, fz1 - 3.0))]
        z_fin = EAU_CUVETTE + 2.0
        sommets, faces, uvs = [], [], []

        def bout(p):
            return p + SOLEIL * ((p.z - z_fin) / -SOLEIL.z)

        for xa, xb, za, zb in carreaux:
            coins = [Vector((xa, y1, za)), Vector((xb, y1, za)), Vector((xb, y1, zb)), Vector((xa, y1, zb))]
            for k in range(4):
                a, b = coins[k], coins[(k + 1) % 4]
                i = len(sommets)
                sommets += [a, b, bout(b), bout(a)]
                faces.append((i, i + 1, i + 2, i + 3))
                uvs += [(0.0, 0.0), (0.0, 1.0), (1.0, 1.0), (1.0, 0.0)]
        me = bpy.data.meshes.new("Rayons soleil")
        me.from_pydata([tuple(v) for v in sommets], [], faces)
        couche = me.uv_layers.new(name="UV")
        for poly in me.polygons:
            for li in poly.loop_indices:
                couche.data[li].uv = uvs[me.loops[li].vertex_index]
        me.update()
        o = bpy.data.objects.new("Rayons soleil", me)
        bpy.context.scene.collection.objects.link(o)
        o["perso"] = "lumiere"
        return o

    # --- éléments de jeu ------------------------------------------------------------------------
    def bouees(self):
        """Canards et bouées qui flottent le long de la piste dans la cuvette : on voit où passer."""
        c, W = self.c, self.c.largeur
        lot = D.Lot("Bouees cuvette", [])
        couleurs = [A.ORANGE, "FF6F91", A.CYAN, A.VIOLET]
        s, k = self.s_bec + 14, 0
        while s < self.s_trou - 10:
            for cote in (-1, 1):
                p = c.position(s, cote * (W / 2 + 2.0))
                t = c.tangente(s)
                if k % 3 == 0:
                    D.canard_geant(lot, Vector((p.x, p.y, EAU_CUVETTE - 0.45)), 0.9, cap=math.atan2(t.y, t.x), inclinaison=0.0)
                else:
                    D.bouee_anneau(lot, (p.x, p.y, EAU_CUVETTE + 0.05), 0.8, couleurs[k % 4])
            s, k = s + 9, k + 1
        lot.fin()

    def depart(self):
        c = self.c
        damier = D.Lot("Ligne de depart", [D.mat_damier("FFFFFF", "1A0B4C", 1.0)])
        damier.face(damier.materiaux[0], [self.coupe(s, [(u, EAU_EGOUT + 0.06)])[0] for s, u in
                                          ((-1.5, -CHENAL), (1.5, -CHENAL), (1.5, CHENAL), (-1.5, CHENAL))])
        damier.fin(lisse=False)
        t = c.tangente(0)
        plat = Vector((t.x, t.y, 0)).normalized()
        n = c.normale(0)
        sommet = Vector((c.centre(0).x, c.centre(0).y, 8.2))
        tourne = Quaternion((0, 0, 1), math.atan2(n.y, n.x))
        panneau = D.Lot("Panneau", [D.mat(A.VIOLET_FONCE, 0.4, 0.4)])
        panneau.boite(panneau.materiaux[0], sommet, (20.0, 0.8, 3.6), rotation=tourne)
        for dz in (-2.05, 2.05):
            panneau.boite(D.mat_damier("FFFFFF", "1A0B4C", 0.5), sommet + Vector((0, 0, dz)), (20.0, 0.85, 0.5), rotation=tourne)
        for cote in (-1, 1):  # chaînes jusqu'à la voûte
            q = sommet + n * cote * 8
            panneau.cone(D.mat("8C86A8", 0.4, 0.6), q, q + Vector((0, 0, 4.5)), 0.2, 0.2, segments=6)
        panneau.fin(lisse=False)
        for sens in (-1, 1):
            face = plat * sens
            texte = A.etiquette(NOM, sommet + face * 0.45 - Vector((0, 0, 0.85)), taille=2.0, hexa=A.JAUNE)
            texte.rotation_euler = (math.radians(90), 0, math.atan2(face.y, face.x) + math.pi / 2)

    def cerceau(self):
        """Cerceau à la sortie du tuyau de cuivre : on le traverse en volant au-dessus de la cuvette."""
        c = self.c
        s = self.s_bec + 6
        t = c.tangente(s)
        plat = Vector((t.x, t.y, 0)).normalized()
        centre = c.centre(s)
        centre.z = c.centre(self.s_bec).z + 3.0
        R = 5.5
        lot = D.Lot("Cerceau de la cascade", [])
        lot.tore(D.mat(A.ORANGE, 0.25, 0.6, emission=1.5), centre, R, 0.7, direction=plat, segments=(48, 12))
        jaune = D.mat(A.JAUNE, 0.25, 0.6, emission=1.5)
        e1, e2 = c.normale(s), Vector((0, 0, 1))
        for k in range(10):
            a = 2 * math.pi * k / 10
            p1 = centre + (e1 * math.cos(a - 0.14) + e2 * math.sin(a - 0.14)) * R
            p2 = centre + (e1 * math.cos(a + 0.14) + e2 * math.sin(a + 0.14)) * R
            lot.cone(jaune, p1, p2, 0.75, 0.75, segments=16)
        lot.fin()
        return centre, plat, R

    def bouche(self, s, vers, eau, vitesse, nom, couleur):
        """Bouche d'un tuyau plein qui touche une eau plate : centre, direction de l'eau, « haut » du cercle, niveau de l'eau."""
        t, _nh, b = cadre(self.c, s)
        return {"nom": nom, "s": s, "vers": vers, "centre": axe(self.c, s), "direction": t * vers, "haut": b, "rayon": R_IN,
                "eau": eau, "vitesse": vitesse, "couleur": couleur}

    def haut_du_jet(self, jet, x):
        """Hauteur du dessus de la gerbe à x m (à l'horizontale) de la bouche : chaque goutte part à la vitesse de l'eau
        dans l'axe du tuyau et tombe (même calcul que la gerbe d'Unity, ConstructeurEclairage.Gerbes)."""
        d = jet["direction"]
        tau = x / max(math.hypot(d.x, d.y) * jet["vitesse"], 1e-3)
        return (jet["centre"].z + jet["haut"].z * jet["rayon"] * (1 + ETALEMENT * tau) + d.z * jet["vitesse"] * tau
                - 0.5 * GRAVITE * tau * tau)

    def cascade(self):
        """Les tuyaux pleins qui débouchent à l'air crachent toute leur eau, comme une buse d'égout : la bouche du tuyau de
        cuivre dans la cuvette, la descente dans le canal, et l'entrée du tuyau de cuivre (après la ligne d'arrivée : on
        plonge dans la gerbe pour entrer). Gerbe, bouillon, embruns et brume sont faits dans Unity à partir de « jets ».
        Dans les aperçus Blender, des boules d'écume figées montrent celle de la cuvette."""
        self.jets = [self.bouche(self.s_bec, 1, EAU_CUVETTE, 11.0, "Cuvette", "5BBFD6"),
                     self.bouche(self.s_c0, 1, EAU_EGOUT, 9.0, "Canal", "3F7F66"),
                     self.bouche(self.s_c1, -1, EAU_EGOUT, 9.0, "Cuivre", "3F7F66")]
        for j in self.jets:
            x = 0.0
            while self.haut_du_jet(j, x) > j["eau"] and x < 80:
                x += 0.25
            info(f"gerbe {j['nom']} : bouche a s = {j['s']:.0f}, retombe a {x:.1f} m")
        if EXPORT:
            return
        c, h = self.c, self.hasard
        lot = D.Lot("Cascade", [])
        m, m2 = D.mat("FFFFFF", 0.15, 0.6, emission=0.4), D.mat(A.CYAN_CLAIR, 0.1, 0.8, emission=0.3)
        o = axe(c, self.s_bec)
        t = c.tangente(self.s_bec)
        plat = Vector((t.x, t.y, 0)).normalized()
        bouche = o - Vector((0, 0, R_IN * 0.6))
        q = o + plat * 15
        for _ in range(60):
            d = h.uniform(0, 14)
            chute = (d / 14) ** 2 * (o.z - R_IN * 0.6 - EAU_CUVETTE)
            p = bouche + plat * d + c.normale(self.s_bec) * h.uniform(-5, 5) - Vector((0, 0, chute))
            lot.sphere(h.choice((m, m2)), p, h.uniform(0.6, 1.4), segments=10, anneaux=5)
        D.eclaboussure(lot, (q.x, q.y, EAU_CUVETTE + 0.05), 3.0, h, gouttes=not EXPORT)
        lot.fin()

    # --- tout ----------------------------------------------------------------------------------
    def construire(self):
        self.objets_eau = []
        D.MATIERE_DEFAUT = "plastique"   # canards, bouées, panneaux... : jouets en plastique
        collision = D.Lot("Collision", [D.mat("FF00FF", 0.5, 0.0)])
        self.canal(collision)
        info("canal")
        for debut, fin, nom in self.tuyaux:
            self.tuyau(debut, fin, nom, collision)
        info("tuyaux")
        self.les_toilettes(collision)
        info("cuvette")
        self.salle_de_bain()
        info("salle de bain")
        self.bouees()
        self.depart()
        self.cascade()
        so = self.so
        self.liste_anneaux = [(so(2) + 2, DECAL, 0.0), (so(18) + 2, DECAL, 0.0), (so(23) + 3, DECAL, 0.0)]
        NL.anneaux_turbo(self.c, self.liste_anneaux)
        self.cerceau_jeu = self.cerceau()
        h_cuvette = EAU_CUVETTE + 0.4
        self.lignes_perles = [(so(28) + 4, -3.5, 1.2), (so(29) + 6, 3.5, 1.2), (so(1) + 2, 0.0, 3.0), (so(3) - 6, 2.5, 3.0),
                              (so(8) + 2, -3.0, None), (so(10) + 6, 3.0, None), (so(12) + 2, -3.0, None), (so(17) + 2, 0.0, 3.0),
                              (so(20) - 2, 3.0, 3.0), (so(24) - 2, -2.5, 3.0)]
        self.lignes_perles = [(s, u, h if h is not None else h_cuvette - self.c.centre(s).z) for s, u, h in self.lignes_perles]
        NL.perles(self.c, self.lignes_perles)
        o = collision.fin(lisse=False)
        o["perso"] = "collision"
        o.hide_render = True
        self.collision = o
        info("jeu", len(o.data.polygons), "faces de collision")


# ---------------------------------------------------------------------------
# Export vers Unity
# ---------------------------------------------------------------------------
COULEURS_EAU = {"Eau egout": ("2A6F5E", 0.86)}   # la cuvette : couleur selon la profondeur (teinte_cuvette)


def sondes_reflets(niv):
    """Sondes de reflets du jeu (Unity) : boîtes (min, max) en repère Blender, et si le reflet suit la boîte (pièce, canal)."""
    c, L = niv.c, niv.c.longueur
    x0, x1, y0, y1 = MURS
    sondes = [{"centre": (25.0, 0.0, 48.0), "min": (x0, y0, SOL), "max": (x1, y1, PLAFOND), "boite": True, "importance": 1}]

    def boite(points, marge=1.0):
        lo = [min(p[k] for p in points) - marge for k in range(3)]
        hi = [max(p[k] for p in points) + marge for k in range(3)]
        return lo, hi

    profil = niv.profil_canal()
    debut, fin = niv.s_c0, niv.s_c1 + L
    n = max(1, round((fin - debut) / 60))
    for k in range(n):
        a, b = debut + (fin - debut) * k / n, debut + (fin - debut) * (k + 1) / n
        pts = [q for s in (a, (a + b) / 2, b) for q in niv.coupe(s, profil)]
        lo, hi = boite(pts)
        centre = niv.coupe((a + b) / 2, [(0.0, 3.0)])[0]
        sondes.append({"centre": tuple(centre), "min": lo, "max": hi, "boite": True, "importance": 2})
    for d, f, _nom in niv.tuyaux:
        n = max(1, round((f - d) / 45))
        for k in range(n):
            a, b = d + (f - d) * k / n, d + (f - d) * (k + 1) / n
            pts = [q for i in range(7) for q in anneau(c, a + (b - a) * i / 6, R_OUT, 12)]
            lo, hi = boite(pts)
            sondes.append({"centre": tuple(axe(c, (a + b) / 2)), "min": lo, "max": hi, "boite": False, "importance": 3})
    return sondes


def exporter(niv, dossier):
    import export_unity as X
    c = niv.c
    X.PROFONDEUR = niv.profondeur
    scene = bpy.context.scene
    eaux = []
    cu = niv.cuvette
    clair, profond = A.couleur("63E6F2"), A.couleur("1C86DA")

    def teinte_cuvette(i, co):
        """Eau du bloc WC : claire et transparente sur les bords (peu profonds), bleu franc au milieu."""
        prof = max(0.0, EAU_CUVETTE - cu.z_porcelaine(co.x, co.y))
        f = min(1.0, prof / 9.0)
        c = [clair[k] * (1 - f) + profond[k] * f for k in range(3)]
        return tuple(c) + (0.3 + 0.55 * (1 - math.exp(-prof * 0.16)),)

    for obj in niv.objets_eau:
        if obj.name == "Eau cuvette":
            NL.colorer_sommets(obj, teinte_cuvette)
        else:
            hexa, alpha = COULEURS_EAU[obj.name]
            couleur = A.couleur(hexa)[:3] + (alpha,)
            NL.colorer_sommets(obj, lambda i, co, couleur=couleur: couleur)
        X.un_seul_materiau(obj)
        eaux.append(obj)
    collision = niv.collision
    X.un_seul_materiau(collision)
    exclus = {"Perles"}
    autres = [o for o in scene.objects if o.type in ("MESH", "CURVE", "FONT") and o not in eaux and o is not collision
              and o.name not in exclus and o.get("perso") not in ("rayon", "brume", "lumiere")]
    prets = X.preparer(autres)
    tourbillon = [o for o in prets if o.get("perso") == "tourbillon"]
    # l'eau aussi en carreaux : seuls ceux devant la caméra sont dessinés
    objets = X.decouper([o for o in prets if o not in tourbillon] + [collision], taille=80.0) + X.decouper(eaux, taille=80.0, minimum=0) + tourbillon
    X.uv_lightmap(objets)   # seulement ceux qui ont un calque « Lightmap » (pas l'eau ni les collisions)
    X.un_seul_materiau(niv.rayons)
    objets.append(niv.rayons)   # rayons de soleil : tels quels
    print(f"DECOUPE -> {len(objets)} objets", flush=True)
    X.exporter_fbx(objets, os.path.join(dossier, "Modeles", "Niveaux", FICHIER + ".fbx"))

    def v(p):
        return [round(p[0], 3), round(p[1], 3), round(p[2], 3)]

    centre, direction, rayon = niv.cerceau_jeu
    so, L = niv.so, c.longueur

    def bouche(j):
        return {"nom": j["nom"], "bouche": v(j["centre"]), "direction": v(j["direction"]), "haut": v(j["haut"]),
                "rayon": j["rayon"], "eau": j["eau"], "vitesse": j["vitesse"], "couleur": j["couleur"]}
    donnees = {
        "nom": NOM,
        "repere": "Blender (x, y, z), z vers le haut ; eau des egouts z = 0, eau de la cuvette z = 24",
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
        # par point du tracé : hauteur de l'eau et milieu (0 égouts, 1 tuyau, 2 cuvette)
        # (à la sortie des tuyaux qui crachent, l'eau descend avec le dessus de la gerbe : on sort porté par l'eau)
        # hauteur de l'eau le long du tracé, sans les gerbes : Unity (Piste.Surface(s, p)) monte l'eau dans le jet et ne
        # remplit les tuyaux que dedans, selon la position (sinon on nageait dans le vide à côté du jet ou par-dessus un tuyau)
        "surfaces": [round(niv.surface(i * c.pas), 2) for i in range(c.n)],
        "tuyau": {"decalage": DECAL, "rayon": R_IN,
                  # bouts des tuyaux qui débouchent dans la cuvette (dedans : sens de l'intérieur du tuyau le long de la piste)
                  "bouches": [{"s": round(s, 2), "dedans": d} for s, d in getattr(niv, "bouches_cuvette", [])]},
        "milieux": [niv.milieu(i * c.pas) for i in range(c.n)],
        "ambiances": [
            {"nom": "egouts", "eau": "2A6B57", "densite": 0.04, "air": "3B2F52", "densite_air": 0.012},
            {"nom": "tuyau", "eau": "2F7F8C", "densite": 0.022, "air": "3B2F52", "densite_air": 0.01},
            {"nom": "cuvette", "eau": "35BDF2", "densite": 0.025, "air": "DDEFF7", "densite_air": 0.0009},
        ],
        # courants (m/s le long de la piste) ; "chasse" : seulement pendant la chasse d'eau
        "courants": [
            {"debut": round(niv.s_c0, 1), "fin": round(L, 1), "force": 2.5, "chasse": False},
            {"debut": 0.0, "fin": round(niv.s_c1, 1), "force": 2.5, "chasse": False},
            {"debut": round(niv.s_bec + 5, 1), "fin": round(niv.s_trou - 8, 1), "force": 3.5, "chasse": False},
            {"debut": round(niv.s_trou - 18, 1), "fin": round(niv.s_trou + 15, 1), "force": 5.0, "chasse": False},
            {"debut": round(niv.s_bec + 5, 1), "fin": round(niv.s_trou + 20, 1), "force": 10.0, "chasse": True},
        ],
        "chasse": {"periode": 25.0, "duree": 5.0},
        "tourbillon": v((0, 0, EAU_CUVETTE)),
        # tuyaux pleins qui crachent dans une eau plate (gerbes) : fabriqués dans Unity (ConstructeurEclairage.Gerbes) ;
        # bouche = centre du cercle, direction = sens de l'eau, haut = haut du cercle
        "jets": [bouche(j) for j in niv.jets],
        # éclairage précalculé dans Unity (lightmaps) : soleil par la fenêtre, lampes du canal, plafonnier ; sondes de reflets
        "eclairage": {
            "soleil": {"direction": v(SOLEIL), "couleur": "FFD9A6", "intensite": 3.4},
            "ciel": "9CC9F0",
            "lampes": [{"position": v(p), "couleur": "D7FF8A", "intensite": 3.5, "portee": 24.0} for p in niv.lampes_canal]
            + [{"position": v(p), "couleur": couleur, "intensite": force, "portee": 19.0} for p, couleur, force in niv.lampes_tuyaux]
            + [{"position": v(niv.lampe_plafond), "couleur": "FFE2B0", "intensite": 0.6, "portee": 340.0}],
            "sondes": [{"centre": v(o["centre"]), "min": v(o["min"]), "max": v(o["max"]), "boite": o["boite"], "importance": o["importance"]}
                       for o in sondes_reflets(niv)],
            "fenetre": [round(x, 3) for x in niv.fenetre],
            # lumière absorbée par mètre d'eau (r, g, b) : canal verdâtre en bas, cuvette bleue au-dessus de « separation » (z)
            "absorption": {"bas": [0.3, 0.1, 0.2], "haut": [0.26, 0.075, 0.03], "separation": 8.0},
        },
    }
    chemin = os.path.join(dossier, "Donnees", FICHIER + ".json")
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(donnees, f)
    info("export", chemin)


# ---------------------------------------------------------------------------
# Vues
# ---------------------------------------------------------------------------
def poser(groupe, nom, c, s, u, roulis=0.0, niveau=None, hauteur=1.31, tangage=0.0, suivre=True):
    """Place un coureur : à la surface (niveau = hauteur de l'eau) ou dans l'eau, en suivant la pente de la piste."""
    t = c.tangente(s)
    plat = Vector((t.x, t.y, 0)).normalized()
    pente = math.asin(max(-1.0, min(1.0, t.z))) if suivre and niveau is None else 0.0
    p = c.position(s, u)
    pz = S.PLACES[nom][2]
    p.z = (niveau - 0.05 - pz) if niveau is not None else (p.z + hauteur - pz)
    groupe.location = p
    groupe.rotation_mode = "XYZ"
    groupe.rotation_euler = (-(pente + tangage), math.radians(roulis), math.atan2(plat.y, plat.x) + math.pi / 2)
    return groupe.location.copy()


def main():
    global EXPORT
    args = sys.argv[sys.argv.index("--") + 1:]
    dossier = os.path.abspath(args[0])
    vues = args[1].split(",") if len(args) > 1 and args[1] else ["plan", "aerienne", "cuvette", "chute", "egout", "tuyau"]
    rapide = "rapide" in args[2:]
    EXPORT = "export" in vues
    if EXPORT:
        D.QUALITE = 0.5
    os.makedirs(dossier, exist_ok=True)
    hasard = random.Random(2026)
    scene = A.nouvelle_scene()
    D.vider_cache()
    A.debut("decor")
    niv = Niveau(hasard)
    c = niv.c
    niv.construire()
    if EXPORT:
        exporter(niv, dossier)
        return

    # lumières : soleil (les murs ne font pas d'ombre), lampe du plafond, lampes du canal, lumière dans les tuyaux
    monde = bpy.data.worlds.new("Salle de bain")
    scene.world = monde
    try:
        monde.use_nodes = True
    except Exception:
        pass
    monde.node_tree.nodes.clear()
    fond = monde.node_tree.nodes.new("ShaderNodeBackground")
    fond.inputs["Color"].default_value = A.couleur("CFE3F2")
    fond.inputs["Strength"].default_value = 0.3
    monde.node_tree.links.new(fond.outputs["Background"], monde.node_tree.nodes.new("ShaderNodeOutputWorld").inputs["Surface"])
    soleil = NL.soleil(scene)
    soleil.rotation_euler = (math.radians(40), math.radians(10), math.radians(200))
    soleil.data.energy = 2.2
    lampe(scene, "Lampe du plafond", niv.lampe_plafond - Vector((0, 0, 12)), 4.0e5, "FFF2C9", 8.0)
    for k, p in enumerate(niv.lampes_canal):
        lampe(scene, f"Lampe canal {k}", p, 2500, "D7FF8A", 1.0)
    for debut, fin, _nom in niv.tuyaux:
        s = debut + 8
        while s < fin - 4:
            lampe(scene, "Lampe tuyau", axe(c, s), 700, niv.couleurs_tuyau(s)[2], 2.0)
            s += 16
    # brume verte sous l'eau des égouts (seulement là)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-80, -20, (FOND_CANAL + EAU_EGOUT) / 2 - 0.5))
    cube = bpy.context.view_layer.objects.active
    cube.name, cube.scale = "Brume egout", (260, 220, -FOND_CANAL - 0.9)
    cube["perso"] = "brume"
    m = bpy.data.materials.new("Brume egout")
    try:
        m.use_nodes = True
    except Exception:
        pass
    m.node_tree.nodes.clear()
    sortie = m.node_tree.nodes.new("ShaderNodeOutputMaterial")
    volume = m.node_tree.nodes.new("ShaderNodeVolumePrincipled")
    volume.inputs["Color"].default_value = A.couleur("4FA884")
    volume.inputs["Density"].default_value = 0.08
    m.node_tree.links.new(volume.outputs["Volume"], sortie.inputs["Volume"])
    cube.data.materials.append(m)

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
    donnees = bpy.data.cameras.new("Camera")
    donnees.clip_end = 4000
    cam = bpy.data.objects.new("Camera", donnees)
    scene.collection.objects.link(cam)
    scene.camera = cam
    so = niv.so
    toits = [o for o in scene.objects if o.get("perso") == "toit"]

    def montrer_toits(oui):
        for o in toits:
            o.hide_render = not oui

    def rendre(nom):
        A.rendre(scene, os.path.join(dossier, nom))
        info("rendu", nom)

    def peloton(s0, niveau=None, hauteur=1.31):
        for nom, ds, u, roulis in NL.PLACEMENT:
            poser(groupes[nom], nom, c, s0 + ds, u, roulis, niveau=niveau, hauteur=hauteur)

    if "plan" in vues:
        montrer_toits(False)
        peloton(so(9) - 10, niveau=EAU_CUVETTE)
        donnees.type, donnees.ortho_scale = "ORTHO", 330
        cam.location = (-48, -8, 400)
        cam.rotation_euler = (0, 0, 0)
        donnees.clip_end = 1000
        rendre("plan.png")
        montrer_toits(True)

    if "aerienne" in vues:
        peloton(so(9) - 10, niveau=EAU_CUVETTE)
        niv.murs.hide_render = True
        donnees.type, donnees.lens = "PERSP", 24
        NL.viser(cam, Vector((185, -105, 150)), Vector((-30, -5, 22)))
        rendre("vue_aerienne.png")
        niv.murs.hide_render = False

    if "cuvette" in vues:
        s0 = so(9) - 4
        peloton(s0, niveau=EAU_CUVETTE)
        donnees.type, donnees.lens = "PERSP", 24
        q, cible = c.position(s0 - 12, 2.5), c.position(s0 + 26, -2.0)
        NL.viser(cam, Vector((q.x, q.y, EAU_CUVETTE + 2.8)), Vector((cible.x, cible.y, EAU_CUVETTE + 5.0)))
        rendre("vue_cuvette.png")

    if "chute" in vues:
        sb = niv.s_bec
        centre, _d, _r = niv.cerceau_jeu
        poser(groupes["poisson-globe"], "poisson-globe", c, sb + 6, 0.3, 8, hauteur=0, tangage=0.15)
        groupes["poisson-globe"].location.z = centre.z - S.PLACES["poisson-globe"][2] - 0.6
        poser(groupes["pieuvre"], "pieuvre", c, sb - 4, 3.0, -6)
        poser(groupes["poisson-clown"], "poisson-clown", c, sb + 20, -3.0, 5, niveau=EAU_CUVETTE)
        poser(groupes["crabe"], "crabe", c, sb + 28, 3.5, -4, niveau=EAU_CUVETTE)
        for nom in ("blobfish", "huitre"):
            groupes[nom].location = (0, 0, -500)
        donnees.type, donnees.lens = "PERSP", 22
        q = c.position(sb + 40, -9.0)
        NL.viser(cam, Vector((q.x, q.y, EAU_CUVETTE + 4.5)), centre - Vector((0, 0, 1.0)))
        rendre("vue_chute.png")

    if "egout" in vues:
        peloton(8.0, niveau=EAU_EGOUT)
        donnees.type, donnees.lens = "PERSP", 22
        q, cible = c.position(-24, 2.0), c.position(30, -1.0)
        NL.viser(cam, Vector((q.x, q.y, 3.0)), Vector((cible.x, cible.y, 3.0)))
        rendre("vue_egout.png")

    if "tuyau" in vues:
        s0 = so(1) + 6
        peloton(s0, hauteur=2.6)
        donnees.type, donnees.lens = "PERSP", 20
        NL.viser(cam, axe(c, s0 - 12) - Vector((0, 0, 1.0)), axe(c, s0 + 30) - Vector((0, 0, 1.5)))
        rendre("vue_tuyau.png")


if __name__ == "__main__":
    main()
