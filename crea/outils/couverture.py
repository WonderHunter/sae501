# Image de couverture « Bloub Bloub Racing » (1920x1080), avec les vrais persos du jeu sur leur seabob.
#
# En deux temps, depuis Blender (en ligne de commande ou par le MCP Blender) :
#   1. poser(nom, clip, t, dossier) : ouvre le .blend du perso (persos de l'équipe), le pose sur son seabob
#      comme dans le jeu (squelette et animations de animer.py), et range le maillage posé dans <dossier>/<nom>.blend.
#      Le .blend du perso doit déjà être ouvert (bpy.ops.wm.open_mainfile) : ouvrir un fichier en plein script
#      casse le contexte du MCP, donc on l'ouvre dans un appel à part.
#   2. composer(dossier_poses, sortie) : construit la scène de couverture et la rend.
#
#   blender.exe -b -P couverture.py -- <dossier des poses> <image de sortie>   (fait les deux d'un coup)
import math
import os
import random
import sys

import bpy
from mathutils import Euler, Vector

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import animer as M  # noqa: E402
import atelier as A  # noqa: E402
import decor as D  # noqa: E402
import export_unity as E  # noqa: E402
import seabob as S  # noqa: E402

CREA = os.path.dirname(ICI)

# Quel clip et à quel moment pour chaque perso (temps en secondes dans le clip)
POSES = {
    "poisson-globe": ("Rouler", 0.35),
    "poisson-clown": ("Rouler", 1.1),
    "pieuvre": ("Rouler", 0.6),
    "blobfish": ("Rouler", 1.5),
    "crabe": ("Rouler", 0.2),
    "huitre": ("Rouler", 0.9),
}


# ---------------------------------------------------------------------------
# 1. Poser un perso sur son seabob et garder le maillage
# ---------------------------------------------------------------------------
def poser(nom, clip, t, dossier):
    vue = bpy.context.preferences.view
    traduire = vue.use_translate_new_dataname
    vue.use_translate_new_dataname = False
    try:
        return _poser(nom, clip, t, dossier)
    finally:
        vue.use_translate_new_dataname = traduire


def _poser(nom, clip, t, dossier):
    arm, modele, perso = monter(nom)
    fonctions = {n: (d, f, b) for n, d, f, b in perso.clips()}
    duree, fonction, boucle = fonctions[clip]
    M.appliquer(arm, perso, fonction(t % duree if boucle else min(t, duree)), 1, {})
    bpy.context.scene.frame_set(1)

    dg = bpy.context.evaluated_depsgraph_get()
    donnees = bpy.data.meshes.new_from_object(modele.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    donnees.name = nom
    pose = bpy.data.objects.new(nom, donnees)
    bpy.context.scene.collection.objects.link(pose)
    pose.matrix_world = modele.matrix_world.copy()
    os.makedirs(dossier, exist_ok=True)
    chemin = os.path.join(dossier, f"{nom}.blend")
    bpy.data.libraries.write(chemin, {pose}, fake_user=True)
    tris = sum(len(p.vertices) - 2 for p in donnees.polygons)
    print(f"POSE {nom} {clip} {t:.2f} s -> {chemin} ({tris} triangles)", flush=True)
    return {"nom": nom, "triangles": tris, "fichier": chemin}


def filmer(nom, prises, dossier, taille=1080, echantillons=32):
    """Images d'animations du jeu sur fond transparent (pour la vidéo de lancement).
    prises : liste de (etiquette, clip, debut, fin, nombre d'images, recul de la caméra).
    Le .blend du perso doit être ouvert (appel à part). Sortie : <dossier>/<nom>_<etiquette>_<k>.png"""
    vue = bpy.context.preferences.view
    traduire = vue.use_translate_new_dataname
    vue.use_translate_new_dataname = False
    try:
        arm, modele, perso = monter(nom)
        modele.data.materials.clear()
        modele.data.materials.append(materiau_brillant())
        scene = bpy.context.scene
        A.reglages(scene, taille, taille)
        scene.eevee.taa_render_samples = echantillons
        scene.render.film_transparent = True
        scene.render.image_settings.color_mode = "RGBA"
        A.lumiere(scene, "Cle promo", 250, "FFF2DD", (-4, -5, 5), taille=4)
        A.lumiere(scene, "Contre promo", 500, "7FF3FF", (3.5, 4, 3), taille=3)
        fonctions = {n: (d, f, b) for n, d, f, b in perso.clips()}
        os.makedirs(dossier, exist_ok=True)
        fichiers = []
        for etiquette, clip, debut, fin, n, recul in prises:
            cam = A.camera(scene, (0, 0, -0.35), (-0.55, -0.8, 0.22), recul, focale=40)
            duree, fonction, boucle = fonctions[clip]
            for k in range(n):
                t = debut + (fin - debut) * k / max(1, n - 1)
                t = t % duree if boucle else min(t, duree)
                M.appliquer(arm, perso, fonction(t), 1, {})
                scene.frame_set(1)
                chemin = os.path.join(dossier, f"{nom}_{etiquette}_{k:03d}.png")
                A.rendre(scene, chemin)
                fichiers.append(chemin)
            bpy.data.objects.remove(cam, do_unlink=True)
        return {"nom": nom, "images": len(fichiers)}
    finally:
        vue.use_translate_new_dataname = traduire


def monter(nom):
    """Le perso de l'équipe sur son seabob, avec son squelette (comme animer.py, sans l'export)."""
    M.nettoyer_scene()
    A.debut(nom)
    pieces = [o for o in bpy.data.objects if o.type in ("MESH", "CURVE")]
    charniere = bpy.data.objects.get("Charniere")
    lignes = M.lignes_courbes(pieces)

    sb = S.Seabob(S.PLACES[nom], *S.COULEURS[nom])
    avant = set(bpy.data.objects)
    sb.construire(sillage=False)
    pieces_seabob = [o for o in bpy.data.objects if o not in avant and o.type in ("MESH", "CURVE")]

    perso = M.CLASSES[nom](sb)
    perso.lignes = lignes
    if charniere is not None:
        perso.charniere = charniere.matrix_world.translation.copy()
        perso.fermeture = -math.degrees(charniere.matrix_world.to_euler().x)

    pieces = M.preparer(pieces)
    perso.projectile(pieces)
    pieces_seabob = M.preparer(pieces_seabob)
    if charniere is not None:
        bpy.data.objects.remove(charniere, do_unlink=True)

    liste = perso.definir(pieces)
    arm = M.creer_squelette(liste)
    perso.R = {b.name: b.matrix_local.copy() for b in arm.data.bones}
    perso.L = {b.name: b.length for b in arm.data.bones}
    for o in pieces:
        M.poids(o, perso.lien[o.name])
    for o in pieces_seabob:
        M.poids(o, "Seabob")
    bpy.ops.object.select_all(action="DESELECT")
    tout = pieces + pieces_seabob
    for o in tout:
        o.select_set(True)
    bpy.context.view_layer.objects.active = tout[0]
    bpy.ops.object.join()
    modele = bpy.context.view_layer.objects.active
    modele.parent = arm
    modele.modifiers.new("Squelette", "ARMATURE").object = arm
    return arm, modele, perso


# ---------------------------------------------------------------------------
# 2. La scène de couverture
# ---------------------------------------------------------------------------
# Le peloton fonce vers la caméra (les persos regardent vers -Y) : x, y, z, lacet (degrés), échelle
PLACEMENT = {
    "poisson-globe": (-1.3, -1.6, 0.0, 16, 1.0),
    "poisson-clown": (-8.6, 7.0, 2.8, 22, 1.0),
    "pieuvre": (2.8, 4.0, 1.0, -6, 1.0),
    "crabe": (8.4, 8.0, 0.8, -20, 1.0),
    "blobfish": (-2.6, 11.0, 2.9, 8, 1.0),
    "huitre": (6.6, 15.0, 3.6, -14, 1.0),
}
TITRE = ("BLOUB BLOUB", "RACING")


def materiau_brillant():
    """Couleurs des sommets (cuites par animer.py) + vernis : le brillant bonbon façon Fall Guys."""
    m = bpy.data.materials.new("Coureur brillant")
    m.use_nodes = True
    arbre = m.node_tree
    arbre.nodes.clear()
    sortie = arbre.nodes.new("ShaderNodeOutputMaterial")
    p = arbre.nodes.new("ShaderNodeBsdfPrincipled")
    attr = arbre.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    force = arbre.nodes.new("ShaderNodeMath")
    force.operation = "MULTIPLY"
    force.inputs[1].default_value = 3.0
    arbre.links.new(attr.outputs["Color"], p.inputs["Base Color"])
    arbre.links.new(attr.outputs["Color"], p.inputs["Emission Color"])
    arbre.links.new(attr.outputs["Alpha"], force.inputs[0])
    arbre.links.new(force.outputs[0], p.inputs["Emission Strength"])
    p.inputs["Roughness"].default_value = 0.32
    A._entree(p, ("Coat Weight",), 0.7)
    A._entree(p, ("Coat Roughness",), 0.06)
    arbre.links.new(p.outputs[0], sortie.inputs["Surface"])
    return m


def charger(dossier, nom, m):
    with bpy.data.libraries.load(os.path.join(dossier, f"{nom}.blend")) as (source, cible):
        cible.objects = [nom]
    obj = cible.objects[0]
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.clear()
    obj.data.materials.append(m)
    x, y, z, lacet, s = PLACEMENT[nom]
    obj.location = (x, y, z)
    obj.rotation_euler = Euler((0, 0, math.radians(lacet)))
    obj.scale = (s, s, s)
    return obj


def arriere(obj):
    """Point de sortie du jet : l'arrière du seabob, en bas du coureur (repère du monde)."""
    co = [v.co for v in obj.data.vertices]
    zmin = min(c.z for c in co)
    bas = [c for c in co if c.z < zmin + 0.7]
    y = max(c.y for c in bas)
    x = sum(c.x for c in bas) / len(bas)
    z = sum(c.z for c in bas) / len(bas)
    return obj.matrix_world @ Vector((x, y - 0.1, z + 0.15))


def sillages(coureurs, graine=7):
    """Traînées de bulles derrière chaque seabob, plus grosses et plus espacées en s'éloignant."""
    hasard = random.Random(graine)
    m_bulle = A.materiau("Bulle sillage", A.CYAN_CLAIR, rugosite=0.05, vernis=1.0, alpha=0.35)
    m_reflet = A.reflet()
    lot = D.Lot("Sillages", [m_bulle, m_reflet])
    for obj in coureurs:
        depart = arriere(obj)
        dos = (obj.matrix_world.to_quaternion() @ Vector((0, 1, 0))).normalized()
        d = 0.0
        while d < 9.0:
            f = d / 9.0
            p = depart + dos * d + Vector((hasard.uniform(-1, 1), hasard.uniform(-1, 1), hasard.uniform(-0.6, 1.0))) * (0.15 + 0.9 * f)
            r = (0.07 + 0.22 * f) * hasard.uniform(0.6, 1.2)
            lot.sphere(m_bulle, p, r, segments=14, anneaux=8)
            lot.sphere(m_reflet, p + Vector((-0.3, -0.5, 0.45)).normalized() * r * 0.72, r * 0.22, segments=8, anneaux=4)
            d += hasard.uniform(0.18, 0.5) * (1 + 2.5 * f)
    lot.fin()


def fond(graine=3):
    """Sable, coraux, algues et rochers flous derrière le peloton ; rayons de lumière ; bulles."""
    hasard = random.Random(graine)
    bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 60, -3.2))
    sable = bpy.context.view_layer.objects.active
    sable.name = "Sable"
    sable.data.materials.append(D.mat_sable())

    lot = D.Lot("Recif", [])
    m_tige, m_feuille = D.mat("2FAE6B", 0.5, 0.3), D.mat("5BD68A", 0.5, 0.3)
    m_cerveau = [D.mat(c, 0.5, 0.3) for c in ("FF6F91", "884AEB", "FF9400")]
    for _ in range(70):
        cote = hasard.choice((-1, 1))
        x = cote * hasard.uniform(9, 45)
        y = hasard.uniform(4, 70)
        if y < 26 and abs(x) < 26:
            continue
        p = Vector((x, y, -3.2))
        quoi = hasard.random()
        if quoi < 0.3:
            D.corail_branchu(lot, p, hasard.uniform(2.5, 6), hasard.choice(D.CORAUX), hasard)
        elif quoi < 0.5:
            D.corail_cerveau(lot, m_cerveau, p, hasard.uniform(1.2, 2.8), hasard)
        elif quoi < 0.65:
            D.corail_tubes(lot, p, hasard.uniform(1, 2.2), hasard.choice(D.CORAUX), hasard)
        elif quoi < 0.8:
            D.eventail(lot, p, hasard.uniform(1.5, 3.2), hasard.choice(D.CORAUX), hasard)
        elif quoi < 0.92:
            D.algue(lot, p, hasard.uniform(4, 9), hasard, m_tige, m_feuille)
        else:
            D.rocher(lot, p, hasard.uniform(1.2, 3), "6B4FA8", hasard)
    lot.fin()

    poissons = D.Lot("Poissons", [])
    D.banc_de_poissons(poissons, (-16, 40, 9), (1, 0.2, 0), 14, "FFE500", hasard, taille=0.7)
    D.banc_de_poissons(poissons, (20, 46, 13), (-1, 0.3, 0), 10, "FF9400", hasard, taille=0.8)
    poissons.fin()

    m_rayon = D.mat_rayon()
    for x, y, r in ((-14, 34, 3.5), (-3, 48, 4.5), (10, 30, 3.0), (22, 52, 5.0), (3, 24, 2.2)):
        D.rayon_de_lumiere(m_rayon, (x - 4, y + 6, 40), (x, y, -3.2), r)

    A.bulles(40, graine, ((-16, 16), (-2, 30), (-1, 12)), [], 0.0)


def brume(scene, densite=0.018):
    """Profondeur de l'eau : un grand cube de volume (un volume dans le monde rend tout noir dans EEVEE)."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 60, 20))
    cube = bpy.context.view_layer.objects.active
    cube.name, cube.scale = "Brume", (400, 400, 60)
    m = bpy.data.materials.new("Brume")
    m.use_nodes = True
    m.node_tree.nodes.clear()
    sortie = m.node_tree.nodes.new("ShaderNodeOutputMaterial")
    volume = m.node_tree.nodes.new("ShaderNodeVolumePrincipled")
    volume.inputs["Color"].default_value = A.couleur("4FC6EC")
    volume.inputs["Density"].default_value = densite
    volume.inputs["Anisotropy"].default_value = 0.2
    m.node_tree.links.new(volume.outputs["Volume"], sortie.inputs["Volume"])
    cube.data.materials.append(m)
    for attribut, valeur in (("volumetric_start", 0.5), ("volumetric_end", 200.0), ("volumetric_tile_size", "8"),
                             ("volumetric_samples", 64), ("volumetric_light_clamp", 4.0)):
        try:
            setattr(scene.eevee, attribut, valeur)
        except Exception:
            pass
    return cube


def titre(cam):
    """Titre en 3D (lettres épaisses et brillantes), accroché à la caméra en haut de l'image."""
    police = bpy.data.fonts.load("C:/Windows/Fonts/seguibl.ttf", check_existing=True)
    m_face = A.materiau("Titre", A.JAUNE, rugosite=0.25, vernis=0.8, emission=0.25)
    m_bord = A.materiau("Titre bord", A.ORANGE, rugosite=0.3, vernis=0.6)
    m_racing = A.materiau("Titre racing", "FFFFFF", rugosite=0.25, vernis=0.8, emission=0.2)
    m_pastille = A.materiau("Pastille", A.ROSE if hasattr(A, "ROSE") else "FF6F91", rugosite=0.3, vernis=0.7)
    objets = []

    def texte(corps, taille, position, m_avant, m_cote, extrusion, biseau):
        c = bpy.data.curves.new(corps, "FONT")
        c.body = corps
        c.font = police
        c.size = taille
        c.align_x, c.align_y = "CENTER", "CENTER"
        c.extrude, c.bevel_depth, c.bevel_resolution = extrusion, biseau, 3
        c.space_character = 0.92
        o = bpy.data.objects.new(corps, c)
        bpy.context.scene.collection.objects.link(o)
        o.data.materials.append(m_avant)
        o.data.materials.append(m_cote)
        c.materials  # noqa: B018
        o.parent = cam
        o.location = position
        objets.append(o)
        return o

    distance = 12.0
    haut = texte(TITRE[0], 1.55, (0, 2.35, -distance), m_face, m_bord, 0.22, 0.05)
    haut.rotation_euler = (0, 0, math.radians(-2))
    # pastille rose derrière « RACING »
    bpy.ops.mesh.primitive_cube_add(size=1)
    pastille = bpy.context.view_layer.objects.active
    pastille.name = "Pastille"
    pastille.data.materials.append(m_pastille)
    pastille.scale = (3.6, 0.78, 0.12)
    bev = pastille.modifiers.new("Arrondi", "BEVEL")
    bev.width, bev.segments = 0.38, 8
    pastille.parent = cam
    pastille.location = (0.15, 1.02, -distance - 0.15)
    pastille.rotation_euler = (0, 0, math.radians(2))
    for p in pastille.data.polygons:
        p.use_smooth = True
    bas = texte(TITRE[1], 0.82, (0.15, 1.02, -distance + 0.02), m_racing, m_face, 0.1, 0.025)
    bas.rotation_euler = (0, 0, math.radians(2))
    return objets


def composer(dossier_poses, sortie, largeur=1920, hauteur=1080, echantillons=64):
    """La scène doit être vide (bpy.ops.wm.read_homefile(use_empty=True) dans un appel à part)."""
    vue = bpy.context.preferences.view
    traduire = vue.use_translate_new_dataname
    vue.use_translate_new_dataname = False
    try:
        A._reflets.clear()
        D.vider_cache()
        scene = bpy.context.scene
        A.reglages(scene, largeur, hauteur)
        try:
            scene.eevee.taa_render_samples = echantillons
        except Exception:
            pass
        A.fond_marin(scene)
        m = materiau_brillant()
        coureurs = [charger(dossier_poses, nom, m) for nom in PLACEMENT]
        bpy.context.view_layer.update()
        sillages(coureurs)
        fond()

        cible = Vector((0.8, 6.0, 2.2))
        cam = A.camera(scene, cible, (0.16, -1.0, -0.1), 19.0, focale=34)
        cam.rotation_euler.rotate_axis("Z", math.radians(-3))   # léger penché, plus dynamique
        cam.data.dof.use_dof = True
        cam.data.dof.focus_distance = (cam.location - Vector(PLACEMENT["poisson-globe"][:3])).length
        cam.data.dof.aperture_fstop = 3.5
        brume(scene)
        titre(cam)

        A.lumiere(scene, "Soleil", 3500, "FFF2DD", (-8, -10, 14), taille=8, cible=(0, 4, 0))
        A.lumiere(scene, "Contre-jour", 5000, "7FF3FF", (6, 22, 10), taille=10, cible=(0, 4, 0))
        A.lumiere(scene, "Rose", 1400, "FF9AC8", (12, -6, 1), taille=6, cible=(0, 4, 0))
        A.lumiere(scene, "Titre", 900, "FFFFFF", (0, -6, 10), taille=6, cible=(0, 4, 6))

        A.rendre(scene, sortie)
        return {"sortie": sortie}
    finally:
        vue.use_translate_new_dataname = traduire


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    dossier, image = os.path.abspath(args[0]), os.path.abspath(args[1])
    for nom, (clip, t) in POSES.items():
        bpy.ops.wm.open_mainfile(filepath=os.path.join(CREA, "persos", nom, f"{nom}.blend"))
        poser(nom, clip, t, dossier)
    bpy.ops.wm.read_homefile(use_empty=True)
    composer(dossier, image)


# ---------------------------------------------------------------------------
# 3. La couverture animée (fin de la vidéo de lancement)
# ---------------------------------------------------------------------------
def animer_fin(images=150, fps=30):
    """Anime la scène de couverture déjà construite (couverture.blend ouvert) : les coureurs rebondissent sur leur
    selle et se dandinent, les bulles montent, les poissons passent, les rayons ondulent, la caméra recule au début.
    Le titre est accroché à la caméra : il reste lisible et immobile dans l'image."""
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, images
    scene.render.fps = fps
    cam = scene.camera
    fin_cam = cam.location.copy()
    avant = (cam.matrix_world.to_quaternion() @ Vector((0, 0, -1))).normalized()

    def cle(obj, f, *chemins):
        for c in chemins:
            obj.keyframe_insert(c, frame=f)

    base = {o.name: (o.location.copy(), o.rotation_euler.copy()) for o in scene.objects}
    for k, nom in enumerate(PLACEMENT):
        obj = bpy.data.objects.get(nom)
        if obj is None:
            continue
        loc0, rot0 = base[nom]
        phase = k * 0.37
        for f in range(1, images + 1):
            t = (f - 1) / fps
            ph = 2 * math.pi * (t / 0.9 + phase)
            obj.location = loc0 + Vector((0.12 * math.sin(ph * 0.5), 0, 0.16 * math.sin(ph)))
            obj.rotation_euler = Euler((rot0.x + math.radians(2.5 * math.sin(ph + 0.8)), rot0.y + math.radians(4 * math.sin(ph * 0.5 + 1)),
                                        rot0.z + math.radians(3 * math.sin(ph * 0.5))))
            cle(obj, f, "location", "rotation_euler")
    for obj in scene.objects:
        nom = obj.name.split(".")[0]
        loc0, rot0 = base[obj.name]
        if nom in ("Bulle", "Bulle reflet"):
            obj.location = loc0
            cle(obj, 1, "location")
            obj.location = loc0 + Vector((0, 0, 0.7 * images / fps))
            cle(obj, images, "location")
        elif nom == "Poissons":
            obj.location = loc0
            cle(obj, 1, "location")
            obj.location = loc0 + Vector((3.0, 0, 0.4))
            cle(obj, images, "location")
        elif nom == "Rayon de lumiere":
            for f, a in ((1, -1.5), (images // 2, 1.5), (images, -1.0)):
                obj.rotation_euler = Euler((rot0.x, rot0.y + math.radians(a), rot0.z))
                cle(obj, f, "rotation_euler")
    # la caméra part de plus près et recule en ralentissant (1,4 s), puis dérive à peine
    recul = int(1.4 * fps)
    for f in range(1, images + 1):
        if f <= recul:
            u = (f - 1) / (recul - 1)
            u = 1 - (1 - u) ** 3
            cam.location = fin_cam + avant * 2.5 * (1 - u)
        else:
            cam.location = fin_cam - avant * 0.6 * (f - recul) / (images - recul)
        cle(cam, f, "location")
    for obj in scene.objects:
        if obj.animation_data and obj.animation_data.action:
            for courbe in _courbes(obj.animation_data.action):
                for p in courbe.keyframe_points:
                    p.interpolation = "LINEAR"
    return {"images": images}


def _courbes(action):
    """Courbes d'une action (Blender 5 : rangées dans des couches et des tranches)."""
    if hasattr(action, "fcurves") and len(getattr(action, "fcurves", [])):
        return list(action.fcurves)
    res = []
    for couche in getattr(action, "layers", []):
        for bande in couche.strips:
            for sac in getattr(bande, "channelbags", []):
                res.extend(sac.fcurves)
    return res


# Geste du jeu que chaque perso fait une fois pendant la fin animée, et à quelle image il commence
GESTES = {"poisson-globe": "Ulti", "crabe": "Capacite", "pieuvre": "Capacite", "poisson-clown": "Capacite",
          "blobfish": "Ulti", "huitre": "Ulti"}
DEBUT_GESTES = {"poisson-globe": 46, "crabe": 64, "pieuvre": 80, "poisson-clown": 94, "blobfish": 106, "huitre": 120}


def ranger_rig(nom, dossier):
    """Le perso riggé sur son seabob avec son animation « Rouler » du jeu, rangé dans <dossier>/<nom>_rig.blend.
    Le .blend du perso doit être ouvert (appel à part)."""
    vue = bpy.context.preferences.view
    traduire = vue.use_translate_new_dataname
    vue.use_translate_new_dataname = False
    try:
        arm, modele, perso = monter(nom)
        bpy.context.scene.render.fps, bpy.context.scene.render.fps_base = M.FPS, 1.0
        clips = {n: (d, f, bcl) for n, d, f, bcl in perso.clips()}
        geste = GESTES[nom]
        d, f, _bcl = clips[geste]
        action_geste = M.creer_clip(arm, perso, f"Geste {nom}", d, f, False)
        action = M.creer_clip(arm, perso, f"Rouler {nom}", M.ROULER, perso.rouler, True)
        arm.animation_data.action = action
        arm.name = arm.data.name = f"{nom} squelette"
        modele.name = modele.data.name = f"{nom} anime"
        os.makedirs(dossier, exist_ok=True)
        chemin = os.path.join(dossier, f"{nom}_rig.blend")
        bpy.data.libraries.write(chemin, {arm, modele, action, action_geste}, fake_user=True)
        return {"nom": nom, "os": len(arm.data.bones), "images": int(action.frame_end - action.frame_start)}
    finally:
        vue.use_translate_new_dataname = traduire


def remplacer_par_rigs(dossier, images=150):
    """Dans la scène de couverture ouverte : remplace chaque pose figée par le perso riggé qui joue « Rouler » en boucle
    (décalé d'un perso à l'autre), à la même place."""
    scene = bpy.context.scene
    scene.render.fps = 30
    m = bpy.data.materials.get("Coureur brillant") or materiau_brillant()
    for k, nom in enumerate(PLACEMENT):
        fige = bpy.data.objects.get(nom)
        if fige is None:
            continue
        mw = fige.matrix_world.copy()
        bpy.data.objects.remove(fige, do_unlink=True)
        with bpy.data.libraries.load(os.path.join(dossier, f"{nom}_rig.blend")) as (source, cible):
            cible.objects = [f"{nom} squelette", f"{nom} anime"]
            cible.actions = [f"Rouler {nom}", f"Geste {nom}"]
        arm, modele = cible.objects
        action, geste = cible.actions
        for o in (arm, modele):
            scene.collection.objects.link(o)
        modele.data.materials.clear()
        modele.data.materials.append(m)
        arm.matrix_world = mw
        arm.animation_data_create()
        arm.animation_data.action = None
        piste = arm.animation_data.nla_tracks.new()
        debut = 1 - int(k * 11) % 60          # chaque perso commence sa boucle à un autre moment
        bande = piste.strips.new(f"Rouler {nom}", debut, action)
        bande.repeat = (images - debut) / (action.frame_end - action.frame_start) + 1
        bande.extrapolation = "HOLD"
        # le geste passe par-dessus la boucle, avec un fondu de quelques images
        dessus = arm.animation_data.nla_tracks.new()
        g = dessus.strips.new(f"Geste {nom}", DEBUT_GESTES[nom], geste)
        g.blend_in, g.blend_out = 4, 6
        g.extrapolation = "NOTHING"
    return {"persos": len(PLACEMENT)}
