# Affiche « le peloton fonce vers nous » : caméra et persos placés comme sur promo/affiche_course/reference.png (2026-12-10).
# Poisson-globe en gros plan au centre, poisson-clown à gauche, pieuvre en haut à gauche, blobfish et crabe en haut
# à droite, huître en bas à droite. Seulement la caméra et les persos : le décor et le compositing se font à la main.
#
# Les persos sont ceux du jeu (persos de la page 3D, FBX du projet Unity), en deux temps (par le MCP Blender) :
#   1. poser(nom) pour chaque perso : importe le FBX, fige la pose « Rouler » et la range dans poses/<nom>.blend ;
#   2. read_homefile(use_empty=True) (appel à part), puis composer() : charge les poses, place la caméra, cale chaque
#      perso sur son cadre de la référence (caler) et enregistre promo/affiche_course/affiche_course.blend.
import math
import os
import sys

import bpy
from mathutils import Euler, Vector

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import atelier as A  # noqa: E402
import couverture as C  # noqa: E402

CREA = os.path.dirname(ICI)
DOSSIER = os.path.join(CREA, "promo", "affiche_course")
COUREURS = os.path.join(os.path.dirname(CREA), "sae501-unity-anatidae", "Assets", "Plouf", "Modeles", "Coureurs")

# Instant de l'animation « Rouler » (en secondes) figé pour chaque perso
POSES = {"poisson-globe": 0.35, "poisson-clown": 1.1, "pieuvre": 0.6, "blobfish": 1.5, "crabe": 0.2, "huitre": 0.9}


def poser(nom, dossier=os.path.join(DOSSIER, "poses")):
    """Importe <Coureurs>/<nom>.fbx (perso + scooter, squelette, 4 animations), le met dans la pose « Rouler » à
    POSES[nom] s et range le maillage figé dans <dossier>/<nom>.blend. Vide la scène avant."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)
    win = bpy.context.window_manager.windows[0]
    zone = next((z for z in win.screen.areas if z.type == "VIEW_3D"), win.screen.areas[0])
    with bpy.context.temp_override(window=win, area=zone, screen=win.screen):  # l'import FBX a besoin d'une fenêtre
        bpy.ops.import_scene.fbx(filepath=os.path.join(COUREURS, f"{nom}.fbx"))
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    modele = next(o for o in bpy.data.objects if o.type == "MESH")
    modele.name = f"{nom} (fbx)"  # libère le nom pour la pose
    arm.animation_data.action = next(a for a in bpy.data.actions if a.name.endswith("Rouler"))
    scene = bpy.context.scene
    scene.render.fps = 30
    scene.frame_set(1 + round(POSES[nom] * 30))
    dg = bpy.context.evaluated_depsgraph_get()
    donnees = bpy.data.meshes.new_from_object(modele.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    donnees.name = nom
    pose = bpy.data.objects.new(nom, donnees)
    scene.collection.objects.link(pose)
    pose.matrix_world = modele.matrix_world.copy()
    os.makedirs(dossier, exist_ok=True)
    chemin = os.path.join(dossier, f"{nom}.blend")
    bpy.data.libraries.write(chemin, {pose}, fake_user=True)
    return {"nom": nom, "triangles": sum(len(p.vertices) - 2 for p in donnees.polygons), "fichier": chemin}


# ---------------------------------------------------------------------------
# 2. La scène : seulement la caméra et les 6 persos, placés comme sur la référence (le reste se fait à la main)
# ---------------------------------------------------------------------------
REFERENCE = os.path.join(DOSSIER, "reference.png")

# Cadre de chaque perso (avec son scooter) dans l'image de référence, en fraction de l'image :
# (gauche, haut, droite, bas), mesuré sur reference.png (1672x941)
CIBLES = {
    "poisson-globe": (0.242, 0.260, 0.637, 1.000),
    "poisson-clown": (0.072, 0.186, 0.284, 0.606),
    "pieuvre": (0.206, 0.074, 0.404, 0.383),
    "blobfish": (0.523, 0.159, 0.694, 0.468),
    "crabe": (0.697, 0.207, 0.939, 0.500),
    "huitre": (0.652, 0.457, 0.882, 0.861),
}
# Orientation relevée sur la référence, en degrés : (lacet, tangage, roulis). Le lacet suit le VISAGE (presque tous
# regardent la caméra ; le globe et le clown tournent la tête vers la droite de l'image), 0 = face caméra, > 0 = vers
# la droite de l'image ; tangage > 0 : le nez plonge (on voit le dessus du scooter) ; roulis > 0 : penché vers la
# droite de l'image (le guidon descend vers la droite)
ORIENTATIONS = {
    "poisson-globe": (8, 8, 12),
    "poisson-clown": (12, 5, -5),
    "pieuvre": (0, 6, 12),
    "blobfish": (-10, 5, 8),
    "crabe": (-10, 5, 5),
    "huitre": (-15, 6, 10),
}
CAMERA = {"position": (0.6, -10.0, 1.6), "tangage": 7.0, "roulis": -3.0, "focale": 30}
# Positions trouvées par caler() pour que chaque perso tombe sur son cadre (refaire caler() si on change la caméra)
PLACEMENT = {
    "poisson-globe": (0.23, -4.70, 0.62),
    "poisson-clown": (-3.47, 0.46, 1.49),
    "pieuvre": (-2.80, 4.15, 2.57),
    "blobfish": (2.41, 1.71, 2.32),
    "crabe": (6.06, 4.20, 1.62),
    "huitre": (4.34, 0.00, 0.13),
}


def charger(dossier, nom, m):
    with bpy.data.libraries.load(os.path.join(dossier, f"{nom}.blend")) as (source, cible):
        cible.objects = [nom]
    obj = cible.objects[0]
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.clear()
    obj.data.materials.append(m)
    obj.location = PLACEMENT[nom]
    lacet, tangage, roulis = ORIENTATIONS[nom]
    obj.rotation_euler = Euler((math.radians(tangage), math.radians(roulis), math.radians(lacet)))  # tangage, roulis, puis cap
    return obj


def camera(scene):
    donnees = bpy.data.cameras.new("Camera")
    donnees.lens = CAMERA["focale"]
    cam = bpy.data.objects.new("Camera", donnees)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = CAMERA["position"]
    cam.rotation_euler = Euler((math.radians(90 - CAMERA["tangage"]), 0, 0))
    cam.rotation_euler.rotate_axis("Z", math.radians(CAMERA["roulis"]))
    # la référence en fond de la vue caméra (visible dans le viewport, pas au rendu)
    if os.path.exists(REFERENCE):
        donnees.show_background_images = True
        fond = donnees.background_images.new()
        fond.image = bpy.data.images.load(REFERENCE, check_existing=True)
        fond.alpha = 0.5
        fond.display_depth = "FRONT"
        fond.frame_method = "FIT"
    return cam


def cadre(scene, cam, obj):
    """Cadre du perso à l'écran (gauche, haut, droite, bas) en fraction de l'image."""
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    vs, mw = obj.data.vertices, obj.matrix_world
    pts = [world_to_camera_view(scene, cam, mw @ vs[i].co) for i in range(0, len(vs), 5)]
    return min(p.x for p in pts), 1 - max(p.y for p in pts), max(p.x for p in pts), 1 - min(p.y for p in pts)


def caler(iterations=80):
    """Déplace chaque perso (sans le tourner ni le grossir) jusqu'à ce que son cadre à l'écran tombe sur sa cible :
    la hauteur du cadre donne la distance, son centre la direction. Renvoie les positions et l'écart restant."""
    scene = bpy.context.scene
    cam = scene.camera
    bpy.context.view_layer.update()  # sinon la matrice d'une caméra qu'on vient de créer est encore l'identité
    q = cam.matrix_world.to_quaternion()
    avant, droite, haut = q @ Vector((0, 0, -1)), q @ Vector((1, 0, 0)), q @ Vector((0, 1, 0))
    demi_l = 0.5 * cam.data.sensor_width / cam.data.lens
    rapport = scene.render.resolution_y / scene.render.resolution_x
    res = {}
    for nom, (tx0, ty0, tx1, ty1) in CIBLES.items():
        obj = next(o for o in scene.objects if o.name.startswith(nom) and o.type == "MESH")
        for _ in range(iterations):
            x0, y0, x1, y1 = cadre(scene, cam, obj)
            rel = obj.location - cam.location
            prof = rel.dot(avant)
            # un cadre coupé par le bord de l'image ne donne pas la vraie hauteur : on prend la largeur à la place
            if ty1 >= 0.999 or y1 >= 0.999:
                facteur = ((x1 - x0) / (tx1 - tx0)) ** 0.7
            else:
                facteur = ((y1 - y0) / (ty1 - ty0)) ** 0.7
            nprof = prof * facteur
            lv = 2 * nprof * demi_l
            dx = ((tx0 + tx1) - (x0 + x1)) / 2
            dy = (max(ty0, 0) - y0) if ty1 >= 0.999 else ((ty0 + ty1) - (y0 + y1)) / 2
            obj.location = (cam.location + avant * nprof + droite * (rel.dot(droite) * facteur + dx * lv * 0.8)
                            + haut * (rel.dot(haut) * facteur - dy * lv * rapport * 0.8))
        x0, y0, x1, y1 = cadre(scene, cam, obj)
        res[nom] = {"position": [round(c, 2) for c in obj.location],
                    "ecart": round(max(abs(x0 - tx0), abs(y0 - ty0), abs(x1 - tx1), abs(min(y1, 1) - ty1)), 3)}
    return res


def composer(dossier_poses=os.path.join(DOSSIER, "poses"), fichier=os.path.join(DOSSIER, "affiche_course.blend"),
             largeur=1920, hauteur=1080, recaler=True):
    """La scène doit être vide (bpy.ops.wm.read_homefile(use_empty=True) dans un appel à part).
    Caméra + 6 persos (matériau brillant du jeu) + 2 lumières neutres pour y voir clair ; enregistre le .blend."""
    vue = bpy.context.preferences.view
    traduire = vue.use_translate_new_dataname
    vue.use_translate_new_dataname = False
    try:
        scene = bpy.context.scene
        A.reglages(scene, largeur, hauteur)
        m = C.materiau_brillant()
        coureurs = [charger(dossier_poses, nom, m) for nom in CIBLES]
        cam = camera(scene)
        positions = caler() if recaler else {}
        A.lumiere(scene, "Cle", 3000, "FFFFFF", (-6, -12, 12), taille=10, cible=(0, 0, 1))
        A.lumiere(scene, "Contre", 2500, "FFFFFF", (4, 18, 10), taille=10, cible=(0, 0, 1))
        monde = bpy.data.worlds.new("Neutre")
        scene.world = monde
        monde.use_nodes = True
        monde.node_tree.nodes["Background"].inputs["Color"].default_value = (0.35, 0.55, 0.75, 1)
        globe = next(o for o in coureurs if o.name.startswith("poisson-globe"))
        cam.data.dof.focus_distance = (cam.location - globe.matrix_world.translation).length
        os.makedirs(os.path.dirname(fichier), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=fichier)
        return {"fichier": fichier, "positions": positions}
    finally:
        vue.use_translate_new_dataname = traduire
