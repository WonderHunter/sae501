# -*- coding: utf-8 -*-
"""Le HUD de course de Bloub Bloub Racing, en fausse 3D, dans le style des onomatopées (onomatopees.py).

Tout est rendu dans Blender (Cycles, fond transparent) puis rangé dans un seul atlas, pour que Unity dessine tout le HUD
avec une seule texture :
  - les lettres et les chiffres (blancs, teintés par le jeu) : le HUD écrit n'importe quel texte avec (Texte3D.cs) ;
  - les places « 1er » à « 6e », chacune dans sa couleur (or, argent, bronze...) ;
  - la perle, les deux bulles des jauges (anneau + reflet de verre) ;
  - la tête de chaque perso façon autocollant (bord blanc et indigo), pour la mini-carte.

    blender -b --factory-startup -P outils/hud.py -- [<dossier de sortie>]

Par défaut : Assets/Plouf/Resources/Hud/Hud.png et Hud.json du projet Unity, et un aperçu dans crea/hud/atlas.png.
Environ 2 min.
"""
import json
import math
import os
import random
import sys
import tempfile

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import onomatopees as O  # noqa: E402

ICI = os.path.dirname(os.path.abspath(__file__))
UNITY = os.path.join(ICI, "..", "..", "sae501-unity-anatidae", "Assets", "Plouf")
CARACTERES = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!?'.,:/-()ÉÈÊÀÂÇÔÛÎx"
PX_LETTRES = 150                        # capitales de 84 px : nettes jusqu’aux gros messages du centre
INCLINAISON = (math.radians(-16), math.radians(-10), 0.0)   # comme les onomatopées : on voit le dessous et le côté droit
COTE_TEINTABLE = (0.5, 0.5, 0.56, 1.0)                      # côté des lettres blanches : gris, pour garder la teinte du jeu
RANGS = {1: "FFD21F", 2: "E2F1FF", 3: "FF9A4A", 4: "2EC8FF", 5: "A46BFF", 6: "FF6F91"}
PERSOS = {"globe": "poisson-globe", "clown": "poisson-clown", "pieuvre": "pieuvre",
          "crabe": "crabe", "blobfish": "blobfish", "huitre": "huitre"}
MEMBRES = ("Patte", "Bras", "Epaule", "Pince", "Doigt", "Nageoire", "Tentacule", "Langue")
TMP = tempfile.mkdtemp(prefix="hud_")


# ---------------------------------------------------------------------------------------------------------------
# photo et images
# ---------------------------------------------------------------------------------------------------------------
def photo(objets, nom, px, marge=0.06, echantillons=48, cadre=None):
    """Rend les objets vus de face (caméra orthographique au-dessus, vers -Z). Renvoie l'image (lignes du haut d'abord)
    et le cadre (lo, hi) en mètres, pour retrouver un point de la scène dans l'image."""
    if cadre is None:
        lo, hi = O.boite(objets)
        lo = lo - Vector((marge, marge, 0))
        hi = hi + Vector((marge, marge, 0))
    else:
        lo, hi = cadre
    sc = bpy.context.scene
    cam = sc.camera
    w, h = hi.x - lo.x, hi.y - lo.y
    cam.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, 30)
    cam.data.ortho_scale = max(w, h)
    cam.data.clip_end = 100
    sc.render.resolution_x = int(round(w * px))
    sc.render.resolution_y = int(round(h * px))
    sc.cycles.samples = echantillons
    sc.render.filepath = os.path.join(TMP, nom + ".png")
    bpy.ops.render.render(write_still=True)
    return lire(sc.render.filepath), (lo, hi)


def lire(chemin):
    im = bpy.data.images.load(chemin)
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(h, w, 4)[::-1].copy()


def ecrire(a, chemin):
    h, w = a.shape[:2]
    im = bpy.data.images.new("sortie", w, h, alpha=True)
    im.pixels.foreach_set(np.ascontiguousarray(a[::-1]).ravel())
    im.filepath_raw = chemin
    im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


def pixel(p, cadre, px):
    """Position (x depuis la gauche, y depuis le haut) d'un point de la scène dans l'image."""
    lo, hi = cadre
    return (p.x - lo.x) * px, (hi.y - p.y) * px


def dilater(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                out = np.maximum(out, np.roll(np.roll(m, dy, 0), dx, 1))
    return out


def adoucir(m):
    out = np.zeros_like(m)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            out += np.roll(np.roll(m, dy, 0), dx, 1)
    return out / 9


def autocollant(img, blanc, bord):
    """Bord blanc puis bord indigo tout autour de la silhouette, comme un autocollant."""
    pad = blanc + bord + 3
    img = np.pad(img, ((pad, pad), (pad, pad), (0, 0)))
    m = (img[..., 3] > 0.5).astype(np.float32)
    m1 = adoucir(dilater(m, blanc))
    m2 = adoucir(dilater(m, blanc + bord))
    out = np.zeros_like(img)
    indigo = np.array(O.lineaire(O.CONTOUR)[:3]) ** (1 / 2.2)
    out[..., :3] = indigo
    out[..., 3] = m2
    out[..., :3] = out[..., :3] * (1 - m1[..., None]) + m1[..., None]
    a = img[..., 3:4]
    out[..., :3] = img[..., :3] * a + out[..., :3] * (1 - a)
    out[..., 3] = np.maximum(out[..., 3], img[..., 3])
    return out


# ---------------------------------------------------------------------------------------------------------------
# lettres
# ---------------------------------------------------------------------------------------------------------------
def lettres():
    O.vider()
    O.scene_de_rendu()
    m_face = O.matiere("FFFFFF", COTE_TEINTABLE)
    m_contour = O.matiere(O.CONTOUR, None, brillant=False)
    poses = []
    for k, c in enumerate(CARACTERES):
        racine = O.vide("Glyphe", None, ((k % 10) * 1.8, -(k // 10) * 2.0, 0))
        o = O.lier(bpy.data.objects.new("Lettre", O.courbe_texte(c, 0.24)))
        o.data.materials.append(m_face)
        lo, hi = O.boite([o])
        o.parent = racine
        oc = O.lier(bpy.data.objects.new("Contour", O.courbe_texte(c, 0.24, 0.085)))
        oc.data.materials.append(m_contour)
        oc.parent = racine
        oc.location = (0.02, -0.03, -0.14)
        racine.rotation_euler = INCLINAISON
        poses.append((c, racine, o, oc, lo, hi))
    image, cadre = photo([p for q in poses for p in q[2:4]], "lettres", PX_LETTRES, echantillons=32)
    pieces = []
    cap = None
    for c, racine, o, oc, lo, hi in poses:
        blo, bhi = O.boite([o, oc])
        x0, y0 = pixel(Vector((blo.x, bhi.y, 0)), cadre, PX_LETTRES)
        x1, y1 = pixel(Vector((bhi.x, blo.y, 0)), cadre, PX_LETTRES)
        x0, y0 = int(math.floor(x0)) - 2, int(math.floor(y0)) - 2
        x1, y1 = int(math.ceil(x1)) + 2, int(math.ceil(y1)) + 2
        mw = racine.matrix_world
        gx, gy = pixel(mw @ Vector((lo.x, 0, 0.24)), cadre, PX_LETTRES)
        dx, _ = pixel(mw @ Vector((hi.x, 0, 0.24)), cadre, PX_LETTRES)
        if c == "H":
            _, haut = pixel(mw @ Vector((lo.x, hi.y, 0.24)), cadre, PX_LETTRES)
            cap = gy - haut
        pieces.append({"n": c, "img": image[y0:y1, x0:x1], "px": gx - x0, "py": gy - y0, "av": dx - gx})
    print("lettres :", len(pieces), "hauteur des capitales", round(cap, 1), "px", flush=True)
    return pieces, cap


# ---------------------------------------------------------------------------------------------------------------
# les places, la perle, les bulles
# ---------------------------------------------------------------------------------------------------------------
def rang(n):
    O.vider()
    O.scene_de_rendu()
    rng = random.Random(n)
    face = O.matiere(RANGS[n], "auto")
    contour = O.matiere(O.CONTOUR, None, brillant=False)
    racine = O.vide("Rang")
    objets = []
    x = 0.0
    for texte, k, y, angle in ((str(n), 1.0, 0.0, rng.uniform(-6, 4)), ("er" if n == 1 else "e", 0.5, 0.36, 8.0)):
        for c in texte:
            piv = O.vide("Pivot", racine)
            o = O.lier(bpy.data.objects.new("L", O.courbe_texte(c, 0.26)))
            o.data.materials.append(face)
            lo, hi = O.boite([o])
            o.parent = piv
            oc = O.lier(bpy.data.objects.new("C", O.courbe_texte(c, 0.26, 0.085 / k)))
            oc.data.materials.append(contour)
            oc.parent = piv
            oc.location = (0.02 / k, -0.03 / k, -0.1 / k)
            piv.location = (x - lo.x * k, y, 0)
            piv.scale = (k, k, k)
            piv.rotation_euler.z = math.radians(angle)
            x += (hi.x - lo.x) * k * 0.92 + 0.02
            objets += [o, oc]
    racine.rotation_euler = INCLINAISON
    image, _ = photo(objets, "rang%d" % n, 230)
    h, w = image.shape[:2]
    return {"n": "rang_%d" % n, "img": image, "px": w / 2, "py": h / 2, "av": 0}


def cercle(r, n=96):
    return [(r * math.cos(2 * math.pi * j / n), r * math.sin(2 * math.pi * j / n)) for j in range(n)]


def anneau_plat(nom, r0, r1, mat, z, epaisseur=0.05, biseau=0.03):
    cu = bpy.data.curves.new(nom, "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = epaisseur
    cu.bevel_depth = biseau
    for r in (r1, r0):
        sp = cu.splines.new("POLY")
        pts = cercle(r)
        sp.points.add(len(pts) - 1)
        for p, (x, y) in zip(sp.points, pts):
            p.co = (x, y, 0, 1)
        sp.use_cyclic_u = True
    o = O.lier(bpy.data.objects.new(nom, cu))
    o.location = (0, 0, z)
    cu.materials.append(mat)
    return o


def perle():
    O.vider()
    O.scene_de_rendu()
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=0.5)
    o = bpy.context.active_object
    bpy.ops.object.shade_smooth()
    m = bpy.data.materials.new("Nacre")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (1.0, 0.8, 0.9, 1)
    b.inputs["Roughness"].default_value = 0.2
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.05
    if "Thin Film Thickness" in b.inputs:            # reflets irisés de la nacre
        b.inputs["Thin Film Thickness"].default_value = 420
        b.inputs["Thin Film IOR"].default_value = 1.4
    o.data.materials.append(m)
    bord = O.poly_courbe("Bord", cercle(0.58), 0.05, 0.03, O.matiere(O.CONTOUR, None, brillant=False), -0.5)
    image, _ = photo([o, bord], "perle", 180)
    h, w = image.shape[:2]
    return {"n": "perle", "img": image, "px": w / 2, "py": h / 2, "av": 0}


def bulle(nom, couleur):
    """L'anneau d'une jauge (le jeu met le liquide dedans), et le reflet du verre à poser par-dessus."""
    O.vider()
    O.scene_de_rendu()
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.15, major_segments=96, minor_segments=24)
    tore = bpy.context.active_object
    tore.scale.z = 0.7
    bpy.ops.object.shade_smooth()
    tore.data.materials.append(O.matiere(couleur, "auto"))
    bord = anneau_plat("Bord", 0.8, 1.24, O.matiere(O.CONTOUR, None, brillant=False), -0.2)
    cadre = (Vector((-1.3, -1.3, 0)), Vector((1.3, 1.3, 0)))
    image, _ = photo([tore, bord], nom, 110, cadre=cadre)
    pieces = [{"n": nom, "img": image, "px": image.shape[1] / 2, "py": image.shape[0] / 2, "av": 0}]
    if nom == "bulle_capacite":
        # le reflet : un dôme de verre seul, rendu « verre transparent » (il ne reste que ses reflets)
        O.vider()
        O.scene_de_rendu()
        sc = bpy.context.scene
        sc.cycles.film_transparent_glass = True
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=0.86)
        dome = bpy.context.active_object
        dome.scale.z = 0.45
        bpy.ops.object.shade_smooth()
        verre = bpy.data.materials.new("Verre")
        verre.use_nodes = True
        nt = verre.node_tree
        nt.nodes.remove(nt.nodes["Principled BSDF"])
        g = nt.nodes.new("ShaderNodeBsdfGlass")
        g.inputs["Roughness"].default_value = 0.03
        g.inputs["IOR"].default_value = 1.45
        nt.links.new(g.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
        dome.data.materials.append(verre)
        image, _ = photo([dome], "reflet", 110, cadre=cadre, echantillons=96)
        sc.cycles.film_transparent_glass = False
        pieces.append({"n": "reflet", "img": image, "px": image.shape[1] / 2, "py": image.shape[0] / 2, "av": 0})
    return pieces


# ---------------------------------------------------------------------------------------------------------------
# les têtes (mini-carte)
# ---------------------------------------------------------------------------------------------------------------
def tete(cle):
    O.vider()
    O.scene_de_rendu()
    for a in list(bpy.data.armatures):
        bpy.data.armatures.remove(a)
    bpy.ops.import_scene.fbx(filepath=os.path.join(UNITY, "Modeles", "Coureurs", PERSOS[cle] + ".fbx"))
    arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
    me_obj = next(o for o in bpy.context.scene.objects if o.type == "MESH")
    # les os de la tête : tout ce qui descend du corps, sauf les membres
    garde = set()
    pile = [arm.data.bones["Corps"]]
    while pile:
        b = pile.pop()
        if not b.name.startswith(MEMBRES):
            garde.add(b.name)
            pile.extend(b.children)
    for mod in list(me_obj.modifiers):
        me_obj.modifiers.remove(mod)
    noms = {g.index: g.name for g in me_obj.vertex_groups}
    bm = bmesh.new()
    bm.from_mesh(me_obj.data)
    deform = bm.verts.layers.deform.active
    a_retirer = []
    for v in bm.verts:
        poids = v[deform] if deform else {}
        if not poids or noms[max(poids.items(), key=lambda kv: kv[1])[0]] not in garde:
            a_retirer.append(v)
    bmesh.ops.delete(bm, geom=a_retirer, context="VERTS")
    bm.to_mesh(me_obj.data)
    bm.free()
    bpy.data.objects.remove(arm, do_unlink=True)
    # couleurs cuites dans les sommets, vernies comme les lettres
    m = bpy.data.materials.new("Perso")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    nt.links.new(attr.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.35
    b.inputs["Coat Weight"].default_value = 0.4
    b.inputs["Coat Roughness"].default_value = 0.1
    me_obj.data.materials.clear()
    me_obj.data.materials.append(m)
    # de face (le perso regarde vers -Y), tourné de trois quarts vers la droite et vu un peu d'en haut
    piv = O.vide("Pivot")
    me_obj.parent = piv
    me_obj.rotation_euler = (math.radians(-90), 0, 0)
    piv.rotation_euler = (math.radians(-8 if cle == "crabe" else 12), math.radians(24), 0)
    image, _ = photo([me_obj], "tete_" + cle, 95, marge=0.04)
    image = autocollant(image, 7, 5)
    h, w = image.shape[:2]
    print("tête", cle, w, "x", h, flush=True)
    return {"n": "tete_" + cle, "img": image, "px": w / 2, "py": h / 2, "av": 0}


# ---------------------------------------------------------------------------------------------------------------
# l'atlas
# ---------------------------------------------------------------------------------------------------------------
def atlas(pieces, largeur=2048):
    """Rangement en étagères (les plus hautes d'abord) ; la hauteur est arrondie à une puissance de 2."""
    ordre = sorted(pieces, key=lambda p: -p["img"].shape[0])
    x = y = haut_etagere = 0
    places = []
    for p in ordre:
        h, w = p["img"].shape[:2]
        if x + w + 4 > largeur:
            x, y, haut_etagere = 0, y + haut_etagere + 4, 0
        places.append((p, x, y))
        x += w + 4
        haut_etagere = max(haut_etagere, h)
    total = y + haut_etagere
    hauteur = 1
    while hauteur < total:
        hauteur *= 2
    image = np.zeros((hauteur, largeur, 4), dtype=np.float32)
    infos = []
    for p, x, y in places:
        h, w = p["img"].shape[:2]
        image[y:y + h, x:x + w] = p["img"]
        # pour Unity : y depuis le bas, pivot en pixels depuis le coin bas gauche
        infos.append({"n": p["n"], "x": x, "y": hauteur - y - h, "w": w, "h": h,
                      "px": round(p["px"], 2), "py": round(h - p["py"], 2), "av": round(p["av"], 2)})
    return image, infos


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sortie = os.path.abspath(args[0] if args else os.path.join(UNITY, "Resources", "Hud"))
    os.makedirs(sortie, exist_ok=True)
    pieces, cap = lettres()
    for n in RANGS:
        pieces.append(rang(n))
    pieces.append(perle())
    pieces += bulle("bulle_capacite", "FFD21F")
    pieces += bulle("bulle_ulti", "FF5FA8")
    for cle in PERSOS:
        pieces.append(tete(cle))
    image, infos = atlas(pieces)
    ecrire(image, os.path.join(sortie, "Hud.png"))
    with open(os.path.join(sortie, "Hud.json"), "w", encoding="utf-8") as f:
        json.dump({"cap": round(cap, 2), "espace": round(0.3 * PX_LETTRES, 2), "pieces": infos}, f, ensure_ascii=False)
    # aperçu sur fond indigo
    apercu = os.path.join(ICI, "..", "hud")
    os.makedirs(apercu, exist_ok=True)
    fond = np.zeros_like(image)
    fond[..., :3] = np.array((0.18, 0.1, 0.38))
    fond[..., 3] = 1
    a = image[..., 3:4]
    fond[..., :3] = image[..., :3] * a + fond[..., :3] * (1 - a)
    ecrire(fond, os.path.join(apercu, "atlas.png"))
    print("atlas", image.shape[1], "x", image.shape[0], len(infos), "pièces ->", sortie, flush=True)


main()
