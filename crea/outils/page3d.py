# Persos de la page « Personnages 3D » (three.js) -> FBX du jeu, avec LEURS animations.
#   blender -b -P outils/page3d.py -- <perso> <dossier Modeles du projet Unity> [chemin du .glb]
#
# Le .glb vient du bouton « Télécharger GLB » de la page (choisir le perso, puis le bouton) : la page l'enregistre dans
# un .zip (par ex. poisson_globe.zip). Par défaut le script cherche le .glb ou le .zip dans crea/persos/<perso>/.
#
# Ce que fait le script :
#   1. importe le .glb : les pièces du perso, leurs pivots (groupes three.js) et les 4 animations de la page ;
#   2. le met à l'échelle et à la place des anciens persos (centre du corps à l'origine, avant = -Y), sur son seabob ;
#   3. cuit les couleurs dans les sommets (textures de la page comprises), retire les pièces transparentes, allège ;
#   4. un os par pivot animé, renommé comme l'attendent Unity et Gelee (Centre, Corps, Queue, Nageoire_G, Oeil_G...) ;
#   5. recopie chaque animation de la page image par image sur ces os (30 images/s) ;
#   6. exporte <Modeles>/Coureurs/<perso>.fbx (un seul maillage, un seul matériau, squelette + Rouler / Capacite / Ulti / Touche).
#
# Les persos de la page ne tiennent pas les poignées du seabob : leurs animations sont gardées telles quelles.
import json
import math
import os
import struct
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import animer as AN  # noqa: E402  (squelette, poids, export, os du seabob)
import atelier as A  # noqa: E402
import export_unity as E  # noqa: E402
import seabob as S  # noqa: E402

CREA = os.path.dirname(ICI)
FPS = AN.FPS
CLIPS = ["Rouler", "Capacite", "Ulti", "Touche"]
BOUCLE = {"Rouler"}
CIBLE_SEABOB = 1200   # triangles visés pour le seabob (le perso : 'cible' dans CONFIG ; perso + seabob ~ 7 000)
MINIMUM_PIECE = 160   # une pièce allégée garde au moins ce nombre de triangles (les yeux restent ronds)
ANGLE_LISSAGE = 40   # degrés : après allègement, ombrage lisse sauf sur les arêtes plus vives que ça
CACHE_DIRECTIONS = 150   # faces cachées : directions de vue testées tout autour du perso
CACHE_PAS = 2            # faces cachées : une image sur 2 de chaque clip (plus la dernière)

# Réglages par perso. Coordonnées de la page (three.js : y vers le haut, avant = +z).
#   racine  : nom du nœud racine du perso dans la page
#   centre  : centre du corps dans la page ; rayon : son rayon -> mis à l'échelle de l'ancien perso (rayon_jeu)
#   place   : où va ce centre dans le repère du jeu (Blender : z vers le haut, avant = -Y), comme l'ancien perso
#   os      : pivots de la page -> noms d'os du jeu (Unity / Gelee les cherchent par leur nom) ; les autres gardent leur nom
#   exclure : pièces retirées (projectiles et effets que Unity fait lui-même)
#   repos   : (clip, instant) où le perso est au repos : c'est la pose de référence du squelette
#   cible   : triangles visés pour le perso ; minimums : pièces qui gardent au moins ce nombre de triangles
#   membres : débuts de noms d'os (du jeu) dont l'os doit suivre l'axe du membre (chaînes que Gelee fait ballotter)
#   unity   : durées de Capacite / Ulti attendues par le script Unity du perso (à changer ensemble)
CONFIG = {
    "poisson-globe": dict(
        racine="poisson_globe", centre=(0, 0.5, 0), rayon=0.42, rayon_jeu=1.0,
        os={"poisson_globe": "Racine", "deplacement": "Centre", "gonflable": "Corps", "bouche_rig": "Bouche", "queue": "Queue",
            "nageoire_G": "Nageoire_G", "nageoire_D": "Nageoire_D", "oeil_G": "Oeil_G", "oeil_D": "Oeil_D",
            "oeil_G_globe": "Pupille_G", "oeil_D_globe": "Pupille_D", "lunette_G": "Lunette_G", "lunette_D": "Lunette_D"},
        exclure=("piquant_tire_", "bouclier"), repos=("Touche", 0.0), membres=("Queue",),
        cible=6000, unity={"Capacite": 3.0, "Ulti": 1.8},
        # la version jeu de la page fait des épines et des nageoires légères : allégées, elles s'ouvraient (pics creux,
        # nageoires transparentes), on les garde entières
        minimums={n: 10 ** 6 for n in ("epines", "nageoire_G_geo", "nageoire_D_geo", "queue_haut", "queue_bas")}),
    "blobfish": dict(
        racine="blobfish", centre=(0, 0.34, 0), rayon=0.5, rayon_jeu=1.05, place=(0, 0.05, -0.5),
        os={"blobfish": "Racine", "deplacement": "Centre", "corps": "Corps", "nez_rig": "Nez", "levres_rig": "Levres",
            "bouche": "Bouche", "queue": "Queue", "nageoire_G": "Nageoire_G", "nageoire_D": "Nageoire_D",
            "oeil_G": "Oeil_G", "oeil_D": "Oeil_D", "oeil_G_globe": "Pupille_G", "oeil_D_globe": "Pupille_D",
            "oeil_G_paupiere": "Paupiere_G", "oeil_D_paupiere": "Paupiere_D", "bandeau_rig": "Bandeau"},
        exclure=(), repos=("Touche", 0.0), membres=("Queue",),
        cible=6000, minimums={}, unity={"Capacite": 3.5, "Ulti": 2.0}),
    "huitre": dict(
        racine="huitre", centre=(0, 0.21, 0), rayon=0.5, rayon_jeu=1.2, place=(0, 0, -1.0),
        os={"huitre": "Racine", "deplacement": "Centre", "corps": "Corps", "coquille_haut": "Couvercle",
            "langue_rig": "Langue_1", "perle": "Perle", "oeil_G": "Oeil_G", "oeil_D": "Oeil_D",
            "oeil_G_globe": "Pupille_G", "oeil_D_globe": "Pupille_D", "oeil_G_paupiere": "Paupiere_G", "oeil_D_paupiere": "Paupiere_D",
            "sourcil_G": "Sourcil_G", "sourcil_D": "Sourcil_D"},
        exclure=("perle_tiree_",), repos=("Touche", 0.0),
        cible=6000, minimums={"perle": 300}, unity={"Capacite": 3.5, "Ulti": 1.9}),
    # Les bras du crabe sont des tubes mous à 4 os (bras_D_os_0..3) : pas de noms Bras_D / AvantBras_D, sinon Gelee y met
    # ses ressorts par-dessus l'animation de la page. Pince_D (le poignet) sert au boomerang de Unity.
    "crabe": dict(
        racine="crabe", centre=(0, 0.42, 0), rayon=0.48, rayon_jeu=1.2, place=(0, 0, -0.55),
        os={"crabe": "Racine", "deplacement": "Centre", "corps": "Corps", "bouche_rig": "Bouche", "yeux_rig": "Yeux",
            "oeil_G": "Oeil_G", "oeil_D": "Oeil_D", "oeil_G_globe": "Pupille_G", "oeil_D_globe": "Pupille_D", "lunettes": "Lunettes",
            "pince_D": "Epaule_D", "poignet_D": "Pince_D", "pince_D_doigt_mobile": "Doigt_D",
            "pince_G": "Epaule_G", "poignet_G": "Pince_G", "pince_G_doigt_mobile": "Doigt_G",
            **{f"bras_{c}_os_{k}": f"Bras{c}_{k}" for c in "GD" for k in range(4)},
            **{f"patte_{c}{i + 1}": f"Patte{i}_{c}_haut" for c in "GD" for i in range(3)},
            **{f"genou_{c}{i + 1}": f"Patte{i}_{c}_bas" for c in "GD" for i in range(3)}},
        exclure=("pince_lancee",), repos=("Touche", 0.0), membres=("Patte", "Bras"),
        projectile=("pince_lancee", "pince"),   # la pince du boomerang de Unity : celle de la page
        cible=7000, minimums={}, unity={"Capacite": 1.6, "Ulti": 2.8}),
    # 8 tentacules molles à 9 os (tentacule_<n>_os_<k>), avec leurs ventouses sur les mêmes os. Pas de noms
    # Tentacule<i>_<k> : Gelee y mettrait ses ressorts (et ses frappes) par-dessus l'animation de la page.
    # L'encre de l'ulti est retirée (Unity fait son nuage), la transparence de l'ulti aussi (Unity a son shader fantôme).
    "pieuvre": dict(
        # le .glb est la « version jeu » de la page : les tentacules montent à la base (+0,7 et +0,2 rad sur les 2 premiers
        # os) puis retombent en arc (-0,35 rad sur chacun des 7 autres), sauf celle qui fait coucou ; la 2e et la 7e sont
        # tournées de 22,5° vers l'avant (sinon la 7e passait dans la poignée gauche). Avec 20 cm de plus que l'ancienne
        # pieuvre, au repos, elles restent à 20 cm au moins de la coque, de la selle, des ailerons, des poignées et de
        # l'arrière, et leurs bouts pendent de chaque côté à hauteur du bas de la coque
        racine="pieuvre", centre=(0, 0.8, 0), rayon=0.36, rayon_jeu=0.95, place=(0, 0.12, 0.5),
        os={"pieuvre": "Racine", "deplacement": "Centre", "corps": "Corps", "bonnet_rig": "Bonnet", "bouche_rig": "Bouche",
            "oeil_G": "Oeil_G", "oeil_D": "Oeil_D", "oeil_G_globe": "Pupille_G", "oeil_D_globe": "Pupille_D",
            **{f"tentacule_{n}": f"Tentacule{n}" for n in range(1, 9)},
            **{f"tentacule_{n}_os_{k}": f"Tentacule{n}_os{k}" for n in range(1, 9) for k in range(9)}},
        exclure=("encre",), repos=("Touche", 0.0), membres=("Tentacule",),
        cible=9000, minimums={}, unity={"Capacite": 2.6, "Ulti": 5.6}),
    # Le .glb est la « version jeu » de la page : la flexion du corps (2 morph targets dans la page) y passe par une chaîne
    # d'os le long de l'arrière (flex_os_0 fixe, flex_os_1..5), qui porte la queue et la nageoire anale. Le jet d'eau et
    # les gouttes sont retirés (Unity fait son jet). Échelle : la hauteur de l'ancien poisson-clown.
    "poisson-clown": dict(
        racine="poisson_clown", centre=(0, 0.5, 0), rayon=0.36, rayon_jeu=0.92, place=(0, 0.05, 0),
        os={"poisson_clown": "Racine", "deplacement": "Centre", "corps": "Corps", "bouche_rig": "Bouche", "queue": "Queue",
            "oeil_G": "Oeil_G", "oeil_D": "Oeil_D", "oeil_G_globe": "Pupille_G", "oeil_D_globe": "Pupille_D",
            "nageoire_dorsale": "Dorsale", "nageoire_anale": "Anale",
            "nageoire_pectorale_G": "Pectorale_G", "nageoire_pectorale_D": "Pectorale_D",
            "nageoire_pelvienne_G": "Pelvienne_G", "nageoire_pelvienne_D": "Pelvienne_D",
            **{f"flex_os_{k}": f"Flex_{k}" for k in range(6)}},
        # la queue pointe vers l'arrière (membres) : Gelee la fait battre de gauche à droite autour de son attache ;
        # les nageoires sont fines (deux grandes faces plates très proches) : l'allègement les perçait (il retirait d'abord
        # leurs faces plates, on voyait au travers). La version jeu de la page les fait déjà légères : on n'y touche pas.
        exclure=("jet_eau", "gouttes"), repos=("Touche", 0.0), membres=("Queue",),
        cible=7000, unity={"Capacite": 1.5, "Ulti": 2.2},
        minimums={n: 10 ** 6 for n in ("queue_geo", "nageoire_dorsale_geo", "nageoire_anale_geo", "nageoire_pectorale_G_geo",
                                       "nageoire_pectorale_D_geo", "nageoire_pelvienne_G_geo", "nageoire_pelvienne_D_geo")}),
}


# ---------------------------------------------------------------------------
# Lecture du .glb : la pose de repos de chaque nœud (celle de la page, pas une image d'animation)
# ---------------------------------------------------------------------------
def poses_repos(chemin):
    """nom de nœud -> matrix_basis Blender (axes convertis comme l'importeur glTF : (x, y, z) -> (x, -z, y))."""
    with open(chemin, "rb") as f:
        f.read(12)
        longueur, _type = struct.unpack("<II", f.read(8))
        doc = json.loads(f.read(longueur).decode("utf-8"))
    res = {}
    for n in doc.get("nodes", []):
        if "name" not in n:
            continue
        if "matrix" in n:
            m = Matrix([n["matrix"][i::4] for i in range(4)])
            t, q, s = m.decompose()
            t, q, s = (t.x, t.y, t.z), (q.x, q.y, q.z, q.w), (s.x, s.y, s.z)
        else:
            t, q, s = n.get("translation", (0, 0, 0)), n.get("rotation", (0, 0, 0, 1)), n.get("scale", (1, 1, 1))
        loc = Vector((t[0], -t[2], t[1]))
        rot = Quaternion((q[3], q[0], -q[2], q[1]))
        sca = Vector((s[0], s[2], s[1]))
        res[n["name"]] = Matrix.LocRotScale(loc, rot, sca)
    return res


def depuis_zip(chemin):
    """La page enregistre le .glb dans un .zip (c'est le seul format qu'elle peut proposer) : on le sort à côté."""
    import zipfile
    with zipfile.ZipFile(chemin) as z:
        nom_glb = next((n for n in z.namelist() if n.lower().endswith(".glb")), None)
        if nom_glb is None:
            raise SystemExit(f"Pas de .glb dans {chemin}")
        sortie = os.path.join(os.path.dirname(chemin), os.path.basename(nom_glb))
        with z.open(nom_glb) as src, open(sortie, "wb") as dst:
            dst.write(src.read())
    return sortie


def trouver_glb(nom, cfg):
    """Le plus récent des .glb et .zip du perso : un .zip qu'on vient de télécharger passe avant le .glb sorti d'un
    ancien .zip (sinon on reconvertissait l'ancien modèle sans le voir)."""
    dossier = os.path.join(CREA, "persos", nom)
    noms = [f"{nom}.glb", f"{cfg['racine']}.glb", f"{nom}_page3d.glb", f"{cfg['racine']}.zip", f"{nom}.zip"]
    trouves = [os.path.join(dossier, f) for f in dict.fromkeys(noms) if os.path.exists(os.path.join(dossier, f))]
    if not trouves:
        raise SystemExit(f"Pas de .glb (ni de .zip) pour {nom} dans {dossier} : le télécharger depuis la page Personnages 3D")
    choisi = max(trouves, key=os.path.getmtime)
    print(f"MODELE DE LA PAGE : {os.path.basename(choisi)}", flush=True)
    return depuis_zip(choisi) if choisi.endswith(".zip") else choisi


# ---------------------------------------------------------------------------
# Animations importées : quelle action (et quel emplacement) joue quel clip, pour chaque objet
# ---------------------------------------------------------------------------
def clip_de(*noms):
    for c in CLIPS:
        for n in noms:
            if n and (n == c or n.startswith(c + "_") or n.startswith(c + ".") or n.startswith(c + "|")):
                return c
    return None


def table_animations(objets):
    table = {}
    for o in objets:
        ad = o.animation_data
        if ad is None:
            continue
        d = {}
        for piste in ad.nla_tracks:
            for bande in piste.strips:
                if bande.action is not None:
                    c = clip_de(piste.name, bande.name, bande.action.name)
                    if c:
                        d[c] = (bande.action, getattr(bande, "action_slot", None))
        if ad.action is not None:
            c = clip_de(ad.action.name)
            if c and c not in d:
                d[c] = (ad.action, getattr(ad, "action_slot", None))
        if d:
            table[o.name] = d
    return table


def remettre(pb):
    pb.location = (0, 0, 0)
    pb.rotation_quaternion = (1, 0, 0, 0)
    pb.rotation_euler = (0, 0, 0)
    pb.scale = (1, 1, 1)


def jouer(objets, table, repos, clip):
    """Remet tout le monde au repos, puis branche l'action du clip sur les objets qui en ont une.
    Les os importés (bras mous) repartent de leur pose de repos : un clip ne les anime pas tous."""
    for o in objets:
        ad = o.animation_data
        if ad is not None:
            ad.action = None
        if o.type == "ARMATURE":
            for pb in o.pose.bones:
                remettre(pb)
        elif o.name in repos and o.name in table:
            o.matrix_basis = repos[o.name]
    for o in objets:
        d = table.get(o.name)
        if not d or clip not in d:
            continue
        action, slot = d[clip]
        ad = o.animation_data_create()
        ad.action = action
        if slot is not None:
            try:
                ad.action_slot = slot
            except Exception:
                pass


def plage(table, clip):
    debuts, fins = [], []
    for d in table.values():
        if clip in d:
            a, b = d[clip][0].frame_range
            debuts.append(a)
            fins.append(b)
    if not debuts:
        return None
    return min(debuts), max(fins)


def aller(image):
    entier = math.floor(image)
    bpy.context.scene.frame_set(int(entier), subframe=image - entier)


def suivre_os(objets):
    """Bras et tentacules mous de la page (maillages déformés par des os) : un vide collé à chaque os importé, pour le
    suivre comme les pivots. Renvoie {(squelette, os): vide}, {nom du vide: son parent (vide ou squelette)} et
    {nom du maillage: nom de son squelette}."""
    vides, parents, peaux = {}, {}, {}
    for o in objets:
        for m in o.modifiers:
            if m.type == "ARMATURE" and m.object is not None:
                peaux[o.name] = m.object.name
    squelettes = [o for o in objets if o.type == "ARMATURE"]
    for arm in squelettes:
        if arm.animation_data is not None:   # sinon l'action branchée par l'import repose les os à chaque mise à jour
            arm.animation_data.action = None
        for pb in arm.pose.bones:
            remettre(pb)
        for b in arm.data.bones:
            v = bpy.data.objects.new(b.name, None)
            for c in arm.users_collection:
                c.objects.link(v)
            v.parent, v.parent_type, v.parent_bone = arm, "BONE", b.name
            vides[(arm.name, b.name)] = v
    bpy.context.view_layer.update()
    for arm in squelettes:
        for b in arm.data.bones:
            v = vides[(arm.name, b.name)]
            v.matrix_world = arm.matrix_world @ b.matrix_local
            parents[v.name] = vides[(arm.name, b.parent.name)] if b.parent else arm
        print(f"OS IMPORTES {arm.name} : {', '.join(b.name for b in arm.data.bones)}", flush=True)
    bpy.context.view_layer.update()
    return vides, parents, peaux


# ---------------------------------------------------------------------------
# Couleurs : textures, couleurs de sommets et couleurs unies de la page -> attribut "Col" (comme export_unity.cuire)
# ---------------------------------------------------------------------------
def lineaire(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def remonter(entree, types, profondeur=6):
    """Premier nœud d'un des types donnés en amont d'une entrée (en traversant mélanges et multiplications)."""
    if not entree.is_linked or profondeur == 0:
        return None
    n = entree.links[0].from_node
    if n.bl_idname in types:
        return n
    for e in n.inputs:
        r = remonter(e, types, profondeur - 1)
        if r is not None:
            return r
    return None


def infos_materiau(m):
    """(type, données, couleur unie linéaire, émission 0..1, transparent ?)"""
    if m is None or not m.use_nodes:
        return ("uni", None, np.array((0.8, 0.8, 0.8)), 0.0, False)
    p = next((n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    if p is None:
        return ("uni", None, np.array((0.8, 0.8, 0.8)), 0.0, False)
    alpha = p.inputs["Alpha"]
    transparent = (not alpha.is_linked) and alpha.default_value < 0.4
    em = p.inputs["Emission Color"].default_value
    force = p.inputs["Emission Strength"].default_value if not p.inputs["Emission Strength"].is_linked else 0.0
    emission = float(min(1.0, (0.2126 * em[0] + 0.7152 * em[1] + 0.0722 * em[2]) * force / 4.0)) if not p.inputs["Emission Color"].is_linked else 0.0
    base = p.inputs["Base Color"]
    facteur = np.array(base.default_value[:3])
    img = remonter(base, {"ShaderNodeTexImage"})
    if img is not None and img.image is not None:
        return ("image", img.image, facteur if not base.is_linked else np.ones(3), emission, transparent)
    attr = remonter(base, {"ShaderNodeVertexColor", "ShaderNodeAttribute"})
    if attr is not None:
        return ("sommets", None, np.ones(3), emission, transparent)
    return ("uni", None, facteur, emission, transparent)


def cuire_page(o):
    me = o.data
    infos = [infos_materiau(m) for m in me.materials] or [("uni", None, np.array((0.8, 0.8, 0.8)), 0.0, False)]
    a_retirer = [p.index for p in me.polygons if infos[min(p.material_index, len(infos) - 1)][4]]
    if a_retirer:
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in a_retirer], context="FACES")
        bm.to_mesh(me)
        bm.free()
    nb = len(me.loops)
    if nb == 0:
        return
    couleurs = np.zeros((nb, 4))
    mat_boucle = np.zeros(nb, dtype=int)
    for p in me.polygons:
        mat_boucle[p.loop_start:p.loop_start + p.loop_total] = min(p.material_index, len(infos) - 1)
    uv = None
    if me.uv_layers.active is not None:
        uv = np.zeros(nb * 2)
        me.uv_layers.active.data.foreach_get("uv", uv)
        uv = uv.reshape(nb, 2)
    sommets = None
    attr = next((a for a in me.color_attributes if a.name != "Col"), None)
    if attr is not None:
        brut = np.zeros(len(attr.data) * 4)
        attr.data.foreach_get("color", brut)
        brut = brut.reshape(-1, 4)[:, :3]
        if attr.domain == "CORNER":
            sommets = brut
        else:
            vi = np.zeros(nb, dtype=int)
            me.loops.foreach_get("vertex_index", vi)
            sommets = brut[vi]
        # (les couleurs d'attribut sont déjà en linéaire, octets compris)
    images = {}
    for k, (genre, donnees, facteur, emission, _t) in enumerate(infos):
        sel = mat_boucle == k
        if not sel.any():
            continue
        if genre == "image" and uv is not None:
            if donnees.name not in images:
                w, h = donnees.size
                px = np.array(donnees.pixels[:]).reshape(h, w, 4)[:, :, :3]
                if donnees.colorspace_settings.name.lower().startswith("srgb"):
                    px = lineaire(px)
                images[donnees.name] = px
            px = images[donnees.name]
            h, w = px.shape[:2]
            x = (np.mod(uv[sel, 0], 1.0) * w).astype(int) % w
            y = (np.mod(uv[sel, 1], 1.0) * h).astype(int) % h
            couleurs[sel, :3] = px[y, x] * facteur
        elif genre == "sommets" and sommets is not None:
            couleurs[sel, :3] = sommets[sel] * facteur
        else:
            couleurs[sel, :3] = facteur
        couleurs[sel, 3] = emission
    for a in list(me.color_attributes):
        me.color_attributes.remove(a)
    col = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    col.data.foreach_set("color", couleurs.ravel())


def alleger(objets, cible, minimum=MINIMUM_PIECE, minimums=None):
    """Decimate (collapse) objet par objet : les couleurs des coins suivent ; les petites pièces gardent leur forme.
    Les pièces allégées sont ensuite lissées (sinon elles paraissent facettées), sauf leurs arêtes vives."""
    minimums = minimums or {}
    total = E.triangles(objets)
    if total <= cible:
        return
    r = cible / total
    for o in objets:
        n = E.triangles([o])
        mini = minimums.get(o.name.split(".")[0], minimum)
        ratio = min(1.0, max(r, mini / max(n, 1)))
        if ratio >= 0.999:
            continue
        mod = o.modifiers.new("Alleger", "DECIMATE")
        mod.ratio = ratio
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.modifier_apply(modifier=mod.name)
        try:
            bpy.ops.mesh.customdata_custom_splitnormals_clear()
        except Exception:
            pass
        try:
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(ANGLE_LISSAGE))
        except Exception:
            o.data.shade_smooth()


def directions(n):
    """n directions réparties régulièrement sur la sphère (spirale de Fibonacci)."""
    res = []
    for i in range(n):
        z = 1 - 2 * (i + 0.5) / n
        r = math.sqrt(1 - z * z)
        a = i * math.pi * (3 - math.sqrt(5))
        res.append(Vector((r * math.cos(a), r * math.sin(a), z)))
    return res


def retirer_cachees(modele, arm=None, actions=()):
    """Retire les faces qu'on ne voit jamais de l'extérieur, dans aucune image des clips : intérieur des pièces emboîtées,
    base des épines et des yeux dans le corps, dessous du perso dans le siège... L'apparence ne change pas.
    Une face est vue si un rayon lancé de loin (CACHE_DIRECTIONS directions, vers son centre et vers ses coins) la touche
    en premier, de face ou de dos. Pas de marge autour des faces vues : elle gardait presque tout (le globe ne perdait
    que 7 % au lieu de 17 %) ; d'où une image sur CACHE_PAS seulement."""
    D = directions(CACHE_DIRECTIONS)
    me = modele.data
    vu = [False] * len(me.polygons)
    sc = bpy.context.scene
    images = [(None, sc.frame_current)]
    if arm is not None:
        images = []
        for act in actions:
            d, f = (int(x) for x in act.frame_range)
            images += [(act, i) for i in sorted(set(range(d, f + 1, CACHE_PAS)) | {f})]
    for act, image in images:
        if act is not None:
            arm.animation_data.action = act
        sc.frame_set(image)
        ev = modele.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m = ev.to_mesh()
        mw = modele.matrix_world.copy()
        co = [mw @ v.co for v in m.vertices]
        bvh = BVHTree.FromPolygons(co, [p.vertices[:] for p in m.polygons])
        for p in m.polygons:
            if vu[p.index]:
                continue
            c = sum((co[i] for i in p.vertices), Vector()) / len(p.vertices)
            pts = [c] + [c.lerp(co[i], 0.8) for i in p.vertices]
            vu[p.index] = any(bvh.ray_cast(q + d * 20, -d, 25)[2] == p.index for d in D for q in pts)
        ev.to_mesh_clear()
    garder = vu
    avant = E.triangles([modele])
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not garder[f.index]], context="FACES")
    bm.to_mesh(me)
    bm.free()
    me.update()
    print(f"CACHEES {modele.name} : {avant} -> {E.triangles([modele])} triangles ({sum(vu)} faces vues sur {len(vu)})", flush=True)


def exporter_projectile(nom, noeud, nom_fbx, echelle, repos, dossier_unity):
    """Le projectile que l'ulti lance (la pince du crabe...) : les pièces sous `noeud`, prises dans le repère de ce nœud
    (dans la page, il est caché à l'échelle 0,0001), à l'échelle du jeu, centrées, pointe vers l'avant (-Y) et à plat
    comme l'ancien (animer.py), couleurs cuites. -> <Modeles>/Projectiles/<nom_fbx>.fbx"""
    g = bpy.data.objects.get(noeud)
    if g is None:
        print(f"ATTENTION : pas de {noeud} dans le .glb de {nom}, projectile {nom_fbx} pas exporté", flush=True)
        return
    sous = [g] + list(g.children_recursive)
    for o in sous:   # la pose de repos de la page (sans l'action que l'import a pu brancher)
        if o.animation_data is not None:
            o.animation_data.action = None
        if o.name in repos and o is not g:
            o.matrix_basis = repos[o.name]
    bpy.context.view_layer.update()
    G = g.matrix_world.inverted()
    copies = []
    for o in sous:
        if o.type != "MESH":
            continue
        c = o.copy()
        c.data = o.data.copy()
        c.animation_data_clear()
        bpy.context.scene.collection.objects.link(c)
        c.parent = None
        c.matrix_world = Matrix.Scale(echelle, 4) @ G @ o.matrix_world
        copies.append(c)
    bpy.context.view_layer.update()
    garder = []
    for c in copies:
        cuire_page(c)
        if len(c.data.polygons):
            E.un_seul_materiau(c)
            garder.append(c)
        else:
            bpy.data.objects.remove(c, do_unlink=True)
    obj = E.fusionner(garder, nom_fbx)
    co = np.array([v.co[:] for v in obj.data.vertices])
    centre = (co.min(0) + co.max(0)) / 2
    obj.data.transform(Matrix.Translation(Vector((-centre).tolist())))
    obj.data.transform(Matrix.Rotation(math.radians(90), 4, "X"))   # les doigts (vers le haut dans la page) vers l'avant
    retirer_cachees(obj)
    E.exporter_fbx([obj], os.path.join(dossier_unity, "Projectiles", f"{nom_fbx}.fbx"))
    bpy.data.objects.remove(obj, do_unlink=True)


# ---------------------------------------------------------------------------
def traiter(nom, dossier_unity, glb):
    cfg = CONFIG[nom]
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = FPS, 1.0   # avant l'import : les clés tombent sur les images à 30 /s
    bpy.ops.import_scene.gltf(filepath=glb)
    repos = poses_repos(glb)

    racine = bpy.data.objects.get(cfg["racine"])
    if racine is None:
        raise SystemExit(f"Nœud racine {cfg['racine']} introuvable dans {glb}")
    tous = [racine] + list(racine.children_recursive)
    table = table_animations(tous)
    print("ANIMATIONS", {n: sorted(d) for n, d in table.items()}, flush=True)
    for o in tous:   # les pistes NLA de l'import ne servent plus : on branche les actions nous-mêmes
        if o.animation_data is not None:
            for piste in list(o.animation_data.nla_tracks):
                o.animation_data.nla_tracks.remove(piste)

    if cfg.get("projectile"):
        exporter_projectile(nom, *cfg["projectile"], cfg["rayon_jeu"] / cfg["rayon"], repos, dossier_unity)

    # pièces retirées (avec leurs enfants)
    exclues = set()
    for o in tous:
        if o.name.startswith(cfg["exclure"]):
            exclues |= {o.name} | {c.name for c in o.children_recursive}
    for n in exclues:
        bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    tous = [racine] + list(racine.children_recursive)
    vides, parent_vide, peaux = suivre_os(tous)
    for v in vides.values():   # le .glb a aussi un nœud par os : ce n'est pas la pose de nos vides
        repos.pop(v.name, None)
    tous = [racine] + list(racine.children_recursive)

    def parent_de(o):
        """Le parent dans la hiérarchie de la page : un objet collé à un os importé a pour parent le vide de cet os."""
        if o.name in parent_vide:
            return parent_vide[o.name]
        if o.parent is not None and o.parent_type == "BONE" and (o.parent.name, o.parent_bone) in vides:
            return vides[(o.parent.name, o.parent_bone)]
        return o.parent

    # échelle et place des anciens persos : centre du corps à l'origine, même rayon
    s = cfg["rayon_jeu"] / cfg["rayon"]
    cx, cy, cz = cfg["centre"]
    porteur = bpy.data.objects.new("Page3D", None)
    scene.collection.objects.link(porteur)
    porteur.matrix_world = Matrix.Translation(Vector(cfg.get("place", (0, 0, 0)))) @ Matrix.Scale(s, 4) @ Matrix.Translation(Vector((-cx, cz, -cy)))
    racine.parent = porteur
    racine.matrix_parent_inverse = Matrix.Identity(4)
    if racine.name in repos:
        racine.matrix_basis = repos[racine.name]

    # quels nœuds deviennent des os : la racine, tous les groupes, et les pièces qui ont une animation à elles
    noeuds = [o for o in tous if o is racine or o.type == "EMPTY" or o.name in table]
    nom_os = {o.name: cfg["os"].get(o.name, o.name) for o in noeuds}
    groupe_os = {(sq, b): nom_os[v.name] for (sq, b), v in vides.items()}   # poids des maillages à os -> os du jeu

    pieces = [o for o in tous if o.type == "MESH"]
    suivis = noeuds + [o for o in pieces if o.name not in nom_os]

    def proprietaire(o):
        while o is not None and o.name not in nom_os:
            o = parent_de(o)
        return o.name if o is not None else racine.name
    proprio = {o.name: proprietaire(o) for o in pieces}
    lien_pieces = {o.name: nom_os[proprio[o.name]] for o in pieces}

    # pose de référence
    clip_repos, t_repos = cfg["repos"]
    jouer(tous, table, repos, clip_repos)
    pl = plage(table, clip_repos)
    image_repos = (pl[0] if pl else 0) + t_repos * FPS
    aller(image_repos)
    ref = {o.name: o.matrix_world.copy() for o in suivis}

    # les 4 clips, image par image : matrice monde de chaque nœud (et de chaque pièce)
    images = {}
    for clip in CLIPS:
        pl = plage(table, clip)
        if pl is None:
            print(f"ATTENTION : pas d'animation {clip} dans le .glb", flush=True)
            continue
        jouer(tous, table, repos, clip)
        n = max(2, round(pl[1] - pl[0]))
        liste = []
        for f in range(n + 1):
            aller(pl[0] + f)
            liste.append({o.name: o.matrix_world.copy() for o in suivis})
        images[clip] = liste
        print(f"CLIP {nom} {clip} {n / FPS:.2f} s", flush=True)

    # une pièce cachée au repos (réduite presque à rien, comme la bave ou la bouche ouverte) est prise à l'image
    # où son pivot est le plus grand : sinon sa forme serait écrasée en un point dans le modèle
    def taille(M):
        return min(M.to_scale())
    choix = {}
    for o in noeuds:
        if taille(ref[o.name]) >= 0.05:
            continue
        meilleur = max(((c, k) for c in images for k in range(len(images[c]))), key=lambda ck: taille(images[ck[0]][ck[1]][o.name]), default=None)
        if meilleur is not None:
            choix[o.name] = meilleur
            print(f"PIECE CACHEE {o.name} : prise dans {meilleur[0]} à {meilleur[1] / FPS:.2f} s", flush=True)

    def instant(nom_noeud):
        """Les matrices de l'image de référence du nœud (et de tout ce qui lui appartient)."""
        nn = nom_noeud
        while nn not in choix:
            parent = next((parent_de(o) for o in noeuds if o.name == nn), None)
            if parent is None or parent.name not in nom_os:
                return ref
            nn = parent.name
        c, k = choix[nn]
        return images[c][k]
    W0 = {o.name: instant(o.name)[o.name].copy() for o in noeuds}
    monde_pieces = {o.name: instant(proprio[o.name])[o.name].copy() for o in pieces}
    if peaux:   # maillages à os : figés dans la pose de référence comme les autres pièces, en gardant leurs poids
        jouer(tous, table, repos, clip_repos)
        aller(image_repos)
        for o in pieces:
            if o.name not in peaux:
                continue
            if o.data.users > 1:
                o.data = o.data.copy()
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            for m in [m for m in o.modifiers if m.type == "ARMATURE"]:
                bpy.ops.object.modifier_apply(modifier=m.name)
    for o in tous:
        if o.animation_data is not None:
            o.animation_data.action = None
    for a in list(bpy.data.actions):   # les actions de l'import ne doivent pas partir dans le FBX
        bpy.data.actions.remove(a)

    # pièces : pose de référence figée, couleurs cuites, un seul matériau, allégées
    for o in pieces:
        if o.data.users > 1:
            o.data = o.data.copy()
        o.parent = None
        o.matrix_world = monde_pieces[o.name]
    bpy.ops.object.select_all(action="DESELECT")
    for o in pieces:
        o.select_set(True)
    bpy.context.view_layer.objects.active = pieces[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    garder = []
    for o in pieces:
        cuire_page(o)
        if len(o.data.polygons) == 0:
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        E.un_seul_materiau(o)
        garder.append(o)
    pieces = garder
    alleger(pieces, cfg["cible"], minimums=cfg.get("minimums"))

    # le seabob
    A.debut(nom)
    sb = S.Seabob(S.PLACES[nom], *S.COULEURS[nom])
    avant = set(bpy.data.objects)
    sb.construire(sillage=False)
    pieces_seabob = AN.preparer([o for o in bpy.data.objects if o not in avant and o.type in ("MESH", "CURVE")])
    alleger(pieces_seabob, CIBLE_SEABOB)

    # le squelette : un os par nœud (même hiérarchie), plus ceux du seabob
    # Les os des membres (cfg["membres"]) pointent le long du membre : vers leur os enfant, ou pour le dernier vers le
    # bout de ses pièces. Gelee fait ballotter ces chaînes en supposant que l'os est dans l'axe du membre (sinon elle
    # replace le genou au-dessus de la hanche). Les autres os pointent vers le haut.
    def parent_noeud(o):
        p = parent_de(o)
        while p is not None and p.name not in nom_os:
            p = parent_de(p)
        return p
    parents_os = {o.name: parent_noeud(o) for o in noeuds}
    enfants = {}
    for o in noeuds:
        if parents_os[o.name] is not None:
            enfants.setdefault(parents_os[o.name].name, []).append(o)

    def queue_os(o, tete):
        haut = tete + Vector((0, 0, 0.25))
        if not nom_os[o.name].startswith(tuple(cfg.get("membres", ()))):
            return haut
        ses_enfants = enfants.get(o.name, [])
        if len(ses_enfants) == 1:
            bout = W0[ses_enfants[0].name].translation
        else:
            pts = [v.co for piece in pieces if lien_pieces[piece.name] == nom_os[o.name] for v in piece.data.vertices]
            if not pts:
                return haut
            bout = max(pts, key=lambda q: (q - tete).length)
        return tete + (bout - tete) if (bout - tete).length > 0.02 else haut

    liste = []
    for o in noeuds:
        tete = W0[o.name].translation.copy()
        p = parents_os[o.name]
        liste.append(AN.Os(nom_os[o.name], tete, queue_os(o, tete), nom_os[p.name] if p is not None else None))
    pos = sb.position
    liste.append(AN.Os("Seabob", pos, pos + Vector((0, 0, 0.6)), nom_os[racine.name]))
    liste += [AN.Os("Seabob_" + n, tete, queue, "Seabob") for n, (tete, queue) in sb.os.items()]
    for o in noeuds:   # les pivots de la page ne servent plus (les pièces animées, elles, restent : ce sont des maillages)
        if o.type != "MESH":
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.objects.remove(porteur, do_unlink=True)
    arm = AN.creer_squelette(liste)
    R = {b.name: b.matrix_local.copy() for b in arm.data.bones}

    for o in pieces:
        if o.name in peaux:   # garde ses poids sur plusieurs os, renommés comme les os du jeu
            for vg in list(o.vertex_groups):
                nouveau = groupe_os.get((peaux[o.name], vg.name))
                if nouveau is None:
                    o.vertex_groups.remove(vg)
                else:
                    vg.name = nouveau
        else:
            AN.poids(o, lien_pieces[o.name])
    for o in pieces_seabob:
        AN.poids(o, AN.os_seabob(o, sb))
    bpy.ops.object.select_all(action="DESELECT")
    tout = pieces + pieces_seabob
    for o in tout:
        o.select_set(True)
    bpy.context.view_layer.objects.active = tout[0]
    bpy.ops.object.join()
    modele = bpy.context.view_layer.objects.active
    modele.name = modele.data.name = nom
    modele.parent = arm
    modele.modifiers.new("Squelette", "ARMATURE").object = arm
    tris = E.triangles([modele])
    print(f"MODELE {nom} : {len(modele.data.vertices)} sommets, {tris} triangles, {len(arm.data.bones)} os", flush=True)

    # les clips : pose de chaque os = mouvement de son nœud depuis la pose de référence
    inverse_os = {nom_os[n]: n for n in nom_os}
    W0_inv = {n: M.inverted() for n, M in W0.items()}
    def profondeur(b):
        k = 0
        while b.parent is not None:
            b, k = b.parent, k + 1
        return k
    ordre = sorted(arm.pose.bones, key=lambda pb: profondeur(pb.bone))   # les parents avant leurs enfants
    arm.animation_data_create()
    actions = []
    for clip in CLIPS:
        if clip not in images:
            continue
        act = bpy.data.actions.new(clip)
        act.use_fake_user = True
        arm.animation_data.action = act
        dernier = {}
        for f, W in enumerate(images[clip]):
            pose = {}
            for pb in ordre:
                b = pb.bone
                n = inverse_os.get(b.name)
                P = W[n] @ W0_inv[n] @ R[b.name] if n is not None else (pose[b.parent.name] @ R[b.parent.name].inverted() @ R[b.name] if b.parent else R[b.name])
                pose[b.name] = P
                if b.parent is None:
                    B = R[b.name].inverted() @ P
                else:
                    L = R[b.parent.name].inverted() @ R[b.name]
                    B = L.inverted() @ pose[b.parent.name].inverted() @ P
                loc, q, sc = B.decompose()
                prec = dernier.get(b.name)
                if prec is not None and prec.dot(q) < 0:
                    q.negate()
                dernier[b.name] = q.copy()
                pb.location, pb.rotation_quaternion, pb.scale = loc, q, sc
                for chemin in ("location", "rotation_quaternion", "scale"):
                    pb.keyframe_insert(chemin, frame=f + 1, group=b.name)
        act.use_frame_range = True
        act.frame_start, act.frame_end = 1, len(images[clip])
        actions.append(act)
        duree = (len(images[clip]) - 1) / FPS
        attendu = cfg.get("unity", {}).get(clip)
        if attendu and abs(duree - attendu) > 0.5 / FPS:
            print(f"ATTENTION {clip} : {duree:.2f} s dans la page, {attendu:.2f} s dans le script Unity (Capacites/Persos) : les recaler ensemble", flush=True)
    retirer_cachees(modele, arm, actions)
    arm.animation_data.action = actions[0]
    AN.exporter([arm, modele], os.path.join(dossier_unity, "Coureurs", f"{nom}.fbx"), anime=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    nom = args[0]
    if nom not in CONFIG:
        raise SystemExit(f"{nom} : pas encore réglé dans page3d.py (persos prêts : {', '.join(CONFIG)})")
    glb = os.path.abspath(args[2]) if len(args) > 2 else trouver_glb(nom, CONFIG[nom])
    if glb.lower().endswith(".zip"):
        glb = depuis_zip(glb)
    vue = bpy.context.preferences.view
    traduire = vue.use_translate_new_dataname
    vue.use_translate_new_dataname = False
    try:
        traiter(nom, os.path.abspath(args[1]), glb)
    finally:
        vue.use_translate_new_dataname = traduire
