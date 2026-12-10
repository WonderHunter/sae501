# Éléments de décor sous-marin pour les niveaux : coraux, algues, rochers, maisons, canard géant, poissons, bulles...
# Les petites formes nombreuses sont rangées dans des "lots" (un seul objet par lot) : beaucoup plus rapide.
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector, noise

import atelier as A

HAUT = Vector((0, 0, 1))


# ---------------------------------------------------------------------------
# Matériaux (mis en cache pour ne pas en créer des centaines)
# ---------------------------------------------------------------------------
_cache = {}
# matière des faces (textures du jeu, voir outils/textures.py) quand mat() ne la précise pas :
# on peut la changer le temps de fabriquer un objet (canards en plastique, etc.)
MATIERE_DEFAUT = "defaut"


def mat(hexa, rugosite=0.4, vernis=0.4, alpha=1.0, emission=0.0, matiere=None):
    matiere = matiere or MATIERE_DEFAUT
    cle = (hexa, rugosite, vernis, alpha, emission, matiere)
    if cle not in _cache or _cache[cle].name not in bpy.data.materials:
        m = A.materiau(f"Decor {hexa} {matiere}", hexa, rugosite, vernis, alpha, emission)
        m["matiere"] = matiere
        _cache[cle] = m
    return _cache[cle]


def vider_cache():
    _cache.clear()


def mat_cerveau(clair, fonce):
    """Corail cerveau : sillons sinueux en relief (texture de vagues très déformée)."""
    m = A.materiau(f"Cerveau {clair}", clair, rugosite=0.5, vernis=0.3)
    arbre, p = m.node_tree, A._bsdf(m)
    coord = arbre.nodes.new("ShaderNodeTexCoord")
    vagues = arbre.nodes.new("ShaderNodeTexWave")
    vagues.inputs["Scale"].default_value = 0.9
    vagues.inputs["Distortion"].default_value = 9.0
    vagues.inputs["Detail"].default_value = 3.0
    rampe = A._rampe(arbre, [(0.25, fonce), (0.6, clair)])
    relief = arbre.nodes.new("ShaderNodeBump")
    relief.inputs["Strength"].default_value = 0.6
    arbre.links.new(coord.outputs["Object"], vagues.inputs["Vector"])
    arbre.links.new(vagues.outputs["Fac"], rampe.inputs["Fac"])
    arbre.links.new(rampe.outputs["Color"], p.inputs["Base Color"])
    arbre.links.new(vagues.outputs["Fac"], relief.inputs["Height"])
    arbre.links.new(relief.outputs["Normal"], p.inputs["Normal"])
    return m


def mat_sable(base="F3D9A4", teintes=("E2BE80", "F0D49C"), nom="Sable"):
    """Sable clair avec des rides et des reflets de lumière (caustiques) qui dansent au fond."""
    m = A.materiau(nom, base, rugosite=0.85, vernis=0.0)
    arbre, p = m.node_tree, A._bsdf(m)
    coord = arbre.nodes.new("ShaderNodeTexCoord")
    rides = arbre.nodes.new("ShaderNodeTexWave")
    rides.inputs["Scale"].default_value = 0.35
    rides.inputs["Distortion"].default_value = 4.0
    relief = arbre.nodes.new("ShaderNodeBump")
    relief.inputs["Strength"].default_value = 0.25
    taches = arbre.nodes.new("ShaderNodeTexNoise")
    taches.inputs["Scale"].default_value = 0.05
    teinte = A._rampe(arbre, [(0.35, teintes[0]), (0.65, teintes[1])])
    caustiques = arbre.nodes.new("ShaderNodeTexVoronoi")
    caustiques.feature = "DISTANCE_TO_EDGE"
    caustiques.inputs["Scale"].default_value = 0.32
    lignes = A._rampe(arbre, [(0.0, "FFFFFF"), (0.035, "000000")])
    # les reflets ne couvrent pas tout le sol : ils apparaissent par plaques
    plaques = arbre.nodes.new("ShaderNodeTexNoise")
    plaques.inputs["Scale"].default_value = 0.035
    masque = A._rampe(arbre, [(0.45, "000000"), (0.68, "FFFFFF")])
    melange = arbre.nodes.new("ShaderNodeMath")
    melange.operation = "MULTIPLY"
    arbre.links.new(coord.outputs["Object"], plaques.inputs["Vector"])
    arbre.links.new(plaques.outputs["Fac"], masque.inputs["Fac"])
    brillance = arbre.nodes.new("ShaderNodeMath")
    brillance.operation = "MULTIPLY"
    brillance.inputs[1].default_value = 0.45
    arbre.links.new(coord.outputs["Object"], rides.inputs["Vector"])
    arbre.links.new(rides.outputs["Fac"], relief.inputs["Height"])
    arbre.links.new(relief.outputs["Normal"], p.inputs["Normal"])
    arbre.links.new(coord.outputs["Object"], taches.inputs["Vector"])
    arbre.links.new(taches.outputs["Fac"], teinte.inputs["Fac"])
    arbre.links.new(teinte.outputs["Color"], p.inputs["Base Color"])
    arbre.links.new(coord.outputs["Object"], caustiques.inputs["Vector"])
    arbre.links.new(caustiques.outputs["Distance"], lignes.inputs["Fac"])
    arbre.links.new(lignes.outputs["Color"], melange.inputs[0])
    arbre.links.new(masque.outputs["Color"], melange.inputs[1])
    arbre.links.new(melange.outputs["Value"], brillance.inputs[0])
    A._entree(p, ["Emission Color", "Emission"], A.couleur("D8FBFF"))
    arbre.links.new(brillance.outputs["Value"], p.inputs["Emission Strength"])
    return m


def mat_damier(clair="FFFFFF", fonce="1A0B4C", taille=1.0):
    m = A.materiau("Damier", clair, rugosite=0.5, vernis=0.2)
    arbre, p = m.node_tree, A._bsdf(m)
    coord = arbre.nodes.new("ShaderNodeTexCoord")
    damier = arbre.nodes.new("ShaderNodeTexChecker")
    damier.inputs["Scale"].default_value = 1.0 / taille
    damier.inputs["Color1"].default_value = A.couleur(clair)
    damier.inputs["Color2"].default_value = A.couleur(fonce)
    arbre.links.new(coord.outputs["Object"], damier.inputs["Vector"])
    arbre.links.new(damier.outputs["Color"], p.inputs["Base Color"])
    return m


def mat_rayon():
    """Rayon de lumière qui tombe de la surface : lumineux, transparent, qui s'efface vers le bas."""
    m = bpy.data.materials.new("Rayon de lumiere")
    try:
        m.use_nodes = True
    except Exception:
        pass
    arbre = m.node_tree
    arbre.nodes.clear()
    sortie = arbre.nodes.new("ShaderNodeOutputMaterial")
    transparent = arbre.nodes.new("ShaderNodeBsdfTransparent")
    lumiere = arbre.nodes.new("ShaderNodeEmission")
    lumiere.inputs["Color"].default_value = A.couleur("C8FAFF")
    lumiere.inputs["Strength"].default_value = 1.0
    melange = arbre.nodes.new("ShaderNodeMixShader")
    coord = arbre.nodes.new("ShaderNodeTexCoord")
    xyz = arbre.nodes.new("ShaderNodeSeparateXYZ")
    rampe = A._rampe(arbre, [(0.0, "000000"), (0.3, "3D3D3D"), (1.0, "262626")])  # opacité : ~5 % au milieu
    arbre.links.new(coord.outputs["Generated"], xyz.inputs[0])
    arbre.links.new(xyz.outputs["Z"], rampe.inputs["Fac"])
    arbre.links.new(rampe.outputs["Color"], melange.inputs["Fac"])
    arbre.links.new(transparent.outputs["BSDF"], melange.inputs[1])
    arbre.links.new(lumiere.outputs["Emission"], melange.inputs[2])
    arbre.links.new(melange.outputs["Shader"], sortie.inputs["Surface"])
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


# ---------------------------------------------------------------------------
# Lot : plein de petites formes dans un seul objet
# ---------------------------------------------------------------------------
def _rotation(r):
    if r is None:
        return Matrix.Identity(4)
    if isinstance(r, Matrix):
        return r.to_4x4() if len(r) == 3 else r
    return r.to_matrix().to_4x4()


def _matrice(centre, rotation, echelle):
    return Matrix.Translation(Vector(centre)) @ _rotation(rotation) @ Matrix.Diagonal((echelle[0], echelle[1], echelle[2], 1.0))


QUALITE = 1.0  # < 1 : moins de segments par forme (export vers le jeu)


def _seg(n, mini=6):
    return max(mini, int(round(n * QUALITE)))


def vers(direction):
    """Rotation qui amène l'axe Z sur 'direction'."""
    return HAUT.rotation_difference(Vector(direction).normalized())


class Lot:
    """Accumule sommets et faces dans des listes (chaque forme est fabriquée à part dans un petit bmesh),
    puis crée un seul objet à la fin."""

    def __init__(self, nom, materiaux):
        self.nom = nom
        self.materiaux = list(materiaux)
        self.sommets, self.faces, self.indices = [], [], []
        self.uvs = {}   # face -> coordonnées de texture de ses coins (voir face)

    def indice(self, m):
        if m not in self.materiaux:
            self.materiaux.append(m)
        return self.materiaux.index(m)

    def _ajouter(self, bm, m, deformer=None):
        base, i_mat = len(self.sommets), self.indice(m)
        bm.verts.index_update()
        for v in bm.verts:
            self.sommets.append(tuple(deformer(v.co) if deformer else v.co))
        for f in bm.faces:
            self.faces.append([base + v.index for v in f.verts])
            self.indices.append(i_mat)
        bm.free()

    def sphere(self, m, centre, rayon, echelle=(1, 1, 1), rotation=None, segments=16, anneaux=8):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=_seg(segments), v_segments=_seg(anneaux, 4), radius=rayon,
                                  matrix=_matrice(centre, rotation, echelle))
        self._ajouter(bm, m)

    def ico(self, m, centre, rayon, echelle=(1, 1, 1), rotation=None, subdivisions=2, bosses=0.0, graine=0.0):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=subdivisions if QUALITE >= 1 else max(1, subdivisions - 1), radius=rayon,
                                   matrix=_matrice(centre, rotation, echelle))
        c, g = Vector(centre), Vector((graine, graine, graine))
        self._ajouter(bm, m, (lambda co: c + (co - c) * (1 + bosses * noise.noise((co - c) * (1.3 / rayon) + g))) if bosses else None)

    def cone(self, m, a, b, r1, r2, segments=12):
        """Cône (ou cylindre) du point a au point b."""
        a, b = Vector(a), Vector(b)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=_seg(segments, 5), radius1=r1, radius2=r2,
                              depth=(b - a).length, matrix=_matrice((a + b) / 2, vers(b - a), (1, 1, 1)))
        self._ajouter(bm, m)

    def boite(self, m, centre, taille, rotation=None):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0, matrix=_matrice(centre, rotation, taille))
        self._ajouter(bm, m)

    def tore(self, m, centre, grand, petit, direction=(0, 0, 1), segments=(32, 8)):
        """Anneau (tore) dont l'axe pointe vers 'direction'."""
        rot = vers(direction).to_matrix()
        base, c = len(self.sommets), Vector(centre)
        na, nb = _seg(segments[0], 8), _seg(segments[1], 4)
        for i in range(na):
            a = 2 * math.pi * i / na
            for j in range(nb):
                b = 2 * math.pi * j / nb
                p = Vector(((grand + petit * math.cos(b)) * math.cos(a), (grand + petit * math.cos(b)) * math.sin(a), petit * math.sin(b)))
                self.sommets.append(tuple(c + rot @ p))
        i_mat = self.indice(m)
        for i in range(na):
            for j in range(nb):
                self.faces.append([base + i * nb + j, base + ((i + 1) % na) * nb + j, base + ((i + 1) % na) * nb + (j + 1) % nb,
                                   base + i * nb + (j + 1) % nb])
                self.indices.append(i_mat)

    def face(self, m, points, uv=None):
        """uv : coordonnées de texture de chaque coin (en mètres, ou 0..1 pour un carreau), sinon projection dans le jeu."""
        base = len(self.sommets)
        self.sommets.extend(tuple(p) for p in points)
        if uv is not None:
            self.uvs[len(self.faces)] = [tuple(q) for q in uv]
        self.faces.append(list(range(base, base + len(points))))
        self.indices.append(self.indice(m))

    def grille(self, m, rangs, ferme=True, motif=None):
        """Bande de quadrilatères entre des rangées de points (route, bordures) ; motif(i) -> matériau de la rangée i."""
        base, n, k = len(self.sommets), len(rangs), len(rangs[0])
        for rang in rangs:
            self.sommets.extend(tuple(p) for p in rang)
        for i in range(n if ferme else n - 1):
            a, b = base + i * k, base + ((i + 1) % n) * k
            for j in range(k - 1):
                self.faces.append([a + j, b + j, b + j + 1, a + j + 1])
                self.indices.append(self.indice(motif(i) if motif else m))

    def fin(self, lisse=True):
        donnees = bpy.data.meshes.new(self.nom)
        donnees.from_pydata(self.sommets, [], self.faces)
        donnees.polygons.foreach_set("material_index", self.indices)
        donnees.polygons.foreach_set("use_smooth", [lisse] * len(self.faces))
        donnees.update()
        uvs = self.uvs
        if uvs:
            # calque "UV" (le 1er) : coordonnées des faces qui en ont ; "Avec UV" (attribut de face) les signale au jeu
            import numpy as np
            debut = np.empty(len(self.faces), dtype=np.int64)
            donnees.polygons.foreach_get("loop_start", debut)
            valeurs = np.zeros((len(donnees.loops), 2), dtype=np.float32)
            avec = np.zeros(len(self.faces), dtype=bool)
            for f, coins in uvs.items():
                valeurs[debut[f]:debut[f] + len(coins)] = coins
                avec[f] = True
            calque = donnees.uv_layers.new(name="UV")
            calque.data.foreach_set("uv", valeurs.ravel())
            attr = donnees.attributes.new("Avec UV", "BOOLEAN", "FACE")
            attr.data.foreach_set("value", avec)
        obj = bpy.data.objects.new(self.nom, donnees)
        bpy.context.scene.collection.objects.link(obj)
        for m in self.materiaux:
            obj.data.materials.append(m)
        obj["perso"] = "decor"
        return obj


# ---------------------------------------------------------------------------
# Coraux, algues, rochers...
# ---------------------------------------------------------------------------
CORAUX = ["FF6F91", "FF9AC8", "884AEB", "B98CFF", "FF9400", "FFB38A", "FFE500", "0FCFFE", "FF5A5A"]


def corail_cerveau(lot, materiaux, centre, rayon, hasard):
    m = hasard.choice(materiaux)
    lot.sphere(m, Vector(centre) - Vector((0, 0, rayon * 0.25)), rayon, echelle=(1, 1, 0.72),
               rotation=Quaternion((0, 0, 1), hasard.uniform(0, 6.3)), segments=28, anneaux=14)


def corail_branchu(lot, centre, hauteur, couleur, hasard):
    m = mat(couleur, rugosite=0.45, vernis=0.35)

    def branche(a, direction, longueur, rayon, profondeur):
        b = a + direction * longueur
        lot.cone(m, a, b, rayon, rayon * 0.78, segments=10)
        lot.sphere(m, b, rayon * (1.05 if profondeur == 0 else 0.8), segments=10, anneaux=6)
        if profondeur == 0:
            return
        for _ in range(hasard.choice((2, 2, 3))):
            nouvelle = (direction + Vector((hasard.uniform(-0.9, 0.9), hasard.uniform(-0.9, 0.9), hasard.uniform(0.2, 0.7)))).normalized()
            branche(b, nouvelle, longueur * hasard.uniform(0.62, 0.8), rayon * 0.74, profondeur - 1)

    branche(Vector(centre) - Vector((0, 0, 0.3)), Vector((hasard.uniform(-0.15, 0.15), hasard.uniform(-0.15, 0.15), 1)).normalized(),
            hauteur * 0.36, hauteur * 0.075, 3)


def corail_table(lot, centre, rayon, couleur, dessus, hasard):
    """Grand corail en forme de table (ou de champignon) : un pied et un chapeau plat."""
    c = Vector(centre)
    hauteur = rayon * hasard.uniform(0.6, 0.95)
    lot.cone(mat(couleur, 0.45, 0.3), c - Vector((0, 0, 0.5)), c + Vector((0, 0, hauteur)), rayon * 0.22, rayon * 0.14, segments=16)
    lot.sphere(mat(couleur, 0.45, 0.3), c + Vector((0, 0, hauteur)), rayon, echelle=(1, 1, 0.26), segments=32, anneaux=12)
    lot.sphere(mat(dessus, 0.45, 0.3), c + Vector((0, 0, hauteur + rayon * 0.1)), rayon * 0.82, echelle=(1, 1, 0.2), segments=32, anneaux=12)
    # petits polypes sur le dessus
    for _ in range(int(rayon * 2)):
        a, r = hasard.uniform(0, 6.3), rayon * math.sqrt(hasard.uniform(0, 0.55))
        lot.sphere(mat(couleur, 0.45, 0.3), c + Vector((math.cos(a) * r, math.sin(a) * r, hauteur + rayon * 0.24)),
                   rayon * hasard.uniform(0.05, 0.09), segments=10, anneaux=6)


def corail_tubes(lot, centre, rayon, couleur, hasard):
    """Grappe de tubes (orgues) avec un trou sombre au sommet."""
    c = Vector(centre)
    for _ in range(hasard.randint(5, 9)):
        a, r = hasard.uniform(0, 6.3), rayon * math.sqrt(hasard.uniform(0, 1))
        base = c + Vector((math.cos(a) * r, math.sin(a) * r, -0.3))
        h = hasard.uniform(1.2, 3.6) * rayon / 1.8
        e = hasard.uniform(0.3, 0.5) * rayon / 1.8
        haut = base + Vector((hasard.uniform(-0.3, 0.3), hasard.uniform(-0.3, 0.3), h))
        lot.cone(mat(couleur, 0.45, 0.3), base, haut, e * 0.85, e, segments=14)
        lot.cone(mat("3A1A6B", 0.7, 0.0), haut - Vector((0, 0, 0.1)), haut + Vector((0, 0, 0.012)), e * 0.72, e * 0.72, segments=14)


def eventail(lot, centre, rayon, couleur, hasard):
    """Gorgone : grand éventail plat sur un petit pied."""
    c = Vector(centre)
    angle = hasard.uniform(0, math.pi)
    rot = Quaternion((0, 0, 1), angle)
    lot.cone(mat(couleur, 0.5, 0.2), c - Vector((0, 0, 0.3)), c + Vector((0, 0, rayon * 0.35)), rayon * 0.1, rayon * 0.07, segments=8)
    lot.sphere(mat(couleur, 0.5, 0.2), c + Vector((0, 0, rayon * 1.05)), rayon, echelle=(1, 0.07, 0.85), rotation=rot, segments=24, anneaux=12)
    lot.sphere(mat("FFFFFF", 0.5, 0.2), c + Vector((0, 0, rayon * 1.05)), rayon * 0.55, echelle=(1, 0.09, 0.85), rotation=rot,
               segments=16, anneaux=8)


def algue(lot, base, hauteur, hasard, m_tige, m_feuille):
    """Grande algue ondulante (tiges en cônes enchaînés) avec des feuilles."""
    phase, ampleur = hasard.uniform(0, 6.3), hasard.uniform(0.4, 1.0)
    direction = Vector((math.cos(phase), math.sin(phase), 0))
    n = 9
    points = [Vector(base) + Vector((0, 0, -0.3)) + direction * ampleur * math.sin(1.7 * k / n * math.pi + phase) * (k / n)
              + Vector((0, 0, hauteur * k / n)) for k in range(n + 1)]
    for k in range(n):
        r1, r2 = 0.32 * (1 - k / n) + 0.08, 0.32 * (1 - (k + 1) / n) + 0.08
        lot.cone(m_tige, points[k], points[k + 1], r1, r2, segments=8)
        lot.sphere(m_tige, points[k + 1], r2, segments=8, anneaux=4)
        if k >= 1:
            cote = 1 if k % 2 else -1
            perp = Vector((-direction.y, direction.x, 0)) * cote
            feuille = points[k] + perp * 0.55 + Vector((0, 0, 0.3))
            lot.sphere(m_feuille, feuille, 1.0, echelle=(0.18, 0.75, 0.32),
                       rotation=Quaternion((0, 0, 1), math.atan2(perp.y, perp.x) - math.pi / 2) @ Quaternion((1, 0, 0), 0.6),
                       segments=10, anneaux=6)


def rocher(lot, centre, rayon, couleur, hasard):
    lot.ico(mat(couleur, 0.8, 0.0), Vector(centre) - Vector((0, 0, rayon * 0.3)), rayon,
            echelle=(1, hasard.uniform(0.7, 1.0), hasard.uniform(0.5, 0.75)), rotation=Quaternion((0, 0, 1), hasard.uniform(0, 6.3)),
            subdivisions=3, bosses=0.28, graine=hasard.uniform(0, 100))


def etoile(lot, centre, rayon, couleur, angle, z):
    pts = []
    for k in range(10):
        a = angle + math.pi * k / 5
        r = rayon if k % 2 == 0 else rayon * 0.45
        pts.append((centre[0] + math.cos(a) * r, centre[1] + math.sin(a) * r, z))
    lot.face(mat(couleur, 0.6, 0.1), pts)


# ---------------------------------------------------------------------------
# Maisons du village, phare, canard géant
# ---------------------------------------------------------------------------
def porte_et_fenetres(lot, centre, avant, rayon_maison, hauteur_porte, hasard, fenetres=2):
    """Porte ronde violette et hublots allumés, plaqués sur la façade (avant = direction de la façade)."""
    avant = Vector((avant[0], avant[1], 0)).normalized()
    cote = Vector((-avant.y, avant.x, 0))
    pied = Vector(centre) + avant * rayon_maison
    face = Quaternion((0, 0, 1), math.atan2(avant.y, avant.x) - math.pi / 2)  # axe local Y -> avant
    lot.sphere(mat(A.VIOLET, 0.4, 0.4), pied + Vector((0, 0, hauteur_porte * 0.45)), 1.0,
               echelle=(hauteur_porte * 0.4, 0.25, hauteur_porte * 0.55), rotation=face, segments=20, anneaux=10)
    lot.sphere(mat(A.JAUNE, 0.3, 0.6), pied + avant * 0.2 + cote * hauteur_porte * 0.22 + Vector((0, 0, hauteur_porte * 0.42)),
               hauteur_porte * 0.06)
    for k in range(fenetres):
        cote_f = -1 if k % 2 == 0 else 1
        position = pied - avant * 0.35 + cote * cote_f * rayon_maison * 0.5 + Vector((0, 0, hauteur_porte * (1.2 + 0.5 * (k // 2))))
        lot.tore(mat("FFFFFF", 0.3, 0.6), position, hauteur_porte * 0.22, hauteur_porte * 0.06, direction=avant, segments=(24, 6))
        lot.cone(mat("FFE9A0", 0.3, 0.0, emission=2.5), position - avant * 0.05, position + avant * 0.05, hauteur_porte * 0.2,
                 hauteur_porte * 0.2, segments=20)


def maison_conque(lot, centre, taille, avant, hasard):
    """Maison dans un grand coquillage en spirale, debout."""
    c = Vector(centre)
    m_coque, m_arete = mat("FFB38A", 0.4, 0.5), mat("FFF3E6", 0.4, 0.5)
    hauteur = taille * 2.4
    lot.cone(m_coque, c - Vector((0, 0, 0.5)), c + Vector((0, 0, hauteur)), taille, taille * 0.08, segments=32)
    lot.sphere(m_coque, c + Vector((0, 0, taille * 0.15)), taille * 1.02, echelle=(1, 1, 0.55), segments=32, anneaux=16)
    # arête en spirale
    tours, n = 4.5, 120
    precedent = None
    for k in range(n + 1):
        t = k / n
        a = 2 * math.pi * tours * t
        r = taille * (1 - t) * 1.0 + taille * 0.08
        p = c + Vector((math.cos(a) * r, math.sin(a) * r, hauteur * t * 0.97 + taille * 0.3 * (1 - t)))
        if precedent is not None:
            lot.cone(m_arete, precedent, p, taille * 0.11 * (1 - t) + 0.08, taille * 0.11 * (1 - t) + 0.08, segments=8)
        lot.sphere(m_arete, p, taille * 0.11 * (1 - t) + 0.08, segments=8, anneaux=4)
        precedent = p
    porte_et_fenetres(lot, c, avant, taille * 0.92, taille * 0.8, hasard, fenetres=3)


def maison_oursin(lot, centre, taille, avant, hasard):
    """Maison oursin : une boule violette hérissée de piquants, avec une porte et des hublots."""
    c = Vector(centre) + Vector((0, 0, taille * 0.7))
    lot.sphere(mat("6B35C8", 0.35, 0.5), c, taille, echelle=(1, 1, 0.92), segments=32, anneaux=16)
    avant_v = Vector((avant[0], avant[1], 0)).normalized()
    nombre, angle_or = 160, math.pi * (3 - math.sqrt(5))
    for i in range(nombre):
        z = 1 - (i + 0.5) / nombre * 2
        r = math.sqrt(1 - z * z)
        d = Vector((math.cos(i * angle_or) * r, math.sin(i * angle_or) * r, z))
        if d.z < -0.45 or (d.dot(avant_v) > 0.55 and d.z < 0.55):
            continue
        base = c + Vector((d.x, d.y, d.z * 0.92)) * taille * 0.95
        lot.cone(mat("B98CFF" if i % 3 else "E3D4FF", 0.35, 0.5), base, base + d * taille * 0.55, taille * 0.07, taille * 0.012, segments=6)
    porte_et_fenetres(lot, Vector(centre), avant, taille * 0.86, taille * 0.75, hasard, fenetres=2)


def phare_bouteille(lot, centre, taille, avant):
    """Phare dans une grande bouteille à la mer : verre teinté, bouchon, et une lampe qui brille dans le goulot."""
    c = Vector(centre)
    m_verre = mat("7FF3E0", 0.05, 1.0, alpha=0.35)
    lot.cone(m_verre, c - Vector((0, 0, 0.5)), c + Vector((0, 0, taille * 2.2)), taille, taille, segments=32)
    lot.sphere(m_verre, c + Vector((0, 0, taille * 2.2)), taille, echelle=(1, 1, 0.6), segments=32, anneaux=12)
    lot.cone(m_verre, c + Vector((0, 0, taille * 2.5)), c + Vector((0, 0, taille * 3.5)), taille * 0.38, taille * 0.38, segments=24)
    lot.tore(m_verre, c + Vector((0, 0, taille * 3.45)), taille * 0.4, taille * 0.08, segments=(24, 6))
    lot.cone(mat("C98A5A", 0.8, 0.0), c + Vector((0, 0, taille * 3.5)), c + Vector((0, 0, taille * 4.0)), taille * 0.36, taille * 0.42, segments=20)
    lot.sphere(mat("FFF2A8", 0.2, 0.0, emission=12.0), c + Vector((0, 0, taille * 2.95)), taille * 0.28)
    # petite maison rouge et blanche à l'intérieur de la bouteille
    lot.cone(mat("FF5A5A", 0.4, 0.3), c - Vector((0, 0, 0.3)), c + Vector((0, 0, taille * 0.9)), taille * 0.6, taille * 0.6, segments=20)
    lot.cone(mat("FFFFFF", 0.4, 0.3), c + Vector((0, 0, taille * 0.9)), c + Vector((0, 0, taille * 1.5)), taille * 0.6, taille * 0.12, segments=20)
    porte_et_fenetres(lot, c, avant, taille * 0.58, taille * 0.5, random.Random(1), fenetres=0)


def canard_geant(lot, centre, taille, cap, inclinaison=0.25):
    """Clin d'œil à la borne Anatidae : un canard de bain géant échoué dans le sable."""
    c = Vector(centre)
    tourne = Quaternion((0, 0, 1), cap) @ Quaternion((0, 1, 0), inclinaison)

    def ici(p):
        return c + tourne @ Vector(p) * taille

    m_jaune, m_bec = mat(A.JAUNE, 0.25, 0.8), mat(A.ORANGE, 0.25, 0.8)
    lot.sphere(m_jaune, ici((0, 0, 0.3)), taille, echelle=(1.25, 0.95, 0.72), rotation=tourne, segments=32, anneaux=16)
    lot.sphere(m_jaune, ici((-1.1, 0, 0.75)), taille * 0.42, echelle=(1, 0.8, 1.1), rotation=tourne @ Quaternion((0, 1, 0), -0.6),
               segments=20, anneaux=10)
    lot.sphere(m_jaune, ici((0.55, 0, 1.15)), taille * 0.62, rotation=tourne, segments=32, anneaux=16)
    lot.sphere(m_bec, ici((1.12, 0, 1.02)), taille * 0.3, echelle=(1.0, 1.1, 0.42), rotation=tourne, segments=20, anneaux=10)
    for cote in (-1, 1):
        lot.sphere(mat("FFFFFF", 0.2, 0.6), ici((1.0, 0.27 * cote, 1.39)), taille * 0.15, segments=16, anneaux=8)
        lot.sphere(mat("12082E", 0.3, 0.0), ici((1.1, 0.32 * cote, 1.44)), taille * 0.08, segments=12, anneaux=6)
        lot.sphere(m_jaune, ici((-0.05, 0.82 * cote, 0.55)), taille * 0.42, echelle=(1.2, 0.35, 0.6), rotation=tourne, segments=16, anneaux=8)


# ---------------------------------------------------------------------------
# Vie et ambiance : poissons, bulles, rayons de lumière
# ---------------------------------------------------------------------------
def banc_de_poissons(lot, centre, direction, nombre, couleur, hasard, taille=1.0):
    d = Vector(direction).normalized()
    rot = Vector((0, -1, 0)).rotation_difference(d)  # les poissons regardent vers -Y à la base
    for _ in range(nombre):
        p = Vector(centre) + Vector((hasard.uniform(-4, 4), hasard.uniform(-4, 4), hasard.uniform(-1.5, 1.5)))
        s = taille * hasard.uniform(0.8, 1.2)
        lot.sphere(mat(couleur, 0.35, 0.5), p, s, echelle=(0.28, 0.62, 0.42), rotation=rot, segments=14, anneaux=8)
        lot.sphere(mat(couleur, 0.35, 0.5), p + rot @ Vector((0, 0.72, 0)) * s, s, echelle=(0.06, 0.24, 0.32), rotation=rot,
                   segments=10, anneaux=6)
        for cote in (-1, 1):
            oeil = p + rot @ Vector((0.17 * cote, -0.36, 0.1)) * s
            lot.sphere(mat("FFFFFF", 0.2, 0.6), oeil, s * 0.11, segments=10, anneaux=6)
            lot.sphere(mat("12082E", 0.3, 0.0), oeil + rot @ Vector((0.05 * cote, -0.05, 0)) * s, s * 0.06, segments=8, anneaux=4)


def colonne_de_bulles(lot, base, hauteur, hasard, m_bulle):
    p = Vector(base)
    z = 0.0
    while z < hauteur:
        r = 0.12 + 0.35 * (z / hauteur) * hasard.uniform(0.5, 1.0)
        lot.sphere(m_bulle, p + Vector((hasard.uniform(-0.5, 0.5) * (0.3 + z / hauteur), hasard.uniform(-0.5, 0.5) * (0.3 + z / hauteur), z)),
                   r, segments=12, anneaux=6)
        z += r * 2.2 + hasard.uniform(0.2, 0.9)


def rayon_de_lumiere(m, sommet, pied, rayon):
    """Grand faisceau de lumière (cône tronqué) de la surface jusqu'au sable."""
    sommet, pied = Vector(sommet), Vector(pied)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=rayon, radius2=rayon * 0.7, depth=(sommet - pied).length, location=(sommet + pied) / 2,
                                    end_fill_type="NOTHING")
    obj = bpy.context.view_layer.objects.active
    obj.name = "Rayon de lumiere"
    obj.data.materials.append(m)
    A.orienter(obj, sommet - pied)
    obj["perso"] = "rayon"
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


# ---------------------------------------------------------------------------
# Tropiques : palmiers, buissons, tortue, paillote, nuages, écume, anémones
# ---------------------------------------------------------------------------
def aligne(direction, haut=(0, 0, 1)):
    """Rotation qui amène l'axe Y local sur 'direction' et l'axe Z local au plus près de 'haut'."""
    y = Vector(direction).normalized()
    z = Vector(haut) - y * Vector(haut).dot(y)
    if z.length < 1e-4:
        z = Vector((1, 0, 0)) - y * y.x
    z.normalize()
    return Matrix((y.cross(z), y, z)).transposed().to_quaternion()


def palmier(lot, pied, hauteur, hasard, penche=None):
    """Palmier : tronc courbé fait d'anneaux, couronne de palmes tombantes et noix de coco."""
    pied = Vector(pied)
    a = hasard.uniform(0, 2 * math.pi) if penche is None else penche
    d = Vector((math.cos(a), math.sin(a), 0))
    courbe = hasard.uniform(0.18, 0.38) * hauteur
    e = hauteur / 10
    m_tronc = [mat("C08A55", 0.6, 0.2), mat("94643A", 0.6, 0.2)]
    n = 10
    points = [pied + d * courbe * (k / n) ** 2 + Vector((0, 0, hauteur * k / n)) for k in range(n + 1)]
    points[0] = points[0] - Vector((0, 0, 0.6))
    for k in range(n):
        r1, r2 = 0.5 * e * (1 - 0.4 * k / n), 0.5 * e * (1 - 0.4 * (k + 1) / n)
        lot.cone(m_tronc[k % 2], points[k], points[k + 1], r1, r2, segments=10)
        lot.sphere(m_tronc[k % 2], points[k + 1], r2 * 1.15, echelle=(1, 1, 0.5), rotation=vers(points[k + 1] - points[k]),
                   segments=10, anneaux=6)
    haut = points[-1]
    lot.sphere(mat("2BAE5E", 0.4, 0.4), haut, 0.55 * e, segments=12, anneaux=6)
    for k in range(3):
        b = 2 * math.pi * k / 3 + hasard.uniform(0, 1)
        lot.sphere(mat("6B4226", 0.45, 0.4), haut + Vector((math.cos(b) * 0.5, math.sin(b) * 0.5, -0.5)) * e, 0.34 * e,
                   segments=12, anneaux=6)
    verts = [mat("3FD67A", 0.4, 0.5), mat("22B35E", 0.4, 0.5)]
    nombre = hasard.randint(7, 9)
    for k in range(nombre):
        b = 2 * math.pi * k / nombre + hasard.uniform(-0.2, 0.2)
        dh = Vector((math.cos(b), math.sin(b), 0))
        longueur = hauteur * hasard.uniform(0.5, 0.62)
        montee = hasard.uniform(0.3, 0.6)
        pts = [haut + dh * longueur * t + Vector((0, 0, longueur * (montee * t - 0.95 * t * t))) for t in (0, 0.25, 0.5, 0.75, 1.0)]
        for j, largeur in enumerate((0.1, 0.14, 0.12, 0.07)):
            a1, b1 = pts[j], pts[j + 1]
            lot.sphere(verts[k % 2], (a1 + b1) / 2, 1.0, echelle=(longueur * largeur, (b1 - a1).length * 0.64, longueur * 0.02),
                       rotation=aligne(b1 - a1), segments=12, anneaux=6)


def buisson(lot, centre, taille, hasard):
    """Touffe de jungle : quelques boules vertes brillantes, parfois des fleurs."""
    c = Vector(centre)
    for _ in range(hasard.randint(3, 5)):
        a, r = hasard.uniform(0, 6.3), taille * hasard.uniform(0, 0.6)
        rr = taille * hasard.uniform(0.5, 0.85)
        lot.sphere(mat(hasard.choice(["2FBF71", "4ED687", "1E9E5A", "7AE36A"]), 0.45, 0.45),
                   c + Vector((math.cos(a) * r, math.sin(a) * r, rr * 0.5)), rr, echelle=(1, 1, 0.85), segments=14, anneaux=8)
    if hasard.random() < 0.4:
        couleur = hasard.choice(["FF6F91", A.JAUNE, A.ORANGE, "FF9AC8"])
        for _ in range(3):
            a, r = hasard.uniform(0, 6.3), taille * hasard.uniform(0.2, 0.6)
            lot.sphere(mat(couleur, 0.35, 0.5), c + Vector((math.cos(a) * r, math.sin(a) * r, taille * 1.05)), taille * 0.16,
                       segments=10, anneaux=6)


def tortue(lot, centre, taille, cap, hasard, tangage=0.0):
    """Tortue de mer cartoon : carapace bombée à écailles claires, grosse tête et quatre nageoires (avant = -Y local)."""
    c = Vector(centre)
    rot = Quaternion((0, 0, 1), cap) @ Quaternion((1, 0, 0), tangage)

    def ici(p):
        return c + rot @ (Vector(p) * taille)

    m_carapace, m_ecaille = mat("2E9E62", 0.35, 0.6), mat("8FE3A0", 0.35, 0.6)
    m_peau, m_ventre = mat("9BE07A", 0.4, 0.4), mat("F7E3A1", 0.4, 0.3)
    lot.sphere(m_carapace, ici((0, 0, 0.05)), taille, echelle=(0.85, 1.05, 0.42), rotation=rot, segments=24, anneaux=12)
    lot.sphere(m_ventre, ici((0, 0, -0.04)), taille, echelle=(0.8, 1.0, 0.2), rotation=rot, segments=20, anneaux=8)
    lot.sphere(m_ecaille, ici((0, 0, 0.4)), taille * 0.3, echelle=(1, 1.1, 0.35), rotation=rot, segments=14, anneaux=6)
    for x, y in ((-0.38, -0.38), (0.38, -0.38), (-0.4, 0.3), (0.4, 0.3), (0, -0.62), (0, 0.62)):
        lot.sphere(m_ecaille, ici((x, y, 0.3)), taille * 0.2, echelle=(1, 1, 0.3), rotation=rot, segments=12, anneaux=6)
    lot.sphere(m_peau, ici((0, -1.12, 0.1)), taille * 0.34, echelle=(1, 1.1, 0.9), rotation=rot, segments=16, anneaux=8)
    for cote in (-1, 1):
        oeil = ici((0.16 * cote, -1.33, 0.24))
        lot.sphere(mat("FFFFFF", 0.2, 0.6), oeil, taille * 0.11, segments=12, anneaux=6)
        lot.sphere(mat("12082E", 0.3, 0.0), oeil + rot @ Vector((0.02 * cote, -0.07, 0.01)) * taille, taille * 0.065, segments=10, anneaux=5)
        lot.sphere(m_peau, ici((0.88 * cote, -0.45, -0.02)), taille, echelle=(0.75, 0.24, 0.06),
                   rotation=rot @ Quaternion((0, 0, 1), 0.55 * cote), segments=14, anneaux=6)
        lot.sphere(m_peau, ici((0.52 * cote, 0.88, -0.03)), taille, echelle=(0.32, 0.2, 0.05),
                   rotation=rot @ Quaternion((0, 0, 1), -0.5 * cote), segments=12, anneaux=6)


def paillote(lot, centre, taille, avant, ponton=0.0):
    """Paillote sur pilotis au-dessus du lagon (centre au niveau de l'eau), toit de paille pointu et ponton vers 'avant'."""
    c = Vector(centre)
    av = Vector((avant[0], avant[1], 0)).normalized()
    m_bois, m_mur = mat("B9773F", 0.6, 0.2), mat("F3D7A0", 0.55, 0.2)
    m_paille, m_frange = mat("E8B65C", 0.75, 0.1), mat("C98E35", 0.75, 0.1)
    plancher = 1.6
    for k in range(6):
        a = 2 * math.pi * k / 6
        p = c + Vector((math.cos(a), math.sin(a), 0)) * taille * 0.75
        lot.cone(m_bois, p - Vector((0, 0, 5)), p + Vector((0, 0, plancher)), 0.2, 0.2, segments=8)
    lot.cone(m_bois, c + Vector((0, 0, plancher - 0.3)), c + Vector((0, 0, plancher)), taille * 0.95, taille * 0.95, segments=24)
    lot.cone(m_mur, c + Vector((0, 0, plancher)), c + Vector((0, 0, plancher + 2.4)), taille * 0.6, taille * 0.6, segments=24)
    toit = plancher + 2.2
    lot.cone(m_frange, c + Vector((0, 0, toit)), c + Vector((0, 0, toit + 0.8)), taille * 1.12, taille * 0.95, segments=24)
    lot.cone(m_paille, c + Vector((0, 0, toit + 0.5)), c + Vector((0, 0, toit + taille * 1.0)), taille * 1.0, taille * 0.06, segments=24)
    lot.sphere(m_bois, c + Vector((0, 0, toit + taille * 1.0)), taille * 0.1, segments=10, anneaux=6)
    # porte et hublots tournés vers le ponton
    porte_et_fenetres(lot, c + Vector((0, 0, plancher)), av, taille * 0.6, 1.7, random.Random(2), fenetres=2)
    if ponton > 0:
        tourne = Quaternion((0, 0, 1), math.atan2(av.y, av.x))
        cote = Vector((-av.y, av.x, 0))
        for k in range(int(ponton / 1.1)):
            p = c + av * (taille * 0.9 + 0.55 + k * 1.1) + Vector((0, 0, plancher - 0.25))
            lot.boite(mat("D49A5A" if k % 2 else "C0874A", 0.6, 0.2), p, (0.95, 2.4, 0.16), rotation=tourne)
            if k % 3 == 0:
                for s in (-1, 1):
                    q = p + cote * s * 1.1
                    lot.cone(m_bois, q - Vector((0, 0, 4.5)), q + Vector((0, 0, 0.5)), 0.13, 0.13, segments=8)


def nuage(lot, centre, taille, hasard):
    """Nuage tout rond, façon pâte à modeler."""
    c = Vector(centre)
    m = mat("FFFFFF", 0.9, 0.0, emission=0.35)
    for _ in range(hasard.randint(5, 8)):
        p = c + Vector((hasard.uniform(-1.6, 1.6), hasard.uniform(-0.6, 0.6), hasard.uniform(0, 0.45))) * taille
        lot.sphere(m, p, taille * hasard.uniform(0.5, 0.9), echelle=(1, 1, 0.72), segments=20, anneaux=10)


def eclaboussure(lot, centre, taille, hasard):
    """Gerbe d'eau quand un coureur sort de l'eau : collerette d'écume et gouttes qui jaillissent."""
    c = Vector(centre)
    m, m2 = mat("FFFFFF", 0.15, 0.6, emission=0.3), mat(A.CYAN_CLAIR, 0.1, 0.8, emission=0.2)
    for k in range(14):
        a = 2 * math.pi * k / 14 + hasard.uniform(-0.1, 0.1)
        lot.sphere(m, c + Vector((math.cos(a), math.sin(a), 0)) * taille * 0.9, taille * hasard.uniform(0.25, 0.38),
                   echelle=(1, 1, 0.45), segments=12, anneaux=6)
    for _ in range(22):
        a, t = hasard.uniform(0, 6.3), hasard.uniform(0.15, 1.0)
        portee = taille * (0.5 + 1.4 * t)
        p = c + Vector((math.cos(a) * portee, math.sin(a) * portee, taille * (3.2 * t - 2.4 * t * t) * hasard.uniform(0.7, 1.2)))
        lot.sphere(hasard.choice((m, m2)), p, taille * 0.14 * (1.1 - 0.5 * t), segments=10, anneaux=5)


def sillage_surface(lot, arriere, recul, longueur, hasard):
    """Trace d'écume en V à la surface derrière un coureur ('recul' = direction vers l'arrière)."""
    d = Vector((recul[0], recul[1], 0)).normalized()
    cote = Vector((-d.y, d.x, 0))
    m = mat("FFFFFF", 0.2, 0.5, emission=0.25)
    base = Vector((arriere[0], arriere[1], 0.02))
    n = 16
    for k in range(n):
        t = k / (n - 1)
        for s in (-1, 1):
            p = base + d * longueur * t + cote * s * (0.5 + 0.22 * longueur * t) + Vector((hasard.uniform(-0.2, 0.2), hasard.uniform(-0.2, 0.2), 0))
            lot.sphere(m, p, 0.32 + 0.3 * (1 - t), echelle=(1, 1, 0.3), segments=10, anneaux=5)
        lot.sphere(m, base + d * longueur * 0.6 * t, 0.5 * (1 - t) + 0.2, echelle=(1, 1, 0.3), segments=10, anneaux=5)


def anemone(lot, centre, taille, couleur, bout, hasard):
    """Anémone aux bouts lumineux (pour les coins sombres)."""
    c = Vector(centre)
    m, m_bout = mat(couleur, 0.4, 0.4), mat(bout, 0.2, 0.2, emission=4.0)
    lot.sphere(m, c, taille * 0.5, echelle=(1, 1, 0.6), segments=14, anneaux=7)
    for k in range(12):
        a = 2 * math.pi * k / 12 + hasard.uniform(-0.15, 0.15)
        base = c + Vector((math.cos(a) * taille * 0.3, math.sin(a) * taille * 0.3, taille * 0.2))
        pointe = base + Vector((math.cos(a) * 0.5, math.sin(a) * 0.5, 1.0)).normalized() * taille * hasard.uniform(0.8, 1.3)
        lot.cone(m, base, pointe, taille * 0.09, taille * 0.05, segments=8)
        lot.sphere(m_bout, pointe, taille * 0.09, segments=8, anneaux=4)


def bouee_anneau(lot, centre, rayon, couleur):
    """Bouée-anneau rayée qui flotte."""
    c = Vector(centre)
    lot.tore(mat(couleur, 0.3, 0.6), c, rayon, rayon * 0.36, segments=(24, 10))
    blanc = mat("FFFFFF", 0.3, 0.6)
    for k in range(4):
        a = math.pi / 2 * k
        p1 = c + Vector((math.cos(a - 0.22), math.sin(a - 0.22), 0)) * rayon
        p2 = c + Vector((math.cos(a + 0.22), math.sin(a + 0.22), 0)) * rayon
        lot.cone(blanc, p1, p2, rayon * 0.375, rayon * 0.375, segments=12)
