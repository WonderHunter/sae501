# Circuit "Volcan Plouf" : course tropicale, une partie sous l'eau et une partie à la surface d'un lagon
# (île paradisiaque, volcan). La piste est en sable et monte et descend : on joue aussi en hauteur.
#   blender.exe -b -P niveau_lagon.py -- <dossier de sortie> [plan,aerienne,lagon,saut,faille] [rapide]
# Rend les vues demandées (toutes par défaut) et écrit plan_reperes.json (zones, tracé, profil d'altitude).
# Le niveau de la mer est à z = 0.
import json
import math
import os
import random
import sys
import time

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Quaternion, Vector, kdtree, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atelier as A  # noqa: E402
import decor as D  # noqa: E402
import persos as P  # noqa: E402
import seabob as S  # noqa: E402

NOM = "VOLCAN PLOUF"
LARGEUR = 16.0
ILE = Vector((0.0, 0.0))      # centre de l'île
VOLCAN = Vector((-4.0, 4.0))  # centre du cratère
R_RIVAGE, R_RECIF = 39.0, 88.0
# tracé (x, y, z) : la courbe passe par chaque point ; z < 0 = sous l'eau
POINTS = [
    (0, -106, -14), (-42, -110, -14), (-82, -93, -15), (-110, -60, -18),   # départ, jardin de corail
    (-123, -22, -25), (-125, 14, -31), (-112, 49, -27),                   # la faille
    (-90, 70, -15), (-66, 79, -5), (-50, 76, 1.0),                        # la remontée et le grand saut
    (-34, 66, -0.4), (-8, 60, -0.4), (24, 54, -0.4), (50, 34, -0.4), (60, 4, -0.4), (55, -26, -0.5),  # le lagon
    (46, -52, -2), (44, -78, -6), (32, -98, -11),                         # la passe : on replonge
]
# chaque zone commence à un point du tracé
ZONES = [("depart", 0), ("jardin", 1), ("faille", 4), ("remontee", 7), ("lagon", 10), ("passe", 16)]
LIT = LARGEUR / 2 + 2.0   # demi-largeur du lit de sable aplani sous la piste
TALUS = 11.0              # distance sur laquelle le relief rejoint le lit de la piste
MOTUS = [ILE + Vector((math.cos(math.radians(a)), math.sin(math.radians(a)))) * (R_RECIF + 1) for a in (28, 192, 255)]

DEBUT = time.time()
CIRCUIT = None


def info(*texte):
    print(f"[{time.time() - DEBUT:6.1f} s]", *texte, flush=True)


def lisse(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------------------
# Tracé en 3D
# ---------------------------------------------------------------------------
class Circuit:
    def __init__(self, points, largeur=LARGEUR, pas=1.0):
        pts = [Vector(p) for p in points]
        dense, n = [], len(pts)
        for i in range(n):  # spline de Catmull-Rom fermée
            p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
            for k in range(30):
                t = k / 30
                dense.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
        cumul = [0.0]
        for i in range(1, len(dense) + 1):
            cumul.append(cumul[-1] + (dense[i % len(dense)] - dense[i - 1]).length)
        self.longueur = cumul[-1]
        self.s_points = [cumul[i * 30] for i in range(n)]  # distance à laquelle on passe chaque point du tracé
        self.n = int(self.longueur / pas)
        self.pas = self.longueur / self.n
        self.points, j = [], 0
        for i in range(self.n):  # points régulièrement espacés
            s = i * self.pas
            while cumul[j + 1] < s:
                j += 1
            t = (s - cumul[j]) / (cumul[j + 1] - cumul[j])
            self.points.append(dense[j].lerp(dense[(j + 1) % len(dense)], t))
        self.largeur = largeur
        self.arbre = kdtree.KDTree(self.n)
        for i, p in enumerate(self.points):
            self.arbre.insert((p.x, p.y, 0), i)
        self.arbre.balance()

    def _ou(self, s):
        f = (s / self.pas) % self.n
        return int(f), f - int(f)

    def centre(self, s):
        i, t = self._ou(s)
        return self.points[i].lerp(self.points[(i + 1) % self.n], t)

    def tangente(self, s):
        """Direction de la piste en 3D (elle monte et descend)."""
        i, t = self._ou(s)
        a = (self.points[(i + 2) % self.n] - self.points[i - 2]).normalized()
        b = (self.points[(i + 3) % self.n] - self.points[(i - 1) % self.n]).normalized()
        return a.lerp(b, t).normalized()

    def normale(self, s):
        t = self.tangente(s)
        plat = Vector((t.x, t.y, 0)).normalized()
        return Vector((-plat.y, plat.x, 0))  # vers la gauche, à l'horizontale

    def position(self, s, u=0.0, hauteur=0.0):
        """Point à la distance s le long de la piste, décalé de u sur le côté (u > 0 : à gauche), hauteur au-dessus du sable."""
        return self.centre(s) + self.normale(s) * u + Vector((0, 0, hauteur))

    def distance(self, x, y):
        _co, i, d = self.arbre.find((x, y, 0))
        return d, i

    def zone(self, s):
        s = s % self.longueur
        nom = ZONES[0][0]
        for z, k in ZONES:
            if s >= self.s_points[k]:
                nom = z
        return nom

    def bornes(self):
        """(nom, début, fin) de chaque zone, en fraction du tour."""
        debuts = [(nom, self.s_points[k] / self.longueur) for nom, k in ZONES]
        return [(nom, f, debuts[i + 1][1] if i + 1 < len(debuts) else 1.0) for i, (nom, f) in enumerate(debuts)]


# ---------------------------------------------------------------------------
# Relief : île, volcan, lagon, récif, pente vers le large, puis le lit de la piste
# ---------------------------------------------------------------------------
def rayons(x, y):
    """Rayon du rivage et rayon de la barrière de corail dans la direction de (x, y)."""
    a = math.atan2(y - ILE.y, x - ILE.x)
    ondule = 4.0 * math.sin(3 * a + 1.0) + 2.5 * math.sin(5 * a + 2.3) + 3.0 * noise.noise(Vector((math.cos(a) * 1.3, math.sin(a) * 1.3, 4.2)))
    return R_RIVAGE + ondule, R_RECIF + 0.5 * ondule


V_RAYON, V_HAUT, V_CRATERE = 27.0, 54.0, 6.5
RIM = V_HAUT * (1 - V_CRATERE / V_RAYON) ** 1.5  # hauteur du bord du cratère


def volcan_h(x, y):
    v = math.hypot(x - VOLCAN.x, y - VOLCAN.y)
    if v >= V_RAYON:
        return 0.0
    if v >= V_CRATERE:
        return V_HAUT * (1 - v / V_RAYON) ** 1.5
    return RIM - 8 * (1 - (v / V_CRATERE) ** 2)


def fond(x, y):
    """Relief naturel, sans la piste."""
    r = math.hypot(x - ILE.x, y - ILE.y)
    ri, rr = rayons(x, y)
    bosses = noise.noise(Vector((x * 0.035, y * 0.035, 0.7)))
    if r < ri:
        t = ri - r
        h = min(2.2, 0.32 * t) + max(0.0, t - 7) * 0.1 + 0.6 * bosses * lisse(t / 6)
    else:
        h = -4.6 * lisse((r - ri) / 10) + 0.5 * bosses
    h += -12.0 * lisse((r - rr) / 28) - 12.0 * lisse((r - rr - 40) / 90)
    h += 4.4 * math.exp(-((r - rr) / 5.5) ** 2)
    for m in MOTUS:
        h = max(h, 2.6 - 0.045 * ((x - m.x) ** 2 + (y - m.y) ** 2))
    vh = volcan_h(x, y)
    if vh:
        h += vh * (1 + 0.06 * noise.noise(Vector((x * 0.12, y * 0.12, 3.3))))
    return h


def sol(x, y):
    """Hauteur du sol : le relief rejoint le lit de la piste (on creuse une faille, on remblaie un banc de sable)."""
    h = fond(x, y)
    d, i = CIRCUIT.distance(x, y)
    if d > LIT + TALUS:
        return h
    lit = CIRCUIT.points[i].z - 0.3
    if d < LIT:
        return lit
    return lit + (h - lit) * lisse((d - LIT) / TALUS)


def ici(x, y, dz=0.0):
    return Vector((x, y, sol(x, y) + dz))


# ---------------------------------------------------------------------------
# Matériaux du sol et de l'eau
# ---------------------------------------------------------------------------
def _melange(arbre, sorte, fac, a, b):
    """Nœud Mix (couleur 'RGBA' ou nombre 'FLOAT') : a, b = sockets ou valeurs."""
    n = arbre.nodes.new("ShaderNodeMix")
    n.data_type = sorte
    genre = "RGBA" if sorte == "RGBA" else "VALUE"
    facteur = next(s for s in n.inputs if s.name == "Factor" and s.type == "VALUE")
    entree_a = next(s for s in n.inputs if s.name == "A" and s.type == genre)
    entree_b = next(s for s in n.inputs if s.name == "B" and s.type == genre)
    for entree, valeur in ((facteur, fac), (entree_a, a), (entree_b, b)):
        if isinstance(valeur, bpy.types.NodeSocket):
            arbre.links.new(valeur, entree)
        else:
            entree.default_value = valeur
    return next(s for s in n.outputs if s.name == "Result" and s.type == genre)


def _calcul(arbre, operation, a, b=0.0, c=None):
    n = arbre.nodes.new("ShaderNodeMath")
    n.operation = operation
    for k, valeur in enumerate((a, b, c)):
        if valeur is None:
            continue
        if isinstance(valeur, bpy.types.NodeSocket):
            arbre.links.new(valeur, n.inputs[k])
        else:
            n.inputs[k].default_value = valeur
    return n.outputs[0]


def _plage(arbre, valeur, de, a, vers_min=0.0, vers_max=1.0, doux=False):
    n = arbre.nodes.new("ShaderNodeMapRange")
    if doux:
        n.interpolation_type = "SMOOTHSTEP"
    n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = de, a
    for nom, v in (("To Min", vers_min), ("To Max", vers_max)):
        if isinstance(v, bpy.types.NodeSocket):
            arbre.links.new(v, n.inputs[nom])
        else:
            n.inputs[nom].default_value = v
    arbre.links.new(valeur, n.inputs["Value"])
    return n.outputs["Result"]


def mat_terrain():
    """Couleur selon l'altitude : sable sous l'eau, plage blanche, jungle, roche volcanique ; reflets de lumière sous l'eau."""
    m = A.materiau("Terrain", "EBD3A2", rugosite=0.85, vernis=0.0)
    arbre, p = m.node_tree, A._bsdf(m)
    coord = arbre.nodes.new("ShaderNodeTexCoord")
    xyz = arbre.nodes.new("ShaderNodeSeparateXYZ")
    arbre.links.new(coord.outputs["Object"], xyz.inputs[0])
    taches = arbre.nodes.new("ShaderNodeTexNoise")
    taches.inputs["Scale"].default_value = 0.08
    arbre.links.new(coord.outputs["Object"], taches.inputs["Vector"])
    z = _calcul(arbre, "ADD", _calcul(arbre, "MULTIPLY_ADD", taches.outputs["Fac"], 2.4, -1.2), xyz.outputs["Z"])

    def alt(h):
        return (h + 30) / 94

    rampe = A._rampe(arbre, [(alt(-30), "BFA77C"), (alt(-10), "D2B888"), (alt(-2), "DFC796"), (alt(0.3), "F6E2B4"),
                             (alt(1.4), "FFF2D2"), (alt(2.7), "FFF2D2"), (alt(3.5), "4CC46E"), (alt(14), "2FA65A"),
                             (alt(20), "3A8F55"), (alt(24), "6E4C7E"), (alt(40), "54386A"), (1.0, "3E2A55")])
    arbre.links.new(_plage(arbre, z, -30, 64), rampe.inputs["Fac"])
    arbre.links.new(rampe.outputs["Color"], p.inputs["Base Color"])
    rides = arbre.nodes.new("ShaderNodeTexWave")
    rides.inputs["Scale"].default_value = 0.35
    rides.inputs["Distortion"].default_value = 4.0
    relief = arbre.nodes.new("ShaderNodeBump")
    relief.inputs["Strength"].default_value = 0.2
    arbre.links.new(coord.outputs["Object"], rides.inputs["Vector"])
    arbre.links.new(rides.outputs["Fac"], relief.inputs["Height"])
    arbre.links.new(relief.outputs["Normal"], p.inputs["Normal"])
    # caustiques par plaques, seulement sous l'eau
    caustiques = arbre.nodes.new("ShaderNodeTexVoronoi")
    caustiques.feature = "DISTANCE_TO_EDGE"
    caustiques.inputs["Scale"].default_value = 0.32
    arbre.links.new(coord.outputs["Object"], caustiques.inputs["Vector"])
    lignes = A._rampe(arbre, [(0.0, "FFFFFF"), (0.035, "000000")])
    arbre.links.new(caustiques.outputs["Distance"], lignes.inputs["Fac"])
    plaques = arbre.nodes.new("ShaderNodeTexNoise")
    plaques.inputs["Scale"].default_value = 0.035
    arbre.links.new(coord.outputs["Object"], plaques.inputs["Vector"])
    masque = A._rampe(arbre, [(0.45, "000000"), (0.68, "FFFFFF")])
    arbre.links.new(plaques.outputs["Fac"], masque.inputs["Fac"])
    sous_eau = _plage(arbre, xyz.outputs["Z"], -1.0, -0.3, 1.0, 0.0)
    force = _calcul(arbre, "MULTIPLY", _calcul(arbre, "MULTIPLY", lignes.outputs["Color"], masque.outputs["Color"]),
                    _calcul(arbre, "MULTIPLY", sous_eau, 0.4))
    A._entree(p, ["Emission Color", "Emission"], A.couleur("D8FBFF"))
    arbre.links.new(force, p.inputs["Emission Strength"])
    return m


def mat_eau():
    """Surface du lagon : la couleur et la transparence dépendent de la profondeur (attribut 'profondeur' du maillage),
    écume blanche là où c'est très peu profond (plage, récif). Vue d'en dessous, elle brille en cyan clair."""
    m = bpy.data.materials.new("Eau")
    try:
        m.use_nodes = True
    except Exception:
        pass
    arbre = m.node_tree
    arbre.nodes.clear()
    sortie = arbre.nodes.new("ShaderNodeOutputMaterial")
    p = arbre.nodes.new("ShaderNodeBsdfPrincipled")
    prof = arbre.nodes.new("ShaderNodeAttribute")
    prof.attribute_type = "GEOMETRY"
    prof.attribute_name = "profondeur"
    f = _plage(arbre, prof.outputs["Fac"], 0.3, 12.0, doux=True)
    couleur = A._rampe(arbre, [(0.0, "3DF2E0"), (0.1, "14DCE0"), (0.3, "0DBFE0"), (0.55, "0A8FD0"), (1.0, "083F96")])
    arbre.links.new(f, couleur.inputs["Fac"])
    opacite = arbre.nodes.new("ShaderNodeValue")
    opacite.name = "Opacite"
    opacite.outputs[0].default_value = 0.98
    # le mélange se fait en lumière linéaire et le sable au soleil est très lumineux : il faut une eau assez opaque
    alpha = _plage(arbre, f, 0.0, 1.0, 0.45, opacite.outputs[0])
    # écume
    coord = arbre.nodes.new("ShaderNodeTexCoord")
    bruit = arbre.nodes.new("ShaderNodeTexNoise")
    bruit.inputs["Scale"].default_value = 0.5
    bruit.inputs["Detail"].default_value = 3.0
    arbre.links.new(coord.outputs["Object"], bruit.inputs["Vector"])
    ecume = _calcul(arbre, "MULTIPLY", _plage(arbre, prof.outputs["Fac"], 0.05, 0.45, 1.0, 0.0),
                    _plage(arbre, bruit.outputs["Fac"], 0.42, 0.58, 0.35, 1.0))
    teinte = _melange(arbre, "RGBA", ecume, couleur.outputs["Color"], (1, 1, 1, 1))
    alpha = _calcul(arbre, "MAXIMUM", alpha, _calcul(arbre, "MULTIPLY", ecume, 0.95))
    # vue d'en dessous
    geo = arbre.nodes.new("ShaderNodeNewGeometry")
    teinte = _melange(arbre, "RGBA", geo.outputs["Backfacing"], teinte, A.couleur("9FF2FA"))
    alpha = _melange(arbre, "FLOAT", geo.outputs["Backfacing"], alpha, 0.55)
    # la couleur de l'eau n'est pas éclairée (sinon le soleil la blanchit) ; seuls les reflets le sont
    couleur_eau = arbre.nodes.new("ShaderNodeEmission")
    arbre.links.new(teinte, couleur_eau.inputs["Color"])
    couleur_eau.inputs["Strength"].default_value = 1.0
    # ce qu'on voit à travers l'eau est filtré : le sable prend la teinte turquoise, le fond profond s'assombrit
    transparent = arbre.nodes.new("ShaderNodeBsdfTransparent")
    filtre = A._rampe(arbre, [(0.0, "8CF8EE"), (0.15, "4AE2E6"), (0.4, "1FAEDC"), (1.0, "0A3C8C")])
    arbre.links.new(f, filtre.inputs["Fac"])
    arbre.links.new(_melange(arbre, "RGBA", geo.outputs["Backfacing"], filtre.outputs["Color"], A.couleur("D8FCFF")),
                    transparent.inputs["Color"])
    voile = arbre.nodes.new("ShaderNodeMixShader")
    arbre.links.new(alpha, voile.inputs["Fac"])
    arbre.links.new(transparent.outputs["BSDF"], voile.inputs[1])
    arbre.links.new(couleur_eau.outputs["Emission"], voile.inputs[2])
    p.inputs["Base Color"].default_value = (0, 0, 0, 1)
    p.inputs["Roughness"].default_value = 0.1
    p.inputs["IOR"].default_value = 1.33
    A._entree(p, ["Specular IOR Level", "Specular"], 0.15)
    vagues = arbre.nodes.new("ShaderNodeTexNoise")
    vagues.inputs["Scale"].default_value = 0.15
    vagues.inputs["Detail"].default_value = 4.0
    arbre.links.new(coord.outputs["Object"], vagues.inputs["Vector"])
    relief = arbre.nodes.new("ShaderNodeBump")
    relief.inputs["Strength"].default_value = 0.15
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
    return m, opacite


def mat_quartiers(nom, couleurs):
    """Quartiers de couleur autour de l'axe Z de l'objet (ballon de plage, parasol)."""
    m = A.materiau(nom, couleurs[0], rugosite=0.3, vernis=0.7)
    arbre, p = m.node_tree, A._bsdf(m)
    coord = arbre.nodes.new("ShaderNodeTexCoord")
    angle = arbre.nodes.new("ShaderNodeTexGradient")
    angle.gradient_type = "RADIAL"
    arbre.links.new(coord.outputs["Object"], angle.inputs["Vector"])
    rampe = A._rampe(arbre, [(k / len(couleurs), c) for k, c in enumerate(couleurs)], constant=True)
    arbre.links.new(angle.outputs["Fac"], rampe.inputs["Fac"])
    arbre.links.new(rampe.outputs["Color"], p.inputs["Base Color"])
    return m


# ---------------------------------------------------------------------------
# Ciel, soleil, eau, brume
# ---------------------------------------------------------------------------
def ciel(scene):
    monde = bpy.data.worlds.new("Ciel tropical")
    scene.world = monde
    try:
        monde.use_nodes = True
    except Exception:
        pass
    arbre = monde.node_tree
    arbre.nodes.clear()
    sortie = arbre.nodes.new("ShaderNodeOutputWorld")
    fond_camera = arbre.nodes.new("ShaderNodeBackground")
    fond_lumiere = arbre.nodes.new("ShaderNodeBackground")
    melange = arbre.nodes.new("ShaderNodeMixShader")
    chemin = arbre.nodes.new("ShaderNodeLightPath")
    coord = arbre.nodes.new("ShaderNodeTexCoord")
    xyz = arbre.nodes.new("ShaderNodeSeparateXYZ")
    rampe = A._rampe(arbre, [(0.0, "0B5AA0"), (0.245, "5FC3E8"), (0.255, "E6FAFF"), (0.42, "92D8FF"), (1.0, "2C88E0")])
    arbre.links.new(coord.outputs["Generated"], xyz.inputs[0])
    arbre.links.new(_plage(arbre, xyz.outputs["Z"], -0.2, 0.6), rampe.inputs["Fac"])
    arbre.links.new(rampe.outputs["Color"], fond_camera.inputs["Color"])
    fond_lumiere.inputs["Color"].default_value = A.couleur("CDEBFF")
    fond_lumiere.inputs["Strength"].default_value = 1.0
    arbre.links.new(chemin.outputs["Is Camera Ray"], melange.inputs["Fac"])
    arbre.links.new(fond_lumiere.outputs["Background"], melange.inputs[1])
    arbre.links.new(fond_camera.outputs["Background"], melange.inputs[2])
    arbre.links.new(melange.outputs["Shader"], sortie.inputs["Surface"])
    return fond_lumiere


def soleil(scene):
    donnees = bpy.data.lights.new("Soleil", "SUN")
    donnees.energy = 4.0
    donnees.color = A.couleur("FFF1D6")[:3]
    donnees.angle = math.radians(3)
    obj = bpy.data.objects.new("Soleil", donnees)
    scene.collection.objects.link(obj)
    obj.rotation_euler = (math.radians(38), math.radians(-14), math.radians(150))
    return obj


def brume(scene):
    """Brume d'eau dans un grand cube sous la surface (un volume dans le "monde" bloquerait toute la lumière)."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, -50.05))
    cube = bpy.context.view_layer.objects.active
    cube.name, cube.scale = "Brume", (3000, 3000, 100)
    cube["perso"] = "brume"
    m = bpy.data.materials.new("Brume")
    try:
        m.use_nodes = True
    except Exception:
        pass
    m.node_tree.nodes.clear()
    sortie = m.node_tree.nodes.new("ShaderNodeOutputMaterial")
    volume = m.node_tree.nodes.new("ShaderNodeVolumePrincipled")
    volume.inputs["Color"].default_value = A.couleur("4FC6EC")
    volume.inputs["Density"].default_value = 0.012
    volume.inputs["Anisotropy"].default_value = 0.2
    m.node_tree.links.new(volume.outputs["Volume"], sortie.inputs["Volume"])
    cube.data.materials.append(m)
    for attribut, valeur in (("volumetric_start", 0.5), ("volumetric_end", 450.0), ("volumetric_tile_size", "8"),
                             ("volumetric_samples", 64), ("volumetric_light_clamp", 4.0)):
        try:
            setattr(scene.eevee, attribut, valeur)
        except Exception:
            pass
    return volume, cube


def grille(nom, etendue, pas, hauteur, profondeur=None, materiau=None):
    """Grand maillage carré ; hauteur(i, j) donne z ; profondeur(i, j) remplit l'attribut 'profondeur' (pour l'eau)."""
    n = int(2 * etendue / pas)
    sommets = [(-etendue + i * pas, -etendue + j * pas, hauteur(i, j)) for j in range(n + 1) for i in range(n + 1)]
    faces = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]
    donnees = bpy.data.meshes.new(nom)
    donnees.from_pydata(sommets, [], faces)
    donnees.polygons.foreach_set("use_smooth", [True] * len(faces))
    if profondeur is not None:
        attribut = donnees.attributes.new(name="profondeur", type="FLOAT", domain="POINT")
        attribut.data.foreach_set("value", [profondeur(i, j) for j in range(n + 1) for i in range(n + 1)])
    donnees.update()
    obj = bpy.data.objects.new(nom, donnees)
    bpy.context.scene.collection.objects.link(obj)
    if materiau:
        obj.data.materials.append(materiau)
    obj["perso"] = "decor"
    return obj


def cadre(nom, interieur, exterieur, z, materiau, profondeur=None):
    """Anneau carré entre deux tailles (fond ou océan au loin)."""
    a, b = interieur, exterieur
    sommets = [(-a, -a, z), (a, -a, z), (a, a, z), (-a, a, z), (-b, -b, z), (b, -b, z), (b, b, z), (-b, b, z)]
    faces = [(4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)]
    donnees = bpy.data.meshes.new(nom)
    donnees.from_pydata(sommets, [], faces)
    if profondeur is not None:
        donnees.attributes.new(name="profondeur", type="FLOAT", domain="POINT").data.foreach_set("value", [profondeur] * 8)
    donnees.update()
    obj = bpy.data.objects.new(nom, donnees)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(materiau)
    obj["perso"] = "decor"
    return obj


def relief_et_eau(etendue=300, pas=2.0):
    n = int(2 * etendue / pas)
    hauteurs = [sol(-etendue + i * pas, -etendue + j * pas) for j in range(n + 1) for i in range(n + 1)]
    info("relief calcule")
    m_terrain = mat_terrain()
    grille("Terrain", etendue, pas, lambda i, j: hauteurs[j * (n + 1) + i], materiau=m_terrain)
    cadre("Fond lointain", etendue - 10, 3000, -29.5, m_terrain)
    m_eau, opacite = mat_eau()
    eau = grille("Eau", etendue, pas, lambda i, j: 0.0, profondeur=lambda i, j: max(0.0, -hauteurs[j * (n + 1) + i]), materiau=m_eau)
    ocean = cadre("Ocean", etendue, 3000, 0.0, m_eau, profondeur=40.0)
    for obj in (eau, ocean):
        obj.visible_shadow = False
    return opacite


# ---------------------------------------------------------------------------
# Piste et éléments de jeu
# ---------------------------------------------------------------------------
def piste(c):
    W = c.largeur
    m_piste = D.mat_sable("FFF3D9", ("F7E2B5", "FFF8E8"), nom="Piste de sable")
    lot = D.Lot("Piste", [m_piste])
    lot.grille(m_piste, [[c.position(i * c.pas, u) for u in (-W / 2, -W / 4, 0, W / 4, W / 2)] for i in range(c.n)], ferme=True)
    lot.fin()
    # galets roses et blancs qui bordent la piste
    galets = D.Lot("Galets", [])
    couleurs = [D.mat("FF6F91", 0.35, 0.5), D.mat("FFFFFF", 0.35, 0.5)]
    k, s = 0, 0.0
    while s < c.longueur:
        for cote in (-1, 1):
            galets.sphere(couleurs[k % 2], c.position(s, cote * (W / 2 + 0.5), 0.05), 0.6, echelle=(1, 1, 0.5), segments=12, anneaux=6)
        s, k = s + 1.5, k + 1
    galets.fin()
    # bouées : elles flottent quand la piste est près de la surface, sinon elles sont amarrées au fond
    bouees = D.Lot("Bouees", [])
    jaune, rose = D.mat(A.JAUNE, 0.25, 0.7), D.mat("FF6F91", 0.25, 0.7)
    m_ligne, m_blanc = D.mat("2E1A63", 0.6, 0.0), D.mat("FFFFFF", 0.3, 0.5)
    k, s = 0, 0.0
    while s < c.longueur:
        for cote in (-1, 1):
            pied = c.position(s, cote * (W / 2 + 1.7))
            if pied.z > 0.2:
                continue
            if pied.z > -2.5:
                centre = Vector((pied.x, pied.y, 0.12))
            else:
                centre = pied + Vector((0, 0, 2.8))
                bouees.cone(m_ligne, pied, centre, 0.05, 0.05, segments=6)
            bouees.sphere(jaune if k % 2 else rose, centre, 0.62, segments=16, anneaux=8)
            bouees.tore(m_blanc, centre, 0.6, 0.12, segments=(16, 4))
        s, k = s + 4.0, k + 1
    bouees.fin()


def depart(c, rayon=None, decalage=0.0, epaisseur=1.15):
    """Ligne de départ en damier et grande arche gonflable avec le nom du circuit (sous l'eau). rayon (par défaut : la
    demi-largeur de la piste + 2,8 m), decalage (centre de l'arche décalé en travers de la piste) et epaisseur (rayon du
    boudin) servent à l'aquarium, où la rocaille longe la piste au départ."""
    W = c.largeur
    t = c.tangente(0)
    plat = Vector((t.x, t.y, 0)).normalized()
    n = c.normale(0)
    damier = D.Lot("Ligne de depart", [D.mat_damier("FFFFFF", "1A0B4C", 1.0)])
    damier.face(damier.materiaux[0], [c.position(-1.5, -W / 2, 0.06), c.position(1.5, -W / 2, 0.06), c.position(1.5, W / 2, 0.06),
                                      c.position(-1.5, W / 2, 0.06)])
    damier.fin(lisse=False)
    if rayon is None:
        rayon = W / 2 + 2.8
    bandes = [(k / 14, A.JAUNE if k % 2 == 0 else "FF6F91") for k in range(14)]
    m_arche = A.degrade("Arche", "X", bandes, rugosite=0.3, vernis=0.6, constant=True, plage=(-rayon - 1.2, rayon + 1.2))
    centre = c.position(0, decalage, -0.4)
    arche = A.arc("Arche", m_arche, centre, (plat.x, plat.y, 0), rayon, epaisseur, moitie="haut")
    arche["perso"] = "decor"
    sommet = centre + Vector((0, 0, rayon + 1.3))
    tourne = Quaternion((0, 0, 1), math.atan2(n.y, n.x))
    panneau = D.Lot("Panneau", [D.mat(A.VIOLET_FONCE, 0.4, 0.4)])
    panneau.boite(panneau.materiaux[0], sommet, (15.0, 0.8, 3.0), rotation=tourne)
    for dz in (-1.75, 1.75):
        panneau.boite(D.mat_damier("FFFFFF", "1A0B4C", 0.5), sommet + Vector((0, 0, dz)), (15.0, 0.85, 0.5), rotation=tourne)
    panneau.fin(lisse=False)
    for sens in (-1, 1):
        face = plat * sens
        texte = A.etiquette(NOM, sommet + face * 0.45 - Vector((0, 0, 0.75)), taille=1.7, hexa=A.JAUNE)
        texte.rotation_euler = (math.radians(90), 0, math.atan2(face.y, face.x) + math.pi / 2)


def anneaux_turbo(c, liste):
    """Anneaux à traverser (s, hauteur au-dessus du sable, décalage) : certains très haut, pour jouer en 3D."""
    lot = D.Lot("Anneaux turbo", [])
    m_anneau, m_blanc = D.mat(A.CYAN, 0.2, 0.6, emission=3.0), D.mat("FFFFFF", 0.2, 0.6, emission=1.5)
    for s, hauteur, u in liste:
        t = c.tangente(s)
        p = c.position(s, u, hauteur)
        lot.tore(m_anneau, p, 4.4, 0.5, direction=t, segments=(48, 10))
        lot.tore(m_blanc, p, 3.75, 0.14, direction=t, segments=(48, 6))
    lot.fin()


def cerceau_saut(c, s):
    """Grand cerceau orange et jaune au-dessus du tremplin : on saute dedans en sortant de l'eau."""
    t = c.tangente(s)
    plat = Vector((t.x, t.y, 0)).normalized()
    e1, e2 = c.normale(s), Vector((0, 0, 1))
    centre = c.position(s, 0, 7.5)
    lot = D.Lot("Cerceau du grand saut", [])
    R, r = 7.5, 0.9
    lot.tore(D.mat(A.ORANGE, 0.25, 0.6, emission=1.5), centre, R, r, direction=plat, segments=(48, 12))
    jaune = D.mat(A.JAUNE, 0.25, 0.6, emission=1.5)
    for k in range(10):
        a = 2 * math.pi * k / 10
        p1 = centre + (e1 * math.cos(a - 0.14) + e2 * math.sin(a - 0.14)) * R
        p2 = centre + (e1 * math.cos(a + 0.14) + e2 * math.sin(a + 0.14)) * R
        lot.cone(jaune, p1, p2, r * 1.06, r * 1.06, segments=16)
    lot.fin()


def fleches_turbo(c, positions):
    """Chevrons lumineux sur le sable : zone d'accélération."""
    if not positions:
        return
    lot = D.Lot("Fleches turbo", [D.mat("FFC400", 0.3, 0.2, emission=2.5)])
    forme = [(-1.6, 2.0), (-0.1, 0.0), (-1.6, -2.0), (-0.6, -2.0), (0.9, 0.0), (-0.6, 2.0)]
    for s0 in positions:
        for k in range(3):
            s = s0 + k * 2.8
            lot.face(lot.materiaux[0], [c.position(s + a, b, 0.05) for a, b in forme])
    lot.fin(lisse=False)


def geyser(c, s, hasard):
    """Geyser de bulles au milieu de la piste : il propulse vers le haut."""
    p = c.position(s, 0, 0)
    lot = D.Lot("Geyser", [])
    lot.tore(D.mat("3A2A6B", 0.7, 0.0), p + Vector((0, 0, 0.3)), 2.3, 0.7, segments=(28, 8))
    lot.sphere(D.mat(A.CYAN_CLAIR, 0.2, 0.2, emission=3.0), p + Vector((0, 0, 0.3)), 1.7, echelle=(1, 1, 0.15), segments=20, anneaux=6)
    m_bulle = D.mat(A.CYAN_CLAIR, 0.05, 1.0, alpha=0.35)
    hauteur = min(26.0, -p.z - 1.5)
    z = 0.4
    while z < hauteur:
        t = z / hauteur
        ecart = 0.6 + 1.8 * t
        for _ in range(3):
            lot.sphere(m_bulle, p + Vector((hasard.uniform(-ecart, ecart), hasard.uniform(-ecart, ecart), z)),
                       (0.2 + 0.45 * t) * hasard.uniform(0.6, 1.1), segments=12, anneaux=6)
        z += 0.55
    lot.fin()
    return p


def perles(c, lignes):
    lot = D.Lot("Perles", [A.nacre("Perle niveau", "FBFBFF", "FFE3F3", "D8F1FF", rugosite=0.1)])
    for s0, u, h in lignes:
        for k in range(5):
            lot.sphere(lot.materiaux[0], c.position(s0 + k * 2.6, u, h), 0.55, segments=20, anneaux=10)
    lot.fin()


# ---------------------------------------------------------------------------
# Volcan et île
# ---------------------------------------------------------------------------
def volcan(hasard):
    """Coulées de lave, lac de lave dans le cratère, panache de fumée. Renvoie le tracé des coulées."""
    m_lave = D.mat("FF5A0A", 0.4, 0.2, emission=2.2)
    m_coeur = D.mat("FFB01A", 0.3, 0.2, emission=3.5)
    lot = D.Lot("Lave", [])
    coulees = []
    for angle in (-35, 22, 205):
        a0 = math.radians(angle)
        trace = []
        v = V_CRATERE + 0.3
        while v < V_RAYON - 4:
            a = a0 + 0.22 * math.sin(v * 0.35 + angle)
            x, y = VOLCAN.x + math.cos(a) * v, VOLCAN.y + math.sin(a) * v
            trace.append(ici(x, y, 0.15))
            v += 1.4
        coulees.append(trace)
        for k in range(len(trace) - 1):
            t = k / len(trace)
            r = 1.4 * (1 - 0.45 * t)
            lot.cone(m_lave, trace[k], trace[k + 1], r, r * 0.96, segments=10)
            lot.sphere(m_lave, trace[k + 1], r * 0.98, echelle=(1, 1, 0.6), segments=10, anneaux=6)
            lot.cone(m_coeur, trace[k] + Vector((0, 0, r * 0.5)), trace[k + 1] + Vector((0, 0, r * 0.5)), r * 0.3, r * 0.28, segments=8)
        fin = trace[-1]  # la coulée finit en flaque
        lot.sphere(m_lave, fin, 2.4, echelle=(1, 1, 0.3), segments=16, anneaux=6)
    fond_cratere = sol(VOLCAN.x, VOLCAN.y)
    lot.sphere(D.mat("FFB21A", 0.3, 0.2, emission=7.0), Vector((VOLCAN.x, VOLCAN.y, fond_cratere + 2.5)), V_CRATERE * 0.95,
               echelle=(1, 1, 0.18), segments=32, anneaux=8)
    lot.fin()
    lampe = bpy.data.lights.new("Lueur du volcan", "POINT")
    lampe.energy, lampe.color, lampe.shadow_soft_size = 250000, A.couleur("FF8A2A")[:3], 4.0
    lampe.use_shadow = False
    obj = bpy.data.objects.new("Lueur du volcan", lampe)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = (VOLCAN.x, VOLCAN.y, RIM + 4)
    # panache de fumée tout rond qui part avec le vent
    fumee = D.Lot("Fumee", [])
    teintes = [D.mat("F4F0FF", 0.9, 0.0, emission=0.12), D.mat("DCD3F0", 0.9, 0.0, emission=0.08), D.mat("FFE3D6", 0.9, 0.0, emission=0.15)]
    base = Vector((VOLCAN.x, VOLCAN.y, RIM + 1))
    for k in range(9):  # des grappes de boules de plus en plus grosses qui partent avec le vent
        t = k / 8
        centre = base + Vector((t * t * 34, t * 10, t * 36))
        rayon = 3.2 + 6.5 * t
        for j in range(4):
            decale = Vector((hasard.uniform(-1, 1), hasard.uniform(-1, 1), hasard.uniform(-0.4, 0.6))) * rayon * 0.75
            fumee.sphere(teintes[2] if k < 2 else hasard.choice(teintes[:2]), centre + decale, rayon * hasard.uniform(0.6, 0.95),
                         segments=20, anneaux=10)
    fumee.fin()
    return coulees


def parasol(position, couleurs, hasard):
    pied = Vector(position)
    lot = D.Lot("Parasol", [])
    haut = pied + Vector((hasard.uniform(-0.3, 0.3), hasard.uniform(-0.3, 0.3), 3.0))
    lot.cone(D.mat("FFFFFF", 0.4, 0.3), pied - Vector((0, 0, 0.4)), haut, 0.09, 0.09, segments=8)
    lot.sphere(D.mat("FFFFFF", 0.3, 0.5), haut + Vector((0, 0, 0.55)), 0.18, segments=10, anneaux=6)
    lot.fin()
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=2.3, radius2=0.12, depth=0.9, location=haut + Vector((0, 0, 0.1)))
    toile = bpy.context.view_layer.objects.active
    toile.name = "Parasol toile"
    toile.data.materials.append(mat_quartiers("Parasol", couleurs))
    toile["perso"] = "decor"
    for poly in toile.data.polygons:
        poly.use_smooth = True


def ballon(position, rayon, hasard):
    m = mat_quartiers("Ballon", ["FF6F91", "FFFFFF", A.JAUNE, "FFFFFF", A.CYAN, "FFFFFF"])
    obj = A.sphere("Ballon de plage", m, position, rayon, segments=24, anneaux=12, decor=True)
    obj.rotation_euler = (hasard.uniform(0, 1), hasard.uniform(0, 1), hasard.uniform(0, 6))


# ---------------------------------------------------------------------------
# Décor
# ---------------------------------------------------------------------------
class Occupation:
    """Endroits déjà pris (rangés par cases pour tester vite)."""

    def __init__(self, cellule=8.0):
        self.cellule, self.cases, self.rmax = cellule, {}, 0.0

    def ajouter(self, x, y, r):
        cle = (math.floor(x / self.cellule), math.floor(y / self.cellule))
        self.cases.setdefault(cle, []).append((x, y, r))
        self.rmax = max(self.rmax, r)

    def libre(self, x, y, r, marge=1.0):
        portee = int((r + marge + self.rmax) / self.cellule) + 1
        cx, cy = math.floor(x / self.cellule), math.floor(y / self.cellule)
        for i in range(cx - portee, cx + portee + 1):
            for j in range(cy - portee, cy + portee + 1):
                for ox, oy, orr in self.cases.get((i, j), ()):
                    if (x - ox) ** 2 + (y - oy) ** 2 < (r + orr + marge) ** 2:
                        return False
        return True


def milieu(x, y):
    if fond(x, y) > 0.3:
        return "terre"
    r = math.hypot(x - ILE.x, y - ILE.y)
    _ri, rr = rayons(x, y)
    if abs(r - rr) < 7:
        return "recif"
    return "lagon" if r < rr else "large"


POIDS = {
    "large": {"cerveau": 4, "branchu": 5, "tubes": 3, "eventail": 3, "table": 2.5, "rocher": 1.5, "algue": 0.4, "anemone": 0.4},
    "faille": {"rocher": 9, "anemone": 3, "tubes": 1, "eventail": 1, "cerveau": 0.5},
    "remontee": {"cerveau": 3, "branchu": 3, "tubes": 2, "eventail": 2, "table": 1.5, "rocher": 3},
    "recif": {"cerveau": 5, "rocher": 3, "tubes": 1.5, "branchu": 1},
    "lagon": {"cerveau": 3, "table": 1.5, "eventail": 1.5, "rocher": 1, "tubes": 1, "branchu": 1},
}
# hauteur d'un décor par unité de taille (pour qu'il ne dépasse pas de l'eau)
ELANCEMENT = {"cerveau": 0.47, "branchu": 2.0, "tubes": 2.0, "eventail": 1.9, "table": 1.2, "rocher": 0.45, "algue": 1.0, "anemone": 1.5}
TAILLES = {"cerveau": (1.6, 4.2), "branchu": (2.5, 4.5), "tubes": (1.3, 2.4), "eventail": (1.6, 3.2), "table": (4.5, 8.5),
           "rocher": (1.2, 4.5), "algue": (7, 15), "anemone": (0.9, 1.7)}


def decorer(c, hasard, reserves=()):
    W, L = c.largeur, c.longueur
    pris = Occupation()
    for x, y, r in reserves:
        pris.ajouter(x, y, r)

    def libre(x, y, r, marge=1.0):
        return c.distance(x, y)[0] >= W / 2 + 3.6 + r and pris.libre(x, y, r, marge)

    reperes = {}
    cerveaux = [D.mat_cerveau("FF9AC8", "E0457A"), D.mat_cerveau("FFB38A", "E86A3A"), D.mat_cerveau("C9A6FF", "6B35C8")]
    coraux, rochers, algues, vie = D.Lot("Coraux", []), D.Lot("Rochers", []), D.Lot("Algues", []), D.Lot("Vie", [])
    m_tige = A.degrade("Algue", "Z", [(0.0, "0E8C6A"), (0.55, "1FC79A"), (1.0, "7BF5C8")], rugosite=0.45, vernis=0.3, plage=(-30, 0))
    m_feuille = D.mat("3EE0A8", 0.45, 0.3)

    # --- au-dessus de l'eau : l'île -----------------------------------------------------------
    ile = D.Lot("Ile", [])
    coulees = volcan(hasard)
    lave = [p for trace in coulees for p in trace]

    def loin_de_la_lave(x, y, r):
        return all((x - p.x) ** 2 + (y - p.y) ** 2 > (r + 2.5) ** 2 for p in lave)

    palmiers = 0
    for _ in range(9000):
        a, d = hasard.uniform(0, 2 * math.pi), hasard.uniform(20, 52)
        x, y = ILE.x + math.cos(a) * d, ILE.y + math.sin(a) * d
        h = sol(x, y)
        if not 0.6 < h < 4.5 or volcan_h(x, y) > 1.5 or not libre(x, y, 1.2, 2.6) or not loin_de_la_lave(x, y, 1):
            continue
        vers_mer = Vector((x - ILE.x, y - ILE.y)).normalized()
        D.palmier(ile, (x, y, h), hasard.uniform(8, 12.5), hasard, penche=math.atan2(vers_mer.y, vers_mer.x) + hasard.uniform(-0.6, 0.6))
        pris.ajouter(x, y, 1.2)
        palmiers += 1
    for m in MOTUS:
        for k in range(3):
            a = 2 * math.pi * k / 3 + hasard.uniform(0, 1)
            x, y = m.x + math.cos(a) * 2.5, m.y + math.sin(a) * 2.5
            D.palmier(ile, (x, y, sol(x, y)), hasard.uniform(7, 10), hasard, penche=a)
            pris.ajouter(x, y, 1.2)
    buissons = 0
    for _ in range(7000):
        a, d = hasard.uniform(0, 2 * math.pi), hasard.uniform(0, 44)
        x, y = VOLCAN.x + math.cos(a) * d, VOLCAN.y + math.sin(a) * d
        h = sol(x, y)
        r = hasard.uniform(1.6, 3.4)
        if not 3.0 < h < 19 or not libre(x, y, r * 0.8, 0.2) or not loin_de_la_lave(x, y, r):
            continue
        D.buisson(ile, (x, y, h - 0.3), r, hasard)
        pris.ajouter(x, y, r * 0.8)
        buissons += 1
    for _ in range(30):  # gros cailloux sur les pentes du volcan
        a, d = hasard.uniform(0, 2 * math.pi), hasard.uniform(8, 17)
        x, y = VOLCAN.x + math.cos(a) * d, VOLCAN.y + math.sin(a) * d
        if loin_de_la_lave(x, y, 2):
            D.rocher(rochers, ici(x, y), hasard.uniform(1.2, 2.6), hasard.choice(["5A3F72", "6E4C7E", "4A3366"]), hasard)
    info("ile", palmiers, "palmiers", buissons, "buissons")
    ile.fin()

    # paillote et canard flottant dans le lagon, près de la piste
    s_paillote = c.s_points[15] - 8
    p = c.position(s_paillote, W / 2 + 14)
    vers_piste = (c.centre(s_paillote) - p)
    flottants = D.Lot("Lagon", [])
    D.paillote(flottants, (p.x, p.y, 0), 4.6, (vers_piste.x, vers_piste.y), ponton=9.0)
    pris.ajouter(p.x, p.y, 6)
    reperes["paillote"] = (p.x, p.y, 0)
    p = c.position(c.s_points[13] + 8, W / 2 + 14)
    t = c.tangente(c.s_points[13] + 8)
    D.canard_geant(flottants, Vector((p.x, p.y, -1.6)), 5.5, cap=math.atan2(-t.y, -t.x) + 0.5, inclinaison=0.0)
    pris.ajouter(p.x, p.y, 8)
    reperes["canard"] = (p.x, p.y, 0)
    for k, (s, u, couleur) in enumerate(((c.s_points[11] + 10, W / 2 + 7, "FF6F91"), (c.s_points[12] + 14, -(W / 2 + 5), A.ORANGE),
                                         (c.s_points[13] - 6, W / 2 + 9, A.CYAN))):
        q = c.position(s, u)
        D.bouee_anneau(flottants, (q.x, q.y, 0.05), 0.9, couleur)
    flottants.fin()
    # sur la plage, face à la piste du lagon
    for k, (a, couleurs) in enumerate(((62, ["FF6F91", "FFFFFF"]), (40, [A.JAUNE, A.ORANGE]), (14, [A.CYAN, "FFFFFF"]), (88, [A.VIOLET, "FFFFFF"]))):
        for d in range(50, 24, -1):  # premier endroit sec en venant de la mer
            x, y = ILE.x + math.cos(math.radians(a)) * d, ILE.y + math.sin(math.radians(a)) * d
            if sol(x, y) > 0.8 and pris.libre(x, y, 2.4, 0.5):
                parasol(ici(x, y), couleurs * 4, hasard)
                pris.ajouter(x, y, 2.4)
                if k % 2 == 0:
                    ballon(ici(x + 2.6, y - 1.0, 0.55), 0.55, hasard)
                break
    q = c.position(c.s_points[12] + 22, W / 2 + 4)
    ballon(Vector((q.x, q.y, 0.25)), 0.7, hasard)

    # --- sous l'eau -----------------------------------------------------------------------------
    places = 0
    for _ in range(16000):
        x, y = hasard.uniform(-165, 110), hasard.uniform(-150, 120)
        ou = milieu(x, y)
        if ou == "terre":
            continue
        d, i = c.distance(x, y)
        z_sol = sol(x, y)
        prof = -z_sol
        if prof < 1.2:
            continue
        if ou == "large":
            if hasard.random() > math.exp(-max(0.0, d - W / 2 - 4) / 24):
                continue
            zone = c.zone(i * c.pas)
            poids = POIDS["faille"] if zone == "faille" else POIDS["remontee"] if zone == "remontee" else POIDS["large"]
        elif ou == "recif":
            if hasard.random() > 0.8:
                continue
            poids = POIDS["recif"]
        else:
            if hasard.random() > 0.12 + 0.3 * math.exp(-max(0.0, d - W / 2 - 4) / 30):
                continue
            poids = POIDS["lagon"]
        sorte = hasard.choices(list(poids), weights=list(poids.values()))[0]
        rmin, rmax = TAILLES[sorte]
        r = min(hasard.uniform(rmin, rmax), (prof - 0.8) / ELANCEMENT[sorte])
        if r < rmin * 0.5 or not libre(x, y, r if sorte != "algue" else 0.8, 0.6 if sorte == "algue" else 1.2):
            continue
        p = Vector((x, y, z_sol))
        if sorte == "cerveau":
            D.corail_cerveau(coraux, cerveaux, p, r, hasard)
        elif sorte == "branchu":
            D.corail_branchu(coraux, p, r * 2.2, hasard.choice(D.CORAUX), hasard)
        elif sorte == "tubes":
            D.corail_tubes(coraux, p, r, hasard.choice([A.JAUNE, A.ORANGE, "FF6F91", "B98CFF"]), hasard)
        elif sorte == "eventail":
            D.eventail(coraux, p, r, hasard.choice(["FF5A5A", "FF6F91", A.VIOLET, A.ORANGE]), hasard)
        elif sorte == "table":
            D.corail_table(coraux, p, r, hasard.choice([A.CYAN, "1FC7B0", A.VIOLET, "FF6F91"]), hasard.choice(["C5FAFE", "FFE500", "FFB3D1"]), hasard)
        elif sorte == "algue":
            D.algue(algues, p, r, hasard, m_tige, m_feuille)
        elif sorte == "anemone":
            D.anemone(coraux, p, r, hasard.choice(["6B35C8", "48238A", "2379AE"]), hasard.choice([A.CYAN, "FF6F91", A.JAUNE]), hasard)
        else:
            D.rocher(rochers, p, r, hasard.choice(["5B5AA0", "7470C2", "4A3F8C"]), hasard)
        pris.ajouter(x, y, r if sorte != "algue" else 0.8)
        places += 1
    info("decor sous l'eau", places)

    # parois de la faille : gros rochers violets empilés le long des bords
    s = c.s_points[4]
    while s < c.s_points[6] + 10:
        for cote in (-1, 1):
            u = cote * (W / 2 + hasard.uniform(5, 9))
            q = c.position(s, u)
            D.rocher(rochers, ici(q.x, q.y, 1.5), hasard.uniform(3.5, 6.0), hasard.choice(["4B3F99", "5B4FAF", "3E3A8C"]), hasard)
            if hasard.random() < 0.6:
                q = c.position(s + 3, cote * (W / 2 + hasard.uniform(4, 6)))
                D.anemone(coraux, ici(q.x, q.y, 0.2), hasard.uniform(0.9, 1.5), "48238A", hasard.choice([A.CYAN, "FF6F91"]), hasard)
        s += hasard.uniform(5, 8)
    # étoiles de mer sur le sable
    for _ in range(420):
        x, y = hasard.uniform(-140, 90), hasard.uniform(-130, 110)
        if c.distance(x, y)[0] < W / 2 + 3.4 or not -40 < sol(x, y) < -0.6:
            continue
        D.etoile(rochers, (x, y), hasard.uniform(0.4, 0.8), hasard.choice([A.ORANGE, "FF6F91", A.JAUNE, "FF5A5A"]), hasard.uniform(0, 6.3),
                 sol(x, y) + 0.08)
    # grandes formations au large (on les devine dans la brume)
    for k in range(30):
        a = 2 * math.pi * k / 30 + hasard.uniform(-0.05, 0.05)
        r = hasard.uniform(175, 230)
        x, y = math.cos(a) * r, math.sin(a) * r
        if k % 3 == 0:
            D.corail_table(coraux, ici(x, y), hasard.uniform(12, 20), hasard.choice([A.CYAN, A.VIOLET, "1FC7B0"]), "C5FAFE", hasard)
        else:
            D.rocher(rochers, ici(x, y), hasard.uniform(16, 28), hasard.choice(["4B3F99", "5B4FAF", "3E3A8C"]), hasard)
    coraux.fin()
    rochers.fin()
    algues.fin()

    # poissons, tortues, bulles
    m_bulle = D.mat(A.CYAN_CLAIR, 0.05, 1.0, alpha=0.3)
    for _ in range(12):
        for _essai in range(60):
            x, y = hasard.uniform(-140, 60), hasard.uniform(-120, 90)
            if milieu(x, y) == "large" and pris.libre(x, y, 0.6) and c.distance(x, y)[0] < 30:
                break
        D.colonne_de_bulles(vie, ici(x, y), min(20.0, -sol(x, y) - 1.0), hasard, m_bulle)
    for k in range(10):
        s = hasard.choice([hasard.uniform(0, c.s_points[9] - 10), hasard.uniform(c.s_points[16], L)])
        t = c.tangente(s)
        q = c.position(s, hasard.choice([-1, 1]) * hasard.uniform(14, 24), hasard.uniform(5, 9))
        q.z = min(q.z, -3.0)
        direction = Vector((t.x, t.y, 0)) * hasard.choice([-1, 1]) + Vector((hasard.uniform(-0.4, 0.4), hasard.uniform(-0.4, 0.4), 0))
        D.banc_de_poissons(vie, q, direction, hasard.randint(8, 14), [A.JAUNE, A.CYAN, "FF6F91", A.ORANGE, "B98CFF"][k % 5], hasard,
                           taille=hasard.uniform(0.7, 1.1))
    for s, u, h in ((c.s_points[1] + 20, 15, 6), (c.s_points[5] + 14, -13, 9), (c.s_points[3] - 8, 14, 5)):
        t = c.tangente(s)
        q = c.position(s, u, h)
        D.tortue(vie, q, 2.0, math.atan2(t.y, t.x) + math.pi / 2 + hasard.uniform(-0.4, 0.4), hasard, tangage=0.15)
    vie.fin()

    # rayons de lumière depuis la surface (visibles seulement sous l'eau)
    m_rayon = D.mat_rayon()
    for _ in range(16):
        s = hasard.choice([hasard.uniform(0, c.s_points[8]), hasard.uniform(c.s_points[16], L)])
        q = c.position(s, hasard.uniform(-25, 25))
        D.rayon_de_lumiere(m_rayon, (q.x + 10, q.y + 6, -0.2), (q.x, q.y, sol(q.x, q.y) - 0.5), hasard.uniform(2.5, 5.0))

    # nuages autour de l'île
    nuages = D.Lot("Nuages", [])
    for k in range(14):
        a = 2 * math.pi * k / 14 + hasard.uniform(-0.15, 0.15)
        r = hasard.uniform(330, 560)
        D.nuage(nuages, (math.cos(a) * r, math.sin(a) * r, hasard.uniform(55, 120)), hasard.uniform(18, 30), hasard)
    nuages.fin()["perso"] = "nuages"
    reperes["volcan"] = (VOLCAN.x, VOLCAN.y, RIM)
    return reperes


# ---------------------------------------------------------------------------
# Coureurs
# ---------------------------------------------------------------------------
NOMS = ["poisson-globe", "poisson-clown", "pieuvre", "crabe", "blobfish", "huitre"]
PLACEMENT = [("poisson-globe", 0.0, 1.8, 4), ("poisson-clown", 7.5, -3.6, -6), ("pieuvre", 13.0, 4.0, 5),
             ("crabe", 19.0, -1.2, -3), ("blobfish", 25.0, 4.4, 6), ("huitre", 30.5, -4.2, -5)]


def construire_coureurs(scene):
    groupes = {}
    for nom in NOMS:
        A.debut(nom)
        sb = S.Seabob(S.PLACES[nom], *S.COULEURS[nom])
        sb.construire()
        P.CONSTRUCTEURS[nom](seabob=sb)
        groupes[nom] = A.regrouper(scene, nom, (0, 0, 0))
    A.debut("decor")
    return groupes


def poser(groupe, nom, c, s, u, roulis=0.0, surface=False, hauteur=0.0, tangage=0.0):
    """Place un coureur sur la piste : il flotte à la surface, ou plane 1 m au-dessus du sable en suivant la pente."""
    t = c.tangente(s)
    plat = Vector((t.x, t.y, 0)).normalized()
    pente = 0.0 if surface else math.asin(max(-1.0, min(1.0, t.z)))
    p = c.position(s, u)
    pz = S.PLACES[nom][2]
    p.z = (-0.05 - pz) if surface else (p.z + 1.31 - pz)
    groupe.location = p + Vector((0, 0, hauteur))
    groupe.rotation_mode = "XYZ"
    groupe.rotation_euler = (-(pente + tangage), math.radians(roulis), math.atan2(plat.y, plat.x) + math.pi / 2)
    return groupe.location.copy()


# ---------------------------------------------------------------------------
# Export vers le jeu Unity (mode "export")
# ---------------------------------------------------------------------------
ALTITUDES = [(-30, "BFA77C"), (-10, "D2B888"), (-2, "DFC796"), (0.3, "F6E2B4"), (1.4, "FFF2D2"), (2.7, "FFF2D2"), (3.5, "4CC46E"),
             (14, "2FA65A"), (20, "3A8F55"), (24, "6E4C7E"), (40, "54386A"), (64, "3E2A55")]
EAU = [(0.0, "3DF2E0"), (0.1, "14DCE0"), (0.3, "0DBFE0"), (0.55, "0A8FD0"), (1.0, "083F96")]


def _interpoler(etapes, x):
    if x <= etapes[0][0]:
        return A.couleur(etapes[0][1])[:3]
    for (x0, c0), (x1, c1) in zip(etapes, etapes[1:]):
        if x <= x1:
            t = (x - x0) / (x1 - x0)
            a, b = A.couleur(c0), A.couleur(c1)
            return tuple(a[k] + (b[k] - a[k]) * t for k in range(3))
    return A.couleur(etapes[-1][1])[:3]


def colorer_sommets(obj, fonction):
    """Attribut 'Col' par sommet : fonction(index, position) -> (r, g, b, a) linéaires."""
    me = obj.data
    if "Col" in me.color_attributes:
        me.color_attributes.remove(me.color_attributes["Col"])
    attr = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    valeurs = []
    for v in me.vertices:
        valeurs.extend(fonction(v.index, v.co))
    attr.data.foreach_set("color", valeurs)


def couleur_sol(co):
    z = co.z + 1.2 * noise.noise(Vector((co.x * 0.08, co.y * 0.08, 0.3)))
    return _interpoler(ALTITUDES, z) + (0.0,)


def couleur_eau(prof):
    """Couleur et opacité de l'eau selon la profondeur ; écume blanche là où c'est très peu profond."""
    f = lisse((prof - 0.3) / 11.7)
    r, g, b = _interpoler(EAU, f)
    a = 0.55 + 0.43 * f
    ecume = max(0.0, min(1.0, 1 - (prof - 0.05) / 0.4))
    return (r + (1 - r) * ecume, g + (1 - g) * ecume, b + (1 - b) * ecume, max(a, 0.9 * ecume))


def exporter(c, dossier, anneaux, s_cerceau, fleches, lignes_perles, p_geyser):
    import export_unity as X
    scene = bpy.context.scene
    terrain, fond_loin = scene.objects["Terrain"], scene.objects["Fond lointain"]
    colorer_sommets(terrain, lambda i, co: couleur_sol(co))
    colorer_sommets(fond_loin, lambda i, co: _interpoler(ALTITUDES, -29.5) + (0.0,))
    for nom in ("Eau", "Ocean"):
        obj = scene.objects[nom]
        prof = [0.0] * len(obj.data.vertices)
        obj.data.attributes["profondeur"].data.foreach_get("value", prof)
        colorer_sommets(obj, lambda i, co: couleur_eau(prof[i]))
    speciaux = [terrain, fond_loin, scene.objects["Eau"], scene.objects["Ocean"]]
    exclus = {"Brume", "Perles"}
    autres = [o for o in scene.objects if o.type in ("MESH", "CURVE", "FONT") and o not in speciaux and o.name not in exclus
              and o.get("perso") not in ("rayon", "brume")]
    prets = X.preparer(autres)
    for o in speciaux:
        X.un_seul_materiau(o)
    # en carreaux de 80 m : Unity ne dessine que ceux que la caméra voit (gros gain sur une machine sans carte graphique)
    objets = X.decouper(prets + speciaux, taille=80.0)
    print(f"DECOUPE {len(prets) + len(speciaux)} objets -> {len(objets)}", flush=True)
    X.exporter_fbx(objets, os.path.join(dossier, "Modeles", "Niveaux", "volcan_plouf.fbx"))

    def v(p):
        return [round(p[0], 3), round(p[1], 3), round(p[2], 3)]

    donnees = {
        "nom": NOM,
        "repere": "Blender (x, y, z), z vers le haut ; niveau de la mer z = 0",
        "longueur": round(c.longueur, 3),
        "largeur": c.largeur,
        "pas": round(c.pas, 5),
        "points": [k for p in c.points for k in v(p)],  # x, y, z à la suite (JsonUtility ne lit pas les listes de listes)
        "s_points": [round(s, 2) for s in c.s_points],
        "zones": [{"nom": nom, "debut": round(d, 4), "fin": round(f, 4)} for nom, d, f in c.bornes()],
        "anneaux": [{"centre": v(c.position(s, u, h)), "direction": v(c.tangente(s)), "rayon": 4.4} for s, h, u in anneaux],
        "cerceau": {"centre": v(c.position(s_cerceau, 0, 7.5)), "direction": v(c.tangente(s_cerceau)), "rayon": 7.5},
        "fleches": [{"centre": v(c.position(s + 2.8, 0, 0.3)), "direction": v(c.tangente(s + 2.8)), "longueur": 9.0} for s in fleches],
        "perles": [x for s, u, h in lignes_perles for k in range(5) for x in v(c.position(s + k * 2.6, u, h))],
        "geyser": {"pied": v(p_geyser), "hauteur": round(min(26.0, -p_geyser.z - 1.5), 2)},
    }
    chemin = os.path.join(dossier, "Donnees", "volcan_plouf.json")
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(donnees, f)
    info("export", chemin)


# ---------------------------------------------------------------------------
# Vues
# ---------------------------------------------------------------------------
# Survol au drone pour la vidéo de lancement (vue "survol") : 4 points de Bézier pour la caméra, 2 cibles du regard
SURVOL = {
    "images": 68,
    "points": [(-190, -200, 150), (-60, -230, 120), (60, -190, 95), (110, -120, 70)],
    "cibles": [(-24, 0, -4), (-8, 10, 4)],
}


def viser(cam, position, cible):
    cam.location = position
    cam.rotation_mode = "XYZ"
    cam.rotation_euler = (Vector(cible) - Vector(position)).to_track_quat("-Z", "Y").to_euler()


def main():
    global CIRCUIT
    args = sys.argv[sys.argv.index("--") + 1:]
    dossier = os.path.abspath(args[0])  # sinon Blender part de la racine du disque pour les images
    vues = args[1].split(",") if len(args) > 1 and args[1] else ["plan", "aerienne", "lagon", "saut", "faille"]
    rapide = "rapide" in args[2:]
    export = "export" in vues  # dossier = Assets/Plouf du projet Unity
    if export:
        D.QUALITE = 0.5
    os.makedirs(dossier, exist_ok=True)
    hasard = random.Random(2026)

    c = CIRCUIT = Circuit(POINTS)
    sp = c.s_points
    info(f"CIRCUIT longueur {c.longueur:.0f} m, altitude {min(p.z for p in c.points):.1f} a {max(p.z for p in c.points):.1f} m")
    for nom, debut, fin in c.bornes():
        info(f"ZONE {nom} {debut:.3f} -> {fin:.3f}")
    scene = A.nouvelle_scene()
    D.vider_cache()
    A.debut("decor")
    lumiere_monde = ciel(scene)
    lampe = soleil(scene)
    volume, cube = brume(scene)
    opacite = relief_et_eau(pas=3.0 if export else 2.0)
    info("relief et eau")
    piste(c)
    depart(c)
    W, L = c.largeur, c.longueur
    # plus de turbo (retiré le 2026-11-20) : il ne reste que 3 anneaux qui font accélérer, et plus de flèches au sol
    liste_anneaux = [(sp[5] + 8, 4.5, 0), (sp[5] + 22, 13.0, 0),   # la faille : en bas, ou tout en haut pour les audacieux
                     (sp[7] + 2, 4.5, 0)]                          # la remontée
    anneaux_turbo(c, liste_anneaux)
    cerceau_saut(c, sp[9] + 4)
    fleches = []
    fleches_turbo(c, fleches)
    p_geyser = geyser(c, sp[6] + 6, hasard)
    lignes_perles = [(sp[1] + 10, 3.5, 1.8), (sp[3] - 4, -4.0, 1.8), (sp[5] + 18, 0.0, 9.0), (sp[11] + 4, -3.5, 1.4), (sp[13] + 6, 3.0, 1.4),
                     (sp[16] + 6, -3.0, 1.8)]
    perles(c, lignes_perles)
    info("piste")

    # endroits à garder libres pour les caméras
    crete = c.position(sp[9] - 2)
    vers_large = Vector((crete.x - ILE.x, crete.y - ILE.y, 0)).normalized()
    cam_saut = crete + vers_large * 24
    cam_saut.z = 1.6
    # vue du lagon : de trois quarts face au peloton, le volcan derrière lui
    s_lagon = sp[11] - 4
    peloton = c.position(s_lagon + 15)
    vers_cam = Vector((peloton.x - VOLCAN.x, peloton.y - VOLCAN.y, 0)).normalized()
    t = c.tangente(s_lagon + 15)
    cam_lagon = peloton + vers_cam * 17 + Vector((t.x, t.y, 0)).normalized() * 14
    cam_lagon.z = 2.1
    vise_lagon = Vector((peloton.x, peloton.y, 1.0)).lerp(Vector((VOLCAN.x, VOLCAN.y, RIM)), 0.22)
    reperes = decorer(c, hasard, reserves=[(cam_saut.x, cam_saut.y, 6.0), (cam_lagon.x, cam_lagon.y, 5.0)])
    info("decor")
    if export:
        exporter(c, dossier, liste_anneaux, sp[9] + 4, fleches, lignes_perles, p_geyser)
        return
    groupes = construire_coureurs(scene)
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
    rayons_lumiere = [o for o in scene.objects if o.get("perso") == "rayon"]
    extras = {}  # objets propres à une vue (écume, éclaboussures)

    def ambiance(sous_l_eau, densite=0.012, opacite_eau=0.98, vue=None):
        cube.hide_render = not sous_l_eau
        volume.inputs["Density"].default_value = densite
        opacite.outputs[0].default_value = opacite_eau
        lumiere_monde.inputs["Color"].default_value = A.couleur("6FB9E2" if sous_l_eau else "A8DAF8")
        lampe.data.energy = 3.2 if sous_l_eau else 3.6
        for obj in rayons_lumiere:
            obj.hide_render = not sous_l_eau
        for nom_vue, objets in extras.items():
            for obj in objets:
                obj.hide_render = nom_vue != vue

    def peloton_surface(s0, vue):
        """Les 6 coureurs à la surface du lagon, avec leur trace d'écume."""
        ecume = D.Lot(f"Ecume {vue}", [])
        for nom, ds, u, roulis in PLACEMENT:
            p = poser(groupes[nom], nom, c, s0 + ds, u, roulis, surface=True)
            t = c.tangente(s0 + ds)
            D.sillage_surface(ecume, p - Vector((t.x, t.y, 0)).normalized() * 1.4, -t, 9.0, hasard)
        extras[vue] = [ecume.fin()]

    def rendre(nom):
        A.rendre(scene, os.path.join(dossier, nom))
        info("rendu", nom)

    if "lagon" in vues or "aerienne" in vues or "plan" in vues or "survol" in vues:
        peloton_surface(s_lagon, "lagon")

    if "survol" in vues:
        # survol au drone (vidéo de lancement) : la caméra est animée sur SURVOL images, rien n'est rendu ici
        ambiance(False, opacite_eau=0.9, vue="lagon")
        donnees.type, donnees.lens = "PERSP", 28
        A.survol(scene, cam, SURVOL["points"], SURVOL["cibles"], SURVOL["images"])
        return scene

    if "lagon" in vues:
        ambiance(False, vue="lagon")
        donnees.type, donnees.lens = "PERSP", 26
        viser(cam, cam_lagon, vise_lagon)
        rendre("vue_lagon.png")

    if "aerienne" in vues:
        ambiance(False, opacite_eau=0.9, vue="lagon")
        donnees.type, donnees.lens = "PERSP", 30
        centre = Vector((-24, -8, 0))
        viser(cam, centre + Vector((0.5, -0.72, 0.62)).normalized() * 245, centre + Vector((0, 8, -4)))
        rendre("vue_aerienne.png")

    if "plan" in vues:
        ambiance(False, opacite_eau=0.5, vue="lagon")
        for obj in scene.objects:
            if obj.get("perso") == "nuages":
                obj.hide_render = True
        centre = Vector((-32, -15, 0))
        donnees.type, donnees.ortho_scale = "ORTHO", 385
        cam.location = centre + Vector((0, 0, 300))
        cam.rotation_euler = (0, 0, 0)
        rendre("plan.png")
        bpy.context.view_layer.update()

        def pixel(x, y, z=0.0):
            v = world_to_camera_view(scene, cam, Vector((x, y, z)))
            return [round(v.x * 1920), round((1 - v.y) * 1080)]

        points = {nom: pixel(x, y) for nom, (x, y, _z) in reperes.items()}
        points["depart"] = pixel(*c.position(0)[:2])
        points["jardin"] = pixel(*c.position(sp[2] + 10, -(W / 2 + 12))[:2])
        points["faille"] = pixel(*c.position(sp[5], 0)[:2])
        points["geyser"] = pixel(p_geyser.x, p_geyser.y)
        points["saut"] = pixel(*c.position(sp[9] + 4)[:2])
        points["lagon"] = pixel(*c.position(sp[13], W / 2 + 10)[:2])
        points["passe"] = pixel(*c.position(sp[17])[:2])
        points["peloton"] = pixel(*c.position(sp[5] + 8)[:2])  # le HUD se pose sur la vue de la faille
        donnees_plan = {
            "reperes": points,
            "piste": [pixel(p.x, p.y) for p in c.points[::4]],
            "longueur": round(L),
            "zones": [[nom, round(debut, 4), round(fin, 4)] for nom, debut, fin in c.bornes()],
            "profil": [[round(i * c.pas, 1), round(c.points[i].z, 2)] for i in range(0, c.n, 3)],
            "marques": {"saut": round(sp[9] + 4, 1), "geyser": round(sp[6] + 6, 1), "depart": 0},
            "anneaux": [[round(s, 1), round(c.position(s, u, h).z, 2)] for s, h, u in liste_anneaux],
        }
        with open(os.path.join(dossier, "plan_reperes.json"), "w", encoding="utf-8") as f:
            json.dump(donnees_plan, f)
        for obj in scene.objects:
            if obj.get("perso") == "nuages":
                obj.hide_render = False

    if "saut" in vues:
        sc = sp[9]
        ecla = D.Lot("Eclaboussures saut", [])
        poser(groupes["poisson-globe"], "poisson-globe", c, sc + 4, 0.3, 10, hauteur=5.0, tangage=0.3)  # dans le cerceau
        poser(groupes["pieuvre"], "pieuvre", c, sc - 3, 4.0, -6)
        poser(groupes["poisson-clown"], "poisson-clown", c, sc - 10, -3.5, 5)
        poser(groupes["crabe"], "crabe", c, sc - 15, 2.5, -4)
        poser(groupes["blobfish"], "blobfish", c, sc - 26, -4.0, 6)
        poser(groupes["huitre"], "huitre", c, sc - 31, 3.5, -5)
        for s, u in ((sc - 10, -3.5), (sc - 3, 4.0), (sc + 1, 0.5)):
            q = c.position(s, u)
            D.eclaboussure(ecla, (q.x, q.y, 0.05), 1.6, hasard)
        extras["saut"] = [ecla.fin()]
        ambiance(False, vue="saut")
        donnees.type, donnees.lens = "PERSP", 28
        cam_pos = c.position(sc - 21, W / 2 + 2.0)
        cam_pos.z = 1.1
        viser(cam, cam_pos, c.position(sc + 4, 0.3, 5.0))
        rendre("vue_saut.png")

    if "faille" in vues:
        s0 = sp[5] - 4
        for nom, ds, u, roulis in PLACEMENT:
            poser(groupes[nom], nom, c, s0 + ds, u, roulis)
        ambiance(True, densite=0.016, vue="faille")
        donnees.type, donnees.lens = "PERSP", 26
        viser(cam, c.position(s0 - 10, 1.8, 5.0), c.position(s0 + 16, 0.5, 3.0))
        rendre("vue_faille.png")


if __name__ == "__main__":
    main()
