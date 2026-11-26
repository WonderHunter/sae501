# Circuit "Récif Bonbon" : visuels de niveau du jeu de course sous-marin (Blender en ligne de commande)
#   blender.exe -b -P niveau.py -- <dossier de sortie> [plan,aerienne,course,village]
# Rend les vues demandées (toutes par défaut) et écrit plan_reperes.json (position des zones sur le plan).
import json
import time
import math
import os
import random
import sys

import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector, kdtree, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atelier as A  # noqa: E402
import decor as D  # noqa: E402
import persos as P  # noqa: E402
import seabob as S  # noqa: E402

LARGEUR = 16.0
# tracé de la piste (points de passage, la courbe passe par chacun)
POINTS = [(0, -46), (30, -50), (58, -40), (72, -16), (64, 8), (42, 16), (24, 28), (26, 50), (8, 66), (-22, 64),
          (-44, 48), (-50, 22), (-66, 4), (-64, -24), (-38, -42)]
# zones le long de la piste (fraction du tour)
ZONES = [(0.0, 0.07, "depart"), (0.07, 0.42, "corail"), (0.42, 0.62, "village"), (0.62, 0.93, "algues"), (0.93, 1.01, "depart")]
PELOTON = 0.5    # où se trouvent les coureurs (fraction du tour)


DEBUT = time.time()


def info(*texte):
    print(f"[{time.time() - DEBUT:6.1f} s]", *texte, flush=True)


def sol(x, y):
    """Hauteur du sable : petites dunes."""
    return 1.1 * noise.noise(Vector((x * 0.025, y * 0.025, 0.5)))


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
        i, t = self._ou(s)
        a = (self.points[(i + 2) % self.n] - self.points[i - 2]).normalized()
        b = (self.points[(i + 3) % self.n] - self.points[(i - 1) % self.n]).normalized()
        return a.lerp(b, t).normalized()

    def normale(self, s):
        t = self.tangente(s)
        return Vector((-t.y, t.x))  # vers la gauche

    def position(self, s, u=0.0, hauteur=0.0):
        """Point 3D à la distance s le long de la piste, décalé de u sur le côté (u > 0 : à gauche)."""
        p = self.centre(s) + self.normale(s) * u
        return Vector((p.x, p.y, sol(p.x, p.y) + hauteur))

    def distance(self, x, y):
        _co, i, d = self.arbre.find((x, y, 0))
        return d, i


# ---------------------------------------------------------------------------
# Ambiance
# ---------------------------------------------------------------------------
def fond_niveau(scene):
    """Fond bleu (sombre en bas, lumineux vers la surface), lumière ambiante et brume d'eau."""
    monde = bpy.data.worlds.new("Fond niveau")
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
    conversion = arbre.nodes.new("ShaderNodeMapRange")
    conversion.inputs["From Min"].default_value, conversion.inputs["From Max"].default_value = -0.2, 0.6
    rampe = A._rampe(arbre, [(0.0, "1B5FA0"), (0.3, "3AA8DA"), (1.0, "A8F0FF")])
    arbre.links.new(coord.outputs["Generated"], xyz.inputs[0])
    arbre.links.new(xyz.outputs["Z"], conversion.inputs["Value"])
    arbre.links.new(conversion.outputs["Result"], rampe.inputs["Fac"])
    arbre.links.new(rampe.outputs["Color"], fond_camera.inputs["Color"])
    fond_lumiere.inputs["Color"].default_value = A.couleur("6FB9E2")
    fond_lumiere.inputs["Strength"].default_value = 1.0
    arbre.links.new(chemin.outputs["Is Camera Ray"], melange.inputs["Fac"])
    arbre.links.new(fond_lumiere.outputs["Background"], melange.inputs[1])
    arbre.links.new(fond_camera.outputs["Background"], melange.inputs[2])
    arbre.links.new(melange.outputs["Shader"], sortie.inputs["Surface"])
    # brume d'eau : un grand cube de volume autour du niveau (un volume dans le "monde" bloquerait toute la lumière)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(3, 8, 60))
    cube = bpy.context.view_layer.objects.active
    cube.name, cube.scale = "Brume", (900, 900, 160)
    cube["perso"] = "brume"
    m = bpy.data.materials.new("Brume")
    try:
        m.use_nodes = True
    except Exception:
        pass
    m.node_tree.nodes.clear()
    sortie_m = m.node_tree.nodes.new("ShaderNodeOutputMaterial")
    brume = m.node_tree.nodes.new("ShaderNodeVolumePrincipled")
    brume.inputs["Color"].default_value = A.couleur("63C9F0")
    brume.inputs["Density"].default_value = 0.01
    brume.inputs["Anisotropy"].default_value = 0.2
    m.node_tree.links.new(brume.outputs["Volume"], sortie_m.inputs["Volume"])
    cube.data.materials.append(m)
    for attribut, valeur in (("volumetric_start", 0.5), ("volumetric_end", 450.0), ("volumetric_tile_size", "8"),
                             ("volumetric_samples", 64), ("volumetric_light_clamp", 4.0)):
        try:
            setattr(scene.eevee, attribut, valeur)
        except Exception:
            pass
    return brume


def soleil(scene):
    donnees = bpy.data.lights.new("Soleil", "SUN")
    donnees.energy = 3.2
    donnees.color = A.couleur("FFF4DA")[:3]
    donnees.angle = math.radians(4)
    obj = bpy.data.objects.new("Soleil", donnees)
    scene.collection.objects.link(obj)
    obj.rotation_euler = (math.radians(28), math.radians(-12), math.radians(35))
    return obj


def sable(taille=720, pas=4.0):
    bm = bmesh.new()
    n = int(taille / pas)
    rangs = []
    for j in range(n + 1):
        y = -taille / 2 + j * pas
        rangs.append([bm.verts.new((-taille / 2 + i * pas, y, sol(-taille / 2 + i * pas, y))) for i in range(n + 1)])
    for j in range(n):
        for i in range(n):
            bm.faces.new((rangs[j][i], rangs[j][i + 1], rangs[j + 1][i + 1], rangs[j + 1][i]))
    donnees = bpy.data.meshes.new("Sable")
    bm.to_mesh(donnees)
    bm.free()
    obj = bpy.data.objects.new("Sable", donnees)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(D.mat_sable())
    for p in obj.data.polygons:
        p.use_smooth = True
    obj["perso"] = "decor"


# ---------------------------------------------------------------------------
# Piste
# ---------------------------------------------------------------------------
def bande(c, nom, us, hauteur, materiaux, motif=None):
    """Bande qui suit la piste entre les décalages 'us' (route, bordures...) ; motif(i) -> indice de matériau."""
    lot = D.Lot(nom, materiaux)
    rangs = [[c.position(i * c.pas, u, hauteur) for u in us] for i in range(c.n)]
    lot.grille(materiaux[0], rangs, ferme=True, motif=(lambda i: materiaux[motif(i)]) if motif else None)
    return lot.fin()


def piste(c):
    W = c.largeur
    bande(c, "Route", [-W / 2, -W / 4, 0, W / 4, W / 2], 0.14, [D.mat("2B2163", 0.55, 0.15)])
    bords = [D.mat("FF6F91", 0.35, 0.4), D.mat("FFF3F8", 0.35, 0.4)]
    for cote in (-1, 1):
        bande(c, "Bordure", sorted([cote * W / 2, cote * (W / 2 + 1.5)]), 0.22, bords, motif=lambda i: int(i * c.pas / 2.5) % 2)
    # pointillés au milieu
    lignes = D.Lot("Lignes", [D.mat("FFFFFF", 0.4, 0.2)])
    for i in range(0, c.n, 6):
        s = i * c.pas
        lignes.face(lignes.materiaux[0], [c.position(s, -0.2, 0.17), c.position(s + 3, -0.2, 0.17), c.position(s + 3, 0.2, 0.17),
                                          c.position(s, 0.2, 0.17)])
    lignes.fin()
    # bouées gonflables tout le long
    bouees = D.Lot("Bouees", [])
    couleurs = [D.mat(A.JAUNE, 0.25, 0.7), D.mat(A.VIOLET, 0.25, 0.7)]
    for k, i in enumerate(range(0, c.n, 3)):
        for cote in (-1, 1):
            p = c.position(i * c.pas, cote * (W / 2 + 2.4), 0.5)
            bouees.sphere(couleurs[k % 2], p, 0.62, segments=16, anneaux=8)
            bouees.tore(D.mat("FFFFFF", 0.3, 0.5), p, 0.6, 0.12, segments=(16, 4))
    bouees.fin()


def depart(c):
    """Ligne de départ en damier et grande arche gonflable avec le nom du circuit."""
    W = c.largeur
    t, n = c.tangente(0), c.normale(0)
    damier = D.Lot("Ligne de depart", [D.mat_damier("FFFFFF", "1A0B4C", 1.0)])
    damier.face(damier.materiaux[0], [c.position(-1.5, -W / 2, 0.19), c.position(1.5, -W / 2, 0.19), c.position(1.5, W / 2, 0.19),
                                      c.position(-1.5, W / 2, 0.19)])
    damier.fin(lisse=False)
    rayon = W / 2 + 2.8
    bandes = [(k / 14, A.JAUNE if k % 2 == 0 else A.VIOLET) for k in range(14)]
    m_arche = A.degrade("Arche", "X", bandes, rugosite=0.3, vernis=0.6, constant=True, plage=(-rayon - 1.2, rayon + 1.2))
    centre = c.position(0, 0, -0.4)
    arche = A.arc("Arche", m_arche, centre, (t.x, t.y, 0), rayon, 1.15, moitie="haut")
    arche["perso"] = "decor"
    sommet = centre + Vector((0, 0, rayon + 1.3))
    angle = math.atan2(n.y, n.x)
    panneau = D.Lot("Panneau", [D.mat(A.VIOLET_FONCE, 0.4, 0.4)])
    from mathutils import Quaternion
    tourne = Quaternion((0, 0, 1), angle)
    panneau.boite(panneau.materiaux[0], sommet, (15.0, 0.8, 3.0), rotation=tourne)
    for dz in (-1.75, 1.75):
        panneau.boite(D.mat_damier("FFFFFF", "1A0B4C", 0.5), sommet + Vector((0, 0, dz)), (15.0, 0.85, 0.5), rotation=tourne)
    panneau.fin(lisse=False)
    for sens in (-1, 1):  # le nom des deux côtés du panneau
        face = Vector((t.x, t.y, 0)) * sens
        texte = A.etiquette("RÉCIF BONBON", sommet + face * 0.45 - Vector((0, 0, 0.75)), taille=1.7, hexa=A.JAUNE)
        texte.rotation_euler = (math.radians(90), 0, math.atan2(face.y, face.x) + math.pi / 2)


def anneaux_turbo(c, positions):
    lot = D.Lot("Anneaux turbo", [])
    m_anneau, m_blanc = D.mat(A.CYAN, 0.2, 0.6, emission=3.0), D.mat("FFFFFF", 0.2, 0.6, emission=1.5)
    for s in positions:
        t = c.tangente(s)
        p = c.position(s, 0, 5.0)
        lot.tore(m_anneau, p, 4.4, 0.5, direction=(t.x, t.y, 0), segments=(48, 10))
        lot.tore(m_blanc, p, 3.75, 0.14, direction=(t.x, t.y, 0), segments=(48, 6))
    lot.fin()


def fleches_turbo(c, positions):
    """Chevrons lumineux au sol : zone d'accélération."""
    lot = D.Lot("Fleches turbo", [D.mat("FFC400", 0.3, 0.2, emission=2.5)])
    forme = [(-1.6, 2.0), (-0.1, 0.0), (-1.6, -2.0), (-0.6, -2.0), (0.9, 0.0), (-0.6, 2.0)]
    for s0 in positions:
        for k in range(3):
            s = s0 + k * 2.8
            lot.face(lot.materiaux[0], [c.position(s + a, b, 0.18) for a, b in forme])
    lot.fin(lisse=False)


def perles(c, lignes):
    lot = D.Lot("Perles", [A.nacre("Perle niveau", "FBFBFF", "FFE3F3", "D8F1FF", rugosite=0.1)])
    for s0, u in lignes:
        for k in range(5):
            lot.sphere(lot.materiaux[0], c.position(s0 + k * 2.6, u, 1.8), 0.55, segments=20, anneaux=10)
    lot.fin()


# ---------------------------------------------------------------------------
# Décor autour de la piste
# ---------------------------------------------------------------------------
def decorer(c, hasard, reserves=()):
    W, L = c.largeur, c.longueur
    occupes = list(reserves)  # endroits à garder libres (caméras)

    def libre(x, y, r, marge=1.0):
        d, _i = c.distance(x, y)
        if d < W / 2 + 3.6 + r:
            return False
        return all((x - ox) ** 2 + (y - oy) ** 2 >= (r + orr + marge) ** 2 for ox, oy, orr in occupes)

    def zone(x, y):
        f = c.distance(x, y)[1] / c.n
        return next((nom for debut, fin, nom in ZONES if debut <= f < fin), "corail")

    def pres(x, y, r):
        """Premier endroit libre en spirale autour de (x, y)."""
        for k in range(400):
            a, d = k * 0.7, k * 0.35
            px, py = x + math.cos(a) * d, y + math.sin(a) * d
            if libre(px, py, r):
                return px, py
        return x, y

    def ici(x, y):
        return Vector((x, y, sol(x, y)))

    reperes = {}
    # --- grands repères -------------------------------------------------------
    grand = D.Lot("Canard geant", [])
    x, y = pres(4, 6, 9)
    D.canard_geant(grand, ici(x, y) - Vector((0, 0, 1.5)), 6.5, cap=math.radians(-120), inclinaison=0.22)
    occupes.append((x, y, 9))
    reperes["canard"] = (x, y, 10)
    grand.fin()

    village = D.Lot("Village", [])
    for nom, f, u, taille in (("conque", 0.45, 15, 4.2), ("oursin", 0.5, 14, 4.0), ("phare", 0.565, 17, 2.6), ("oursin2", 0.41, -15, 3.2)):
        p = c.position(f * L, u)
        x, y = pres(p.x, p.y, taille * 1.4)
        vers_piste = (c.centre(f * L) - Vector((x, y))).normalized()
        if nom == "conque":
            D.maison_conque(village, ici(x, y), taille, vers_piste, hasard)
        elif nom.startswith("oursin"):
            D.maison_oursin(village, ici(x, y), taille, vers_piste, hasard)
        else:
            D.phare_bouteille(village, ici(x, y), taille, vers_piste)
        occupes.append((x, y, taille * 1.4))
        reperes[nom] = (x, y, taille * 3)
    village.fin()

    # --- coraux, algues, rochers ---------------------------------------------------
    cerveaux = [D.mat_cerveau("FF9AC8", "E0457A"), D.mat_cerveau("FFB38A", "E86A3A"), D.mat_cerveau("C9A6FF", "6B35C8")]
    coraux = D.Lot("Coraux", [])
    algues = D.Lot("Algues", [])
    rochers = D.Lot("Rochers", [])
    m_tige = A.degrade("Algue", "Z", [(0.0, "0E8C6A"), (0.55, "1FC79A"), (1.0, "7BF5C8")], rugosite=0.45, vernis=0.3, plage=(-2, 18))
    m_feuille = D.mat("3EE0A8", 0.45, 0.3)
    poids = {
        "depart": {"cerveau": 3, "branchu": 3, "tubes": 3, "eventail": 2, "algue": 0.6, "rocher": 1, "table": 1.5},
        "corail": {"cerveau": 4, "branchu": 5, "tubes": 3, "eventail": 3, "algue": 0.3, "rocher": 2, "table": 2.5},
        "village": {"cerveau": 2, "branchu": 2, "tubes": 3, "eventail": 2, "algue": 1.2, "rocher": 1, "table": 1},
        "algues": {"cerveau": 1, "branchu": 1, "tubes": 1, "eventail": 1, "algue": 14, "rocher": 3, "table": 1},
    }
    places = 0
    for _ in range(9000):
        x, y = hasard.uniform(-125, 135), hasard.uniform(-115, 130)
        d, _i = c.distance(x, y)
        if hasard.random() > math.exp(-max(0.0, d - W / 2 - 4) / 26):
            continue
        z = zone(x, y)
        sorte = hasard.choices(list(poids[z]), weights=list(poids[z].values()))[0]
        if sorte == "cerveau":
            r = hasard.uniform(1.6, 4.2)
        elif sorte == "branchu":
            r = hasard.uniform(2.5, 4.5)
        elif sorte == "tubes":
            r = hasard.uniform(1.3, 2.4)
        elif sorte == "eventail":
            r = hasard.uniform(1.6, 3.2)
        elif sorte == "algue":
            r = 0.8
        elif sorte == "rocher":
            r = hasard.uniform(1.2, 4.5)
        else:
            r = hasard.uniform(4.5, 8.5)
        if not libre(x, y, r, marge=0.6 if sorte == "algue" else 1.2):
            continue
        p = ici(x, y)
        if sorte == "cerveau":
            D.corail_cerveau(coraux, cerveaux, p, r, hasard)
        elif sorte == "branchu":
            D.corail_branchu(coraux, p, r * 2.2, hasard.choice(D.CORAUX), hasard)
        elif sorte == "tubes":
            D.corail_tubes(coraux, p, r, hasard.choice([A.JAUNE, A.ORANGE, "FF6F91", "B98CFF"]), hasard)
        elif sorte == "eventail":
            D.eventail(coraux, p, r, hasard.choice(["FF5A5A", "FF6F91", A.VIOLET, A.ORANGE]), hasard)
        elif sorte == "algue":
            D.algue(algues, p, hasard.uniform(7, 17), hasard, m_tige, m_feuille)
        elif sorte == "rocher":
            D.rocher(rochers, p, r, hasard.choice(["5B5AA0", "7470C2", "4A3F8C"]), hasard)
        else:
            D.corail_table(coraux, p, r, hasard.choice([A.CYAN, "1FC7B0", A.VIOLET, "FF6F91"]),
                           hasard.choice(["C5FAFE", "FFE500", "FFB3D1"]), hasard)
        occupes.append((x, y, r))
        places += 1
    info("decor places", places)

    # étoiles de mer et petits coquillages sur le sable
    for _ in range(260):
        x, y = hasard.uniform(-90, 100), hasard.uniform(-80, 100)
        if c.distance(x, y)[0] < W / 2 + 3.4:
            continue
        D.etoile(rochers, (x, y), hasard.uniform(0.4, 0.8), hasard.choice([A.ORANGE, "FF6F91", A.JAUNE, "FF5A5A"]), hasard.uniform(0, 6.3),
                 sol(x, y) + 0.08)
    # grandes formations au loin (on les devine dans la brume)
    for k in range(34):
        a = 2 * math.pi * k / 34 + hasard.uniform(-0.05, 0.05)
        r = hasard.uniform(150, 210)
        x, y = 3 + math.cos(a) * r, 8 + math.sin(a) * r
        if k % 3 == 0:
            D.corail_table(coraux, ici(x, y), hasard.uniform(14, 24), hasard.choice([A.CYAN, A.VIOLET, "1FC7B0"]), "C5FAFE", hasard)
        else:
            D.rocher(rochers, ici(x, y), hasard.uniform(18, 34), hasard.choice(["4B3F99", "5B4FAF", "3E3A8C"]), hasard)
    coraux.fin()
    algues.fin()
    rochers.fin()

    # bulles, poissons
    vie = D.Lot("Vie", [])
    m_bulle = D.mat(A.CYAN_CLAIR, 0.05, 1.0, alpha=0.3)
    for _ in range(14):
        for _essai in range(50):
            x, y = hasard.uniform(-80, 90), hasard.uniform(-70, 90)
            if libre(x, y, 0.6) and c.distance(x, y)[0] < 30:
                break
        D.colonne_de_bulles(vie, ici(x, y), hasard.uniform(14, 26), hasard, m_bulle)
    for k in range(9):
        s = hasard.uniform(0, L)
        t = c.tangente(s)
        p = c.position(s, hasard.choice([-1, 1]) * hasard.uniform(14, 26), hasard.uniform(7, 14))
        direction = Vector((t.x, t.y, 0)) * hasard.choice([-1, 1]) + Vector((hasard.uniform(-0.4, 0.4), hasard.uniform(-0.4, 0.4), 0))
        D.banc_de_poissons(vie, p, direction, hasard.randint(8, 14), [A.JAUNE, A.CYAN, "FF6F91", A.ORANGE, "B98CFF"][k % 5], hasard,
                           taille=hasard.uniform(0.7, 1.1))
    vie.fin()

    # rayons de lumière depuis la surface
    m_rayon = D.mat_rayon()
    for _ in range(12):
        x, y = hasard.uniform(-70, 80), hasard.uniform(-60, 80)
        D.rayon_de_lumiere(m_rayon, (x + 14, y + 9, 70), (x, y, sol(x, y) - 0.5), hasard.uniform(2.5, 5.0))
    return reperes


# ---------------------------------------------------------------------------
# Coureurs
# ---------------------------------------------------------------------------
PLACEMENT = [("poisson-globe", 0.0, 1.8, 4), ("poisson-clown", 7.5, -3.6, -6), ("pieuvre", 13.0, 4.0, 5),
             ("crabe", 19.0, -1.2, -3), ("blobfish", 25.0, 4.4, 6), ("huitre", 30.5, -4.2, -5)]


def coureurs(c, s0):
    for nom, ds, u, roulis in PLACEMENT:
        A.debut(nom)
        sb = S.Seabob(S.PLACES[nom], *S.COULEURS[nom])
        sb.construire()
        P.CONSTRUCTEURS[nom](seabob=sb)
        s = s0 + ds
        t = c.tangente(s)
        groupe = A.regrouper(bpy.context.scene, nom, c.position(s, u, 0.14 + 1.0 + 0.31 - S.PLACES[nom][2]))
        groupe.rotation_euler = (0, math.radians(roulis), math.atan2(t.y, t.x) + math.pi / 2)


# ---------------------------------------------------------------------------
# Vues
# ---------------------------------------------------------------------------
# Survol au drone pour la vidéo de lancement (vue "survol") : 4 points de Bézier pour la caméra, 2 cibles du regard
SURVOL = {
    "images": 68,
    "points": [(-150, -140, 115), (-40, -185, 95), (85, -150, 75), (120, -75, 52)],
    "cibles": [(3, 14, -6), (8, 18, -2)],
}


def viser(cam, position, cible):
    cam.location = position
    cam.rotation_euler = (Vector(cible) - Vector(position)).to_track_quat("-Z", "Y").to_euler()


def cacher(scene, etiquettes, cache=True):
    for obj in scene.objects:
        if obj.get("perso") in etiquettes or obj.name.startswith(tuple(etiquettes)):
            obj.hide_render = cache


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    dossier = args[0]
    vues = args[1].split(",") if len(args) > 1 else ["plan", "aerienne", "course", "village"]
    os.makedirs(dossier, exist_ok=True)
    hasard = random.Random(2024)

    c = Circuit(POINTS)
    print(f"CIRCUIT longueur {c.longueur:.0f} m")
    for k, p in enumerate(POINTS):
        print(f"REPERE {k} {p} -> {c.distance(*p)[1] / c.n:.3f}")
    scene = A.nouvelle_scene()
    D.vider_cache()
    brume = fond_niveau(scene)
    soleil(scene)
    sable()
    info("sable")
    piste(c)
    depart(c)
    info("piste")
    L = c.longueur
    s0 = PELOTON * L
    anneaux_turbo(c, [s0 + 24, s0 + 36, s0 + 48])
    fleches_turbo(c, [s0 + 6, 0.18 * L, 0.8 * L])
    perles(c, [(0.1 * L, 3.5), (0.27 * L, -4.0), (s0 + 14, 0.0), (0.72 * L, 4.0), (0.86 * L, -3.0)])
    camera_village = c.position(s0 + 40, -(LARGEUR / 2 + 6), 3.0)
    reperes = decorer(c, hasard, reserves=[(camera_village.x, camera_village.y, 7.0)])
    info("decor")
    coureurs(c, s0)
    info("coureurs")
    A.reglages(scene, 1920, 1080)

    donnees = bpy.data.cameras.new("Camera")
    cam = bpy.data.objects.new("Camera", donnees)
    scene.collection.objects.link(cam)
    scene.camera = cam
    centre = Vector((3, 8, 0))

    if "survol" in vues:
        # survol au drone (vidéo de lancement) : caméra animée sur SURVOL images, rien n'est rendu ici
        brume.inputs["Density"].default_value = 0.0035
        donnees.type, donnees.lens = "PERSP", 28
        A.survol(scene, cam, SURVOL["points"], SURVOL["cibles"], SURVOL["images"])
        return scene

    if "aerienne" in vues:
        brume.inputs["Density"].default_value = 0.0035
        donnees.type, donnees.lens = "PERSP", 30
        viser(cam, centre + Vector((0.42, -0.62, 0.66)).normalized() * 182, centre + Vector((0, 8, -6)))
        A.rendre(scene, os.path.join(dossier, "vue_aerienne.png"))

    if "course" in vues:
        brume.inputs["Density"].default_value = 0.012
        donnees.type, donnees.lens = "PERSP", 30
        viser(cam, c.position(s0 - 9.0, 1.8, 4.4), c.position(s0 + 11, 1.2, 2.2))
        A.rendre(scene, os.path.join(dossier, "vue_course.png"))

    if "village" in vues:
        brume.inputs["Density"].default_value = 0.012
        donnees.type, donnees.lens = "PERSP", 26
        viser(cam, camera_village, c.position(s0 + 15, 0.5, 2.4))
        A.rendre(scene, os.path.join(dossier, "vue_village.png"))

    if "plan" in vues:
        brume.inputs["Density"].default_value = 0.0
        cacher(scene, ["rayon", "Vie", "brume"])
        donnees.type, donnees.ortho_scale = "ORTHO", 250
        viser(cam, centre + Vector((0, 0, 250)), centre)
        cam.rotation_euler = (0, 0, 0)
        A.rendre(scene, os.path.join(dossier, "plan.png"))
        bpy.context.view_layer.update()

        def pixel(x, y, z=0.0):
            v = world_to_camera_view(scene, cam, Vector((x, y, z)))
            return [round(v.x * 1920), round((1 - v.y) * 1080)]

        points = {nom: pixel(x, y) for nom, (x, y, _r) in reperes.items()}
        points["depart"] = pixel(*c.position(0)[:2])
        points["anneaux"] = pixel(*c.position(s0 + 36)[:2])
        points["coraux"] = pixel(*c.position(0.24 * L, -(LARGEUR / 2 + 12))[:2])
        points["algues"] = pixel(*c.position(0.78 * L, LARGEUR / 2 + 12)[:2])
        points["peloton"] = pixel(*c.position(s0 + 12)[:2])
        piste_px = [pixel(p.x, p.y) for p in c.points[::4]]
        with open(os.path.join(dossier, "plan_reperes.json"), "w", encoding="utf-8") as f:
            json.dump({"reperes": points, "piste": piste_px, "longueur": round(L)}, f)
        cacher(scene, ["rayon", "Vie"], cache=False)


main()
