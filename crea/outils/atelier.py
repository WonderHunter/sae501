# Outils communs pour modéliser et rendre les persos (Blender 4.2+ / 5.x)
# Chaque objet créé reçoit l'étiquette du perso en cours (obj["perso"]) : on peut ainsi
# compter ses triangles, le cacher, ou le déplacer en bloc pour la photo de groupe.
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

# --- Palette du moodboard ---
JAUNE, ORANGE = "FFE500", "FF9400"
VIOLET, VIOLET_FONCE, INDIGO = "884AEB", "48238A", "1A0B4C"
BLEU, CYAN, CYAN_CLAIR = "2379AE", "0FCFFE", "C5FAFE"

PERSO = "perso"


def debut(nom):
    """Les objets créés ensuite appartiennent à ce perso."""
    global PERSO
    PERSO = nom


# ---------------------------------------------------------------------------
# Matériaux
# ---------------------------------------------------------------------------
def couleur(hexa):
    """Couleur hexa (sRGB) -> valeur linéaire attendue par Blender."""
    c = [int(hexa[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


def _entree(noeud, noms, valeur):
    for nom in noms:
        if nom in noeud.inputs:
            noeud.inputs[nom].default_value = valeur
            return


def _bsdf(m):
    return m.node_tree.nodes.get("Principled BSDF") or m.node_tree.nodes.new("ShaderNodeBsdfPrincipled")


def materiau(nom, hexa, rugosite=0.4, vernis=0.4, alpha=1.0, emission=0.0):
    m = bpy.data.materials.new(nom)
    try:
        m.use_nodes = True
    except Exception:
        pass
    p = _bsdf(m)
    p.inputs["Base Color"].default_value = couleur(hexa)
    p.inputs["Roughness"].default_value = rugosite
    _entree(p, ["Coat Weight", "Clearcoat"], vernis)
    _entree(p, ["Coat Roughness", "Clearcoat Roughness"], 0.12)
    if emission > 0:
        _entree(p, ["Emission Color", "Emission"], couleur(hexa))
        _entree(p, ["Emission Strength"], emission)
    if alpha < 1.0:
        p.inputs["Alpha"].default_value = alpha
        for attribut, valeur in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
            try:
                setattr(m, attribut, valeur)
                break
            except Exception:
                pass
    return m


def _rampe(arbre, etapes, constant=False):
    rampe = arbre.nodes.new("ShaderNodeValToRGB")
    rampe.color_ramp.interpolation = "CONSTANT" if constant else "LINEAR"
    elements = rampe.color_ramp.elements
    elements[0].position, elements[0].color = etapes[0][0], couleur(etapes[0][1])
    elements[1].position, elements[1].color = etapes[1][0], couleur(etapes[1][1])
    for position, hexa in etapes[2:]:
        elements.new(position).color = couleur(hexa)
    return rampe


def degrade(nom, axe, etapes, rugosite=0.4, vernis=0.4, constant=False, plage=(-1.0, 1.0)):
    """Couleur qui change le long d'un axe de l'objet (X, Y ou Z) : etapes = [(position 0..1, hexa), ...]."""
    m = materiau(nom, etapes[0][1], rugosite, vernis)
    arbre, p = m.node_tree, _bsdf(m)
    coord = arbre.nodes.new("ShaderNodeTexCoord")
    xyz = arbre.nodes.new("ShaderNodeSeparateXYZ")
    conversion = arbre.nodes.new("ShaderNodeMapRange")
    conversion.inputs["From Min"].default_value, conversion.inputs["From Max"].default_value = plage
    rampe = _rampe(arbre, etapes, constant)
    arbre.links.new(coord.outputs["Object"], xyz.inputs[0])
    arbre.links.new(xyz.outputs[axe], conversion.inputs["Value"])
    arbre.links.new(conversion.outputs["Result"], rampe.inputs["Fac"])
    arbre.links.new(rampe.outputs["Color"], p.inputs["Base Color"])
    return m


def bordure(nom, hexa, hexa_bord, seuil=0.7, rugosite=0.4, vernis=0.4):
    """Couleur avec un liseré sombre sur les bords (nageoires du poisson-clown)."""
    m = materiau(nom, hexa, rugosite, vernis)
    arbre, p = m.node_tree, _bsdf(m)
    poids = arbre.nodes.new("ShaderNodeLayerWeight")
    poids.inputs["Blend"].default_value = 0.5
    rampe = _rampe(arbre, [(0.0, hexa), (seuil, hexa_bord)], constant=True)
    arbre.links.new(poids.outputs["Facing"], rampe.inputs["Fac"])
    arbre.links.new(rampe.outputs["Color"], p.inputs["Base Color"])
    return m


def nacre(nom, hexa, reflet1, reflet2, rugosite=0.15):
    """Couleur qui change selon l'angle de vue : reflets irisés de la nacre et des perles."""
    m = materiau(nom, hexa, rugosite, vernis=1.0)
    arbre, p = m.node_tree, _bsdf(m)
    poids = arbre.nodes.new("ShaderNodeLayerWeight")
    poids.inputs["Blend"].default_value = 0.4
    rampe = _rampe(arbre, [(0.0, hexa), (0.55, reflet1), (0.9, reflet2)])
    arbre.links.new(poids.outputs["Facing"], rampe.inputs["Fac"])
    arbre.links.new(rampe.outputs["Color"], p.inputs["Base Color"])
    return m


def coquille(nom, hexa_clair, hexa_fonce):
    """Extérieur de coquille avec des stries de croissance en relief."""
    m = materiau(nom, hexa_clair, rugosite=0.55, vernis=0.25)
    arbre, p = m.node_tree, _bsdf(m)
    coord = arbre.nodes.new("ShaderNodeTexCoord")
    stries = arbre.nodes.new("ShaderNodeTexWave")
    stries.wave_type = "RINGS"
    stries.inputs["Scale"].default_value = 2.2
    stries.inputs["Distortion"].default_value = 3.0
    rampe = _rampe(arbre, [(0.0, hexa_fonce), (1.0, hexa_clair)])
    relief = arbre.nodes.new("ShaderNodeBump")
    relief.inputs["Strength"].default_value = 0.4
    arbre.links.new(coord.outputs["Object"], stries.inputs["Vector"])
    arbre.links.new(stries.outputs["Fac"], rampe.inputs["Fac"])
    arbre.links.new(rampe.outputs["Color"], p.inputs["Base Color"])
    arbre.links.new(stries.outputs["Fac"], relief.inputs["Height"])
    arbre.links.new(relief.outputs["Normal"], p.inputs["Normal"])
    return m


_reflets = {}


def reflet():
    """Blanc lumineux des reflets dans les yeux (partagé)."""
    if "m" not in _reflets or _reflets["m"].name not in bpy.data.materials:
        _reflets["m"] = materiau("Reflets", "FFFFFF", emission=3.0)
    return _reflets["m"]


# ---------------------------------------------------------------------------
# Formes
# ---------------------------------------------------------------------------
def _finir(obj, nom, mat, lisse=True, decor=False):
    obj.name = nom
    if mat is not None:
        obj.data.materials.append(mat)
    if obj.type == "MESH":
        for poly in obj.data.polygons:
            poly.use_smooth = lisse
    obj["perso"] = "decor" if decor else PERSO
    return obj


def _actif():
    return bpy.context.view_layer.objects.active


def orienter(obj, avant, haut=None):
    """Aligne l'axe Z local sur 'avant' (et l'axe Y local vers 'haut' si donné)."""
    z = Vector(avant).normalized()
    obj.rotation_mode = "QUATERNION"
    if haut is None:
        obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(z)
        return
    y = Vector(haut) - z * Vector(haut).dot(z)
    y.normalize()
    x = y.cross(z)
    obj.rotation_quaternion = Matrix((x, y, z)).transposed().to_quaternion()


def _placer(obj, rotation, direction, haut, echelle):
    if direction is not None:
        orienter(obj, direction, haut)
    elif rotation is not None:
        obj.rotation_euler = [math.radians(a) for a in rotation]
    obj.scale = echelle
    return obj


def sphere(nom, mat, position, rayon=1.0, echelle=(1, 1, 1), rotation=None, direction=None, haut=None,
           segments=24, anneaux=12, decor=False):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=anneaux, radius=rayon, location=position)
    return _placer(_finir(_actif(), nom, mat, decor=decor), rotation, direction, haut, echelle)


def tore(nom, mat, position, grand, petit, direction=None, haut=None, rotation=None, echelle=(1, 1, 1), segments=(32, 8)):
    bpy.ops.mesh.primitive_torus_add(major_segments=segments[0], minor_segments=segments[1],
                                     major_radius=grand, minor_radius=petit, location=position)
    return _placer(_finir(_actif(), nom, mat), rotation, direction, haut, echelle)


def cylindre(nom, mat, position, rayon, hauteur, direction=None, haut=None, rotation=None, echelle=(1, 1, 1), sommets=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=sommets, radius=rayon, depth=hauteur, location=position)
    return _placer(_finir(_actif(), nom, mat), rotation, direction, haut, echelle)


def disque(nom, mat, position, rayon, direction, haut=None, echelle=(1, 1, 1), sommets=16):
    bpy.ops.mesh.primitive_circle_add(vertices=sommets, radius=rayon, fill_type="NGON", location=position)
    return _placer(_finir(_actif(), nom, mat, lisse=False), None, direction, haut, echelle)


def segment(nom, mat, a, b, rayon, rayon_fin=None, sommets=12):
    """Cylindre (ou cône si rayon_fin) entre deux points : bras, pattes, tiges des yeux..."""
    a, b = Vector(a), Vector(b)
    if rayon_fin is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=sommets, radius=rayon, depth=(b - a).length, location=(a + b) / 2)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=sommets, radius1=rayon, radius2=rayon_fin, depth=(b - a).length,
                                        location=(a + b) / 2)
    obj = _finir(_actif(), nom, mat)
    orienter(obj, b - a)
    return obj


def fuseau(nom, mat, a, b, largeur, epaisseur, plat=(0, 0, 1), depassement=0.0, segments=24, anneaux=12, decor=False):
    """Ellipsoïde allongé de a à b (nageoire tendue, aileron, doigt de pince...) ; 'plat' = normale de sa face plate."""
    a, b = Vector(a), Vector(b)
    u = (b - a).normalized()
    n = Vector(plat) - u * Vector(plat).dot(u)
    if n.length < 1e-3:
        n = Vector((0, 0, 1)) - u * u.z if abs(u.z) < 0.9 else Vector((1, 0, 0)) - u * u.x
    n.normalize()
    # axe local Y = longueur, X = épaisseur (normale du plat), Z = largeur
    return sphere(nom, mat, (a + b) / 2, 1.0, echelle=(epaisseur, (b - a).length / 2 + depassement, largeur),
                  direction=n.cross(u), haut=u, segments=segments, anneaux=anneaux, decor=decor)


def arc(nom, mat, centre, avant, rayon, epaisseur, moitie="bas", haut=(0, 0, 1), echelle=(1, 1, 1)):
    """Demi-anneau tourné vers 'avant' : moitie="bas" donne un sourire, moitie="haut" une moue ou un sourcil."""
    bpy.ops.mesh.primitive_torus_add(major_segments=32, minor_segments=8, major_radius=rayon, minor_radius=epaisseur,
                                     location=centre)
    obj = _finir(_actif(), nom, mat)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    garder_haut = moitie == "haut"
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.y < -1e-4 if garder_haut else v.co.y > 1e-4)], context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()
    orienter(obj, avant, haut)
    obj.scale = echelle
    return obj


def coupe(nom, materiaux, centre, echelle, moitie="bas", epaisseur=0.05):
    """Demi-ellipsoïde creuse avec une épaisseur : extérieur = 1er matériau, intérieur = 2e (valves de l'huître)."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.0, location=centre)
    obj = _finir(_actif(), nom, materiaux[0])
    for m in materiaux[1:]:
        obj.data.materials.append(m)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    garder_bas = moitie == "bas"
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.z > 1e-4 if garder_bas else v.co.z < -1e-4)], context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.scale = echelle
    epaisseur_mod = obj.modifiers.new("Epaisseur", "SOLIDIFY")
    epaisseur_mod.thickness = epaisseur
    epaisseur_mod.offset = -1
    epaisseur_mod.material_offset = 1
    epaisseur_mod.material_offset_rim = 1
    return obj


def demi_sphere(nom, mat, centre, rayon, avant, haut=(0, 0, 1)):
    """Calotte (moitié haute d'une sphère), orientée : paupières, casquettes..."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=rayon, location=centre)
    obj = _finir(_actif(), nom, mat)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-4], context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()
    for poly in obj.data.polygons:
        poly.use_smooth = True
    # l'axe Z local (le haut de la calotte) pointe vers 'haut', l'axe Y local vers l'arrière
    orienter(obj, haut, haut=-Vector(avant))
    return obj


def tube(nom, mat, points, rayons, resolution=6):
    """Tube lisse qui passe par des points, avec un rayon par point (tentacules)."""
    courbe = bpy.data.curves.new(nom, "CURVE")
    courbe.dimensions = "3D"
    courbe.resolution_u = resolution
    courbe.bevel_depth = 1.0
    courbe.bevel_resolution = 3
    courbe.use_fill_caps = True
    trace = courbe.splines.new("BEZIER")
    trace.bezier_points.add(len(points) - 1)
    for point, position, rayon in zip(trace.bezier_points, points, rayons):
        point.co = position
        point.radius = rayon
        point.handle_left_type = point.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(nom, courbe)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(mat)
    obj["perso"] = PERSO
    return obj


def maillage(nom, bm, mat, lisse=True):
    """Objet à partir d'un bmesh construit à la main (piquants...)."""
    donnees = bpy.data.meshes.new(nom)
    bm.to_mesh(donnees)
    bm.free()
    obj = bpy.data.objects.new(nom, donnees)
    bpy.context.scene.collection.objects.link(obj)
    return _finir(obj, nom, mat, lisse=lisse)


def vide(nom, position):
    obj = bpy.data.objects.new(nom, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = position
    obj["perso"] = PERSO
    return obj


def attacher(enfants, parent):
    """Accroche des objets à un parent sans les déplacer (charnière de l'huître...)."""
    bpy.context.view_layer.update()
    for enfant in enfants:
        monde = enfant.matrix_world.copy()
        enfant.parent = parent
        enfant.matrix_world = monde


def deformer(obj, fonction):
    """Déforme le maillage d'un objet : fonction(position locale) -> nouvelle position locale."""
    for v in obj.data.vertices:
        v.co = fonction(v.co.copy())
    obj.data.update()


def sur(obj, direction, enfoncement=0.0, depuis=None):
    """Point de la surface d'un objet (lancer de rayon depuis son centre, ou depuis 'depuis') dans une direction."""
    bpy.context.view_layer.update()
    monde = obj.matrix_world
    inverse = monde.inverted()
    origine = Vector(depuis) if depuis is not None else monde.translation.copy()
    d = Vector(direction).normalized()
    touche, position, _normale, _face = obj.ray_cast(inverse @ origine, (inverse.to_3x3() @ d).normalized())
    if not touche:
        return origine
    return monde @ position - d * enfoncement


def surface(centre, echelle, direction, enfoncement=0.0):
    """Point de la surface d'une sphère déformée (centre, échelle) dans une direction donnée."""
    d = Vector(direction).normalized()
    t = 1.0 / math.sqrt(sum((d[i] / echelle[i]) ** 2 for i in range(3)))
    return Vector(centre) + d * (t - enfoncement)


def oeil(centre, avant, rayon, blanc, pupille, regard=(0, 0, 0), taille_pupille=0.55):
    """Oeil façon Fall Guys : globe blanc, grosse pupille sombre et petit reflet."""
    avant = Vector(avant).normalized()
    sphere("Oeil", blanc, centre, rayon)
    vise = (avant + Vector(regard)).normalized()
    rayon_pupille = rayon * taille_pupille
    p = sphere("Pupille", pupille, Vector(centre) + vise * rayon * 0.82, rayon_pupille, direction=vise)
    p.scale = (1, 1, 0.5)
    sphere("Reflet", reflet(), p.location + vise * rayon_pupille * 0.3 + Vector((-0.3, 0, 0.35)) * rayon_pupille,
           rayon_pupille * 0.3, segments=12, anneaux=6)
    return p


# ---------------------------------------------------------------------------
# Scène, décor et rendu
# ---------------------------------------------------------------------------
def nouvelle_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _reflets.clear()
    return bpy.context.scene


def fond_marin(scene):
    """Fond en dégradé bleu vu par la caméra, éclairage ambiant bleu doux."""
    monde = bpy.data.worlds.new("Fond marin")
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
    conversion.inputs["From Min"].default_value, conversion.inputs["From Max"].default_value = -0.45, 0.1
    rampe = _rampe(arbre, [(0.0, "0B2F66"), (0.5, BLEU), (1.0, "3FD6FF")])
    arbre.links.new(coord.outputs["Generated"], xyz.inputs[0])
    arbre.links.new(xyz.outputs["Z"], conversion.inputs["Value"])
    arbre.links.new(conversion.outputs["Result"], rampe.inputs["Fac"])
    arbre.links.new(rampe.outputs["Color"], fond_camera.inputs["Color"])
    fond_lumiere.inputs["Color"].default_value = couleur("5AA9D6")
    fond_lumiere.inputs["Strength"].default_value = 0.9
    arbre.links.new(chemin.outputs["Is Camera Ray"], melange.inputs["Fac"])
    arbre.links.new(fond_lumiere.outputs["Background"], melange.inputs[1])
    arbre.links.new(fond_camera.outputs["Background"], melange.inputs[2])
    arbre.links.new(melange.outputs["Shader"], sortie.inputs["Surface"])


def lumiere(scene, nom, energie, hexa, position, taille=3.0, cible=(0, 0, 0)):
    donnees = bpy.data.lights.new(nom, "AREA")
    donnees.energy = energie
    donnees.color = couleur(hexa)[:3]
    donnees.size = taille
    obj = bpy.data.objects.new(nom, donnees)
    scene.collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (Vector(cible) - Vector(position)).to_track_quat("-Z", "Y").to_euler()
    return obj


def lumieres(scene, largeur=1.0):
    lumiere(scene, "Principale", 900 * largeur, "FFF2DD", (-3.5 * largeur, -4.0, 4.5), taille=4 * largeur)
    lumiere(scene, "Contre-jour", 1200 * largeur, "7FF3FF", (3.0 * largeur, 3.5, 2.5), taille=3 * largeur)
    lumiere(scene, "Remplissage", 250 * largeur, "FFD9F2", (4.0 * largeur, -3.0, 0.5), taille=4 * largeur)


def podium(position=(0, 0), rayon=1.45):
    x, y = position
    m_bas = materiau("Podium", VIOLET_FONCE, rugosite=0.35, vernis=0.5)
    m_dessus = materiau("Podium dessus", VIOLET, rugosite=0.35, vernis=0.5)
    m_anneau = materiau("Podium anneau", JAUNE, rugosite=0.3, vernis=0.6)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=rayon, depth=0.32, location=(x, y, -1.6))
    _finir(_actif(), "Podium", m_bas, decor=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=rayon * 0.9, depth=0.02, location=(x, y, -1.43))
    _finir(_actif(), "Podium dessus", m_dessus, decor=True)
    bpy.ops.mesh.primitive_torus_add(major_segments=64, minor_segments=8, major_radius=rayon, minor_radius=0.07,
                                     location=(x, y, -1.44))
    _finir(_actif(), "Podium anneau", m_anneau, decor=True)


def bulles(nombre, graine, zone, eviter, eloignement):
    """Bulles décoratives, loin des points 'eviter'."""
    m_bulle = materiau("Bulles", CYAN_CLAIR, rugosite=0.05, vernis=1.0, alpha=0.3)
    hasard = random.Random(graine)
    (x0, x1), (y0, y1), (z0, z1) = zone
    for _ in range(nombre):
        for _essai in range(200):
            position = Vector((hasard.uniform(x0, x1), hasard.uniform(y0, y1), hasard.uniform(z0, z1)))
            if all((position - Vector(p)).length > eloignement for p in eviter):
                break
        rayon = hasard.uniform(0.04, 0.15)
        sphere("Bulle", m_bulle, position, rayon, segments=16, anneaux=8, decor=True)
        sphere("Bulle reflet", reflet(), position + Vector((-0.3, -0.5, 0.45)).normalized() * rayon * 0.75,
               rayon * 0.22, segments=8, anneaux=4, decor=True)


def etiquette(texte, position, taille=0.45, hexa=JAUNE):
    """Nom en 3D devant un podium (photo de groupe)."""
    courbe = bpy.data.curves.new(texte, "FONT")
    courbe.body = texte
    courbe.size = taille
    courbe.align_x = "CENTER"
    courbe.extrude = 0.03
    try:
        courbe.font = bpy.data.fonts.load("C:/Windows/Fonts/seguibl.ttf", check_existing=True)
    except Exception:
        pass
    obj = bpy.data.objects.new(texte, courbe)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = position
    obj.rotation_euler = (math.radians(90), 0, 0)
    obj.data.materials.append(materiau("Etiquette", hexa, emission=0.6))
    obj["perso"] = "decor"
    return obj


def camera(scene, cible, direction, distance, focale=40):
    donnees = bpy.data.cameras.new("Camera")
    donnees.lens = focale
    obj = bpy.data.objects.new("Camera", donnees)
    scene.collection.objects.link(obj)
    obj.location = Vector(cible) + Vector(direction).normalized() * distance
    obj.rotation_euler = (Vector(cible) - obj.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = obj
    return obj


def survol(scene, cam, points, cibles, n):
    """Caméra de drone animée sur n images (comme l'intro d'une course) : position sur une courbe de Bézier
    à 4 points, regard qui glisse de cibles[0] à cibles[1], départ et arrivée en douceur."""
    p0, p1, p2, p3 = (Vector(p) for p in points)
    c0, c1 = Vector(cibles[0]), Vector(cibles[1])
    cam.rotation_mode = "QUATERNION"
    precedent = None
    for f in range(n):
        u = f / max(1, n - 1)
        u = u * u * (3 - 2 * u)
        a = 1 - u
        pos = a ** 3 * p0 + 3 * a * a * u * p1 + 3 * a * u * u * p2 + u ** 3 * p3
        q = (c0.lerp(c1, u) - pos).to_track_quat("-Z", "Y")
        if precedent is not None and precedent.dot(q) < 0:
            q.negate()
        precedent = q
        cam.location, cam.rotation_quaternion = pos, q
        cam.keyframe_insert("location", frame=f + 1)
        cam.keyframe_insert("rotation_quaternion", frame=f + 1)
    scene.frame_start, scene.frame_end = 1, n


def reglages(scene, largeur, hauteur):
    for moteur in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        try:
            scene.render.engine = moteur
            break
        except TypeError:
            continue
    try:
        scene.eevee.taa_render_samples = 64
        scene.eevee.use_raytracing = True
    except Exception:
        pass
    try:
        scene.view_settings.view_transform = "Standard"
        scene.view_settings.look = "Medium High Contrast"
    except Exception:
        pass
    scene.render.resolution_x, scene.render.resolution_y = largeur, hauteur
    scene.render.image_settings.file_format = "PNG"


def rendre(scene, fichier):
    scene.render.filepath = fichier
    bpy.ops.render.render(write_still=True)
    print("RENDU OK", fichier)


def triangles(scene, nom):
    """Nombre de triangles du perso (modificateurs et courbes compris)."""
    graphe = bpy.context.evaluated_depsgraph_get()
    total = 0
    for obj in scene.objects:
        if obj.get("perso") == nom and obj.type in ("MESH", "CURVE"):
            evalue = obj.evaluated_get(graphe)
            donnees = evalue.to_mesh()
            total += sum(len(p.vertices) - 2 for p in donnees.polygons)
            evalue.to_mesh_clear()
    return total


def regrouper(scene, nom, position):
    """Déplace tout le perso d'un bloc (photo de groupe)."""
    groupe = bpy.data.objects.new(nom, None)
    scene.collection.objects.link(groupe)
    attacher([o for o in scene.objects if o.get("perso") == nom and o.parent is None], groupe)
    groupe.location = position
    return groupe


def vues(scene, cam, dossier, centre=(0, 0, 0), echelle=3.3):
    """Vues de face, de profil et de dos 3/4 (orthographiques, sans décor, lumière côté caméra)."""
    for obj in scene.objects:
        if obj.type == "LIGHT" or obj.get("perso") == "decor":
            obj.hide_render = True
    eclairage = bpy.data.objects.new("Lumiere vue", bpy.data.lights.new("Lumiere vue", "AREA"))
    eclairage.data.energy, eclairage.data.size = 650, 6
    scene.collection.objects.link(eclairage)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = echelle
    scene.render.resolution_x = scene.render.resolution_y = 900
    centre = Vector(centre)
    for nom, direction in (("face", (0, -1, 0)), ("profil", (1, 0, 0)), ("dos", (0.55, 0.8, 0.15))):
        d = Vector(direction).normalized()
        cam.location = centre + d * 10
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        eclairage.location = centre + d * 5 + Vector((0, 0, 2.5))
        eclairage.rotation_euler = (centre - eclairage.location).to_track_quat("-Z", "Y").to_euler()
        rendre(scene, f"{dossier}/vue_{nom}.png")
