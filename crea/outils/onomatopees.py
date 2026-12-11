# -*- coding: utf-8 -*-
"""Onomatopées de Bloub Bloub Racing : une image par compétence et par ulti de chaque perso.

Des mots en 3D, gonflés et brillants comme des jouets (lettres arrondies, côtés plus foncés, gros contour indigo),
posés de travers, sur un nuage tout rond (compétence) ou un pétard à pointes (ulti), avec quelques étoiles, gouttes
et traits de vitesse autour. Rendu Cycles sur fond transparent (l'ombre portée est ajoutée par le jeu).
Le jeu les affiche telles quelles à côté du coureur (Scripts/Juice/Onomatopees.cs), au moment où il lance sa compétence
ou son ulti.

    blender -b --factory-startup -P outils/onomatopees.py -- [<dossier de sortie> [nom ...]]

Par défaut : toutes les bulles, dans Assets/Plouf/Resources/Onomatopees du projet Unity (environ 2 min). Les lettres ont la même taille d'une image à l'autre (PX pixels par mètre).
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

POLICE = r"C:\Windows\Fonts\COOPBL.TTF"   # bien grasse et toute ronde
PX = 120                                   # pixels par mètre (une lettre fait à peu près 1 m de haut)
CONTOUR = "1A0B4C"                         # indigo du jeu

# nom de l'image, mot (une espace = deux lignes), ulti ?, lettres, fond, intérieur du pétard, petites choses autour
BULLES = [
    ("globe_capacite", "POUF!", False, "FF9A1F", "FFFFFF", None, ["FFD21F", "31D4F0"]),
    ("globe_ulti", "PIOU PIOU!", True, "FFE53A", "FF4A2B", "FFFFFF", ["FFE53A", "31D4F0"]),
    ("clown_capacite", "FIOUUU!", False, "FF6A1F", "FFFFFF", None, ["31D4F0", "FFD21F"]),
    ("clown_ulti", "PSCHHHH!", True, "FFFFFF", "18AEEB", "B8F4FF", ["FFFFFF", "FFE53A"]),
    ("pieuvre_capacite", "FLAP FLAP!", False, "A44DFF", "FFFFFF", None, ["FF6FD8", "FFD21F"]),
    ("pieuvre_ulti", "POUF!", True, "FF7ADC", "7A3DF0", "FFE0F7", ["FFE53A", "FF7ADC"]),
    ("crabe_capacite", "CLIC CLAC!", False, "FF3B30", "FFFFFF", None, ["FFD21F", "31D4F0"]),
    ("crabe_ulti", "ZING!", True, "2EC8FF", "FF3B30", "FFFFFF", ["FFE53A", "2EC8FF"]),
    ("blobfish_capacite", "BLOB!", False, "FF5FA8", "FFFFFF", None, ["FF5FA8", "FFD21F"]),
    ("blobfish_ulti", "MWAAAH!", True, "FFFFFF", "FF3D7F", "FFC2DA", ["FFE53A", "FFFFFF"]),
    ("huitre_capacite", "CLAP!", False, "9A6BFF", "FFFFFF", None, ["FFD21F", "FF7ADC"]),
    ("huitre_ulti", "PTOU PTOU!", True, "FFE53A", "8E5BFF", "FFFFFF", ["FFE53A", "FF7ADC"]),
]


# ---------------------------------------------------------------------------------------------------------------
# couleurs et matières
# ---------------------------------------------------------------------------------------------------------------
def lineaire(h):
    h = h.lstrip("#")
    res = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        res.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*res, 1.0)


def plus_fonce(h, k=0.55):
    """Le côté d'un volume : plus foncé et un peu plus saturé ; le blanc tire vers le bleu clair."""
    r, g, b, _ = lineaire(h)
    if min(r, g, b) > 0.8:
        return (0.42, 0.62, 0.95, 1.0)
    m = max(r, g, b)
    return tuple(max(0.0, (c - (m - c) * 0.25)) * k for c in (r, g, b)) + (1.0,)


_mats = {}


def matiere(face, cote=None, brillant=True):
    """Plastique brillant : la couleur 'face' sur ce qui regarde la caméra, 'cote' sur les tranches."""
    cle = (face, cote, brillant)
    if cle in _mats:
        return _mats[cle]
    m = bpy.data.materials.new("M" + str(len(_mats)))
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.32 if brillant else 0.6
    if brillant:
        bsdf.inputs["Coat Weight"].default_value = 0.6
        bsdf.inputs["Coat Roughness"].default_value = 0.06
    fc = lineaire(face) if isinstance(face, str) else face
    if cote is None:
        bsdf.inputs["Base Color"].default_value = fc
    else:
        cc = plus_fonce(face) if cote == "auto" else (lineaire(cote) if isinstance(cote, str) else cote)
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        dot = nt.nodes.new("ShaderNodeVectorMath")
        dot.operation = "DOT_PRODUCT"
        nt.links.new(geo.outputs["Normal"], dot.inputs[0])
        nt.links.new(geo.outputs["Incoming"], dot.inputs[1])
        rng = nt.nodes.new("ShaderNodeMapRange")
        rng.interpolation_type = "SMOOTHSTEP"
        rng.inputs["From Min"].default_value = 0.35
        rng.inputs["From Max"].default_value = 0.8
        nt.links.new(dot.outputs["Value"], rng.inputs["Value"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs["A"].default_value = cc
        mix.inputs["B"].default_value = fc
        nt.links.new(rng.outputs["Result"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    _mats[cle] = m
    return m


# ---------------------------------------------------------------------------------------------------------------
# scène
# ---------------------------------------------------------------------------------------------------------------
def vider():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.curves, bpy.data.metaballs, bpy.data.meshes, bpy.data.lights, bpy.data.cameras):
        for d in list(coll):
            coll.remove(d)
    _mats.clear()
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)


def lier(o):
    bpy.context.scene.collection.objects.link(o)
    return o


def vide(nom, parent=None, loc=(0, 0, 0)):
    e = lier(bpy.data.objects.new(nom, None))
    e.parent = parent
    e.location = loc
    return e


def boite(objets):
    """Boîte englobante (monde) d'une liste d'objets, d'après leur maillage évalué."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for o in objets:
        if o.type not in {"FONT", "CURVE", "MESH", "META"}:
            continue
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        mw = ev.matrix_world
        for v in me.vertices:
            p = mw @ v.co
            lo = Vector(map(min, lo, p))
            hi = Vector(map(max, hi, p))
        ev.to_mesh_clear()
    return lo, hi


def scene_de_rendu():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 64
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.render.resolution_percentage = 100
    # ciel : blanc en haut, bleu-gris en bas (les reflets sur le vernis font le côté jouet)
    w = bpy.data.worlds.new("Ciel")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    vers01 = nt.nodes.new("ShaderNodeMapRange")
    vers01.inputs["From Min"].default_value = -1.0
    nt.links.new(sep.outputs["Y"], vers01.inputs["Value"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.55
    ramp.color_ramp.elements[0].color = (0.16, 0.2, 0.32, 1)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (1.7, 1.7, 1.75, 1)
    nt.links.new(vers01.outputs["Result"], ramp.inputs[0])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.9
    # soleil en haut à gauche, devant ; contre-jour en haut à droite
    for nom, force, rot, angle in (("Cle", 3.8, (math.radians(38), math.radians(-28), 0), 0.25),
                                   ("Contre", 1.6, (math.radians(-55), math.radians(40), 0), 0.15)):
        l = bpy.data.lights.new(nom, "SUN")
        l.energy = force
        l.angle = angle
        o = lier(bpy.data.objects.new(nom, l))
        o.rotation_euler = rot
    cam = lier(bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera")))
    cam.data.type = "ORTHO"
    sc.camera = cam
    return cam


# ---------------------------------------------------------------------------------------------------------------
# le mot
# ---------------------------------------------------------------------------------------------------------------
_police = None


def courbe_texte(c, epaisseur, decalage=0.0):
    global _police
    if _police is None:
        _police = bpy.data.fonts.load(POLICE)
    cu = bpy.data.curves.new("L", "FONT")
    cu.body = c
    cu.font = _police
    cu.size = 1.0
    cu.align_x = "LEFT"
    cu.align_y = "BOTTOM_BASELINE"
    cu.extrude = epaisseur
    cu.bevel_depth = 0.055
    cu.bevel_resolution = 5
    cu.offset = decalage - 0.05      # le biseau pousse vers l'extérieur : sans ça il bouche les trous (A, P, B...)
    return cu


def mot(texte, face, rng):
    """Les lettres une à une, de travers, sur une vague, et leur contour indigo derrière. Rend l'objet parent du mot."""
    racine = vide("Mot")
    m_face = matiere(face, "auto")
    m_contour = matiere(CONTOUR, None, brillant=False)
    lignes = texte.split(" ")
    y_ligne = 0.0
    tout = []
    for n, ligne in enumerate(lignes):
        x = 0.42 * n          # la 2e ligne part un peu plus à droite
        phase = rng.uniform(0, 6.28)
        for i, c in enumerate(ligne):
            cu = courbe_texte(c, 0.24)
            o = lier(bpy.data.objects.new("Lettre", cu))
            lo, hi = boite([o])
            larg, haut = hi.x - lo.x, hi.y - lo.y
            k = 1.0 + 0.05 * math.sin(i * 1.7 + phase) + (0.12 if i == 0 else 0.0) + (0.08 if c == "!" else 0.0)
            centre = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, 0))
            piv = vide("Pivot", racine, (x + larg * k / 2, y_ligne + centre.y * k + 0.05 * math.sin(i * 2.1 + phase), 0))
            piv.rotation_euler.z = math.radians((6 if i % 2 else -5) * rng.uniform(0.5, 1.2) + (10 if c == "!" else 0))
            piv.scale = (k, k, k)
            o.parent = piv
            o.location = -centre
            o.data.materials.append(m_face)
            # contour : la même lettre, élargie, derrière
            cc = courbe_texte(c, 0.24, 0.085)
            oc = lier(bpy.data.objects.new("Contour", cc))
            oc.parent = piv
            oc.location = -centre + Vector((0.02, -0.03, -0.14))
            oc.data.materials.append(m_contour)
            tout += [o, oc]
            x += larg * k * 0.9 + 0.02
        y_ligne -= 0.98
    # le mot entier, un peu de biais pour voir l'épaisseur des lettres (dessous et côté droit)
    lo, hi = boite(tout)
    milieu = (lo + hi) / 2
    for piv in racine.children:
        piv.location -= Vector((milieu.x, milieu.y, 0))
    racine.rotation_euler = (math.radians(-16), math.radians(-10), math.radians(rng.uniform(-6, 4)))
    racine.location = (0, 0, 0.3)
    return racine, tout


# ---------------------------------------------------------------------------------------------------------------
# le fond : nuage (compétence) ou pétard (ulti)
# ---------------------------------------------------------------------------------------------------------------
def nuage(a, b, couleur, rng, z=0.0):
    """Nuage festonné : des bosses rondes autour d'une ellipse, gonflé par un gros biseau, bordé d'indigo."""
    per = math.pi * (3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b)))
    n = max(7, int(per / 1.05))
    hauts = [rng.uniform(0.28, 0.42) for _ in range(n)]
    decale = rng.uniform(0, 1)
    pts = []
    for j in range(n * 16):
        u = j / 16 + decale
        bosse = int(u) % n
        t = 2 * math.pi * u / n
        c, s = math.cos(t), math.sin(t)
        nrm = Vector((c / a, s / b)).normalized()
        x = math.sin(math.pi * u)            # creux arrondis entre les bosses (sinon le contour fait des pointes)
        h = hauts[bosse] * ((math.sqrt(x * x + 0.04) - 0.2) / (math.sqrt(1.04) - 0.2)) ** 0.6
        pts.append((a * c + nrm.x * h, b * s + nrm.y * h))
    dessus = poly_courbe("Nuage", pts, 0.06, 0.16, matiere(couleur, "auto"), z)
    contour = poly_courbe("NuageContour", pts, 0.05, 0.12, matiere(CONTOUR, None, brillant=False), z - 0.24, 0.1)
    return [dessus, contour]


def poly_courbe(nom, points, epaisseur, biseau, mat, z, decalage=0.0):
    cu = bpy.data.curves.new(nom, "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = epaisseur
    cu.bevel_depth = biseau
    cu.bevel_resolution = 4
    cu.offset = decalage
    sp = cu.splines.new("POLY")
    sp.points.add(len(points) - 1)
    for p, (x, y) in zip(sp.points, points):
        p.co = (x, y, 0, 1)
    sp.use_cyclic_u = True
    o = lier(bpy.data.objects.new(nom, cu))
    o.location = (0, 0, z)
    cu.materials.append(mat)
    return o


def etoile_points(a, b, n, longueur, rng, creux=1.0):
    pts = []
    for j in range(2 * n):
        t = 2 * math.pi * (j + rng.uniform(-0.2, 0.2)) / (2 * n)
        c, s = math.cos(t), math.sin(t)
        x, y = a * c * creux, b * s * creux
        if j % 2 == 0:
            nrm = Vector((c / a, s / b)).normalized()
            l = longueur * rng.uniform(0.65, 1.15)
            x, y = x + nrm.x * l, y + nrm.y * l
        pts.append((x, y))
    return pts


def petard(a, b, couleur, interieur, rng, z=0.0):
    """Pétard à pointes irrégulières, en deux couches (couleur dehors, plus clair dedans), bordé d'indigo."""
    n = rng.randint(13, 16)
    pts = etoile_points(a, b, n, 0.7, rng)
    dehors = poly_courbe("Petard", pts, 0.12, 0.07, matiere(couleur, "auto"), z)
    contour = poly_courbe("PetardContour", pts, 0.1, 0.05, matiere(CONTOUR, None, brillant=False), z - 0.2, 0.1)
    pts2 = etoile_points(a * 0.8, b * 0.74, n + 2, 0.4, rng)
    dedans = poly_courbe("PetardDedans", pts2, 0.08, 0.05, matiere(interieur, "auto"), z + 0.16)
    return [dehors, contour, dedans]


# ---------------------------------------------------------------------------------------------------------------
# petites choses autour
# ---------------------------------------------------------------------------------------------------------------
def petite_etoile(x, y, r, couleur, rng, z):
    pts = []
    for j in range(10):
        t = math.pi / 2 + 2 * math.pi * j / 10
        rr = r if j % 2 == 0 else r * 0.45
        pts.append((rr * math.cos(t), rr * math.sin(t)))
    o = poly_courbe("Etoile", pts, 0.08, 0.05, matiere(couleur, "auto"), z)
    o.location = (x, y, z)
    o.rotation_euler.z = rng.uniform(-0.5, 0.5)
    oc = poly_courbe("EtoileContour", pts, 0.06, 0.03, matiere(CONTOUR, None, brillant=False), z - 0.12, 0.055)
    oc.location = (x, y, z - 0.12)
    oc.rotation_euler.z = o.rotation_euler.z
    return [o, oc]


def goutte(x, y, r, angle, couleur, z):
    """Goutte d'eau : une boule étirée en pointe vers le centre."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=r, location=(x, y, z))
    o = bpy.context.active_object
    for v in o.data.vertices:
        if v.co.y > 0:
            v.co.y *= 1.0 + 1.6 * (v.co.y / r) ** 1.5
            v.co.x *= 1.0 - 0.75 * (v.co.y / (2.6 * r))
    o.rotation_euler.z = angle - math.pi / 2
    o.scale.z = 0.6
    bpy.ops.object.shade_smooth()
    o.data.materials.append(matiere(couleur, "auto"))
    return [o]


def trait(x, y, longueur, angle, couleur, z):
    """Trait de vitesse : une gélule aplatie, dans l'axe 'angle'."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.1, location=(x, y, z))
    o = bpy.context.active_object
    o.scale = (longueur / 0.2, 1.0, 0.6)
    o.rotation_euler.z = angle
    bpy.ops.object.shade_smooth()
    o.data.materials.append(matiere(couleur, None))
    return [o]


def bouffee(x, y, r, couleur, z):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=r, location=(x, y, z))
    o = bpy.context.active_object
    o.scale.z = 0.5
    bpy.ops.object.shade_smooth()
    o.data.materials.append(matiere(couleur, "auto"))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=r + 0.07, location=(x + 0.02, y - 0.03, z - 0.12))
    oc = bpy.context.active_object
    oc.scale.z = 0.5
    bpy.ops.object.shade_smooth()
    oc.data.materials.append(matiere(CONTOUR, None, brillant=False))
    return [o, oc]


def autour(a, b, ulti, accents, rng, z):
    """Étoiles, gouttes ou traits de vitesse, chacun à sa place autour du bord (ils ne se chevauchent pas)."""
    objets = []

    def bord(angle, marge):
        t = math.radians(angle + rng.uniform(-12, 12))
        return t, (a + marge) * math.cos(t), (b + marge) * math.sin(t)

    for angle in ((38, 215, -62) if ulti else (35, 200)):
        t, x, y = bord(angle, 0.3)
        objets += petite_etoile(x, y, rng.uniform(0.27, 0.36), accents[0], rng, z + 0.3)
    if ulti:
        # traits de vitesse qui partent du pétard
        for angle in (160, 188, 8):
            t, _, _ = bord(angle, 0)
            d = Vector((math.cos(t), math.sin(t)))
            l = rng.uniform(0.6, 0.85)
            p = Vector(((a + 0.6) * d.x, (b + 0.5) * d.y)) + d * (l / 2)
            objets += trait(p.x, p.y, l, t, accents[1], z + 0.25)
    else:
        # gouttes qui giclent et deux bouffées qui s'en vont en bas à gauche
        for angle in (100, -12):
            t, x, y = bord(angle, 0.38)
            objets += goutte(x, y, 0.15, t, accents[1], z + 0.2)
        objets += bouffee(-a * 0.7, -b - 0.42, 0.24, "FFFFFF", z - 0.1)
        objets += bouffee(-a * 0.88, -b - 0.78, 0.15, "FFFFFF", z - 0.1)
    return objets


# ---------------------------------------------------------------------------------------------------------------
def bulle(nom, texte, ulti, lettres, fond, interieur, accents, sortie):
    vider()
    cam = scene_de_rendu()
    rng = random.Random(nom)
    racine, lettres_obj = mot(texte, lettres, rng)
    lo, hi = boite(lettres_obj)
    a = (hi.x - lo.x) / 2 + (0.02 if ulti else 0.0)
    b = (hi.y - lo.y) / 2 + (0.3 if ulti else 0.08)
    cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
    fond_obj = petard(a, b, fond, interieur, rng, -0.35) if ulti else nuage(a, b, fond, rng, -0.35)
    autour_obj = autour(a, b, ulti, accents, rng, -0.15)
    for o in fond_obj + autour_obj:
        if o.parent is None:
            o.location.x += cx
            o.location.y += cy
    lo, hi = boite(lettres_obj + fond_obj + autour_obj)
    marge = 0.08
    lo -= Vector((marge, marge, 0))
    hi += Vector((marge, marge, 0))
    w, h = hi.x - lo.x, hi.y - lo.y
    cam.location = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, 30)
    cam.data.ortho_scale = max(w, h)
    cam.data.clip_end = 100
    sc = bpy.context.scene
    sc.render.resolution_x = int(round(w * PX))
    sc.render.resolution_y = int(round(h * PX))
    sc.render.filepath = os.path.join(sortie, nom + ".png")
    bpy.ops.render.render(write_still=True)
    print("bulle", nom, sc.render.resolution_x, "x", sc.render.resolution_y)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    sortie = os.path.abspath(args[0] if args else os.path.join(os.path.dirname(__file__), "..", "..",
                                                               "sae501-unity-anatidae", "Assets", "Plouf", "Resources", "Onomatopees"))
    os.makedirs(sortie, exist_ok=True)
    noms = set(args[1:])
    for b in BULLES:
        if not noms or b[0] in noms:
            bulle(*b, sortie)


if __name__ == "__main__":   # hud.py se sert de ses fonctions sans tout rendre
    main()
