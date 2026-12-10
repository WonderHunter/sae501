# Export des modèles vers le projet Unity : FBX, couleurs cuites dans les sommets, un seul matériau par objet.
#   (les coureurs animés s'exportent avec animer.py, plus avec ce script)
# Le niveau s'exporte depuis son propre script : niveau_lagon.py -- <dossier> export
#
# Pourquoi cuire les couleurs : les matériaux procéduraux de Blender (dégradés, nacre...) ne passent pas en FBX.
# On calcule la couleur de chaque sommet (canal alpha = force de l'émission) et Unity n'a besoin que d'un shader
# "couleurs des sommets" : un seul matériau, donc un seul appel de dessin par objet.
import math
import os
import sys

import bmesh
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atelier as A  # noqa: E402

NOM_MATERIAU = "Plouf"


# ---------------------------------------------------------------------------
# Couleur d'un matériau
# ---------------------------------------------------------------------------
def _source(entree):
    return entree.links[0].from_node if entree.is_linked else None


def _constante(c):
    c = tuple(c[:3])
    return lambda co: c


def couleur_materiau(m):
    """(fonction position locale -> couleur linéaire, émission 0..1, transparent ?)"""
    if m is None or m.node_tree is None:
        return _constante((0.8, 0.8, 0.8)), 0.0, False
    noeuds = m.node_tree.nodes
    p = next((n for n in noeuds if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    if p is None:
        e = next((n for n in noeuds if n.bl_idname == "ShaderNodeEmission"), None)
        if e is not None:
            return _constante(e.inputs["Color"].default_value), 1.0, False
        return _constante((0.8, 0.8, 0.8)), 0.0, True  # volume, rayon de lumière...
    transparent = (not p.inputs["Alpha"].is_linked) and p.inputs["Alpha"].default_value < 0.4
    force = 0.0 if p.inputs["Emission Strength"].is_linked else p.inputs["Emission Strength"].default_value
    emission = min(1.0, force / 4.0)
    base = p.inputs["Base Color"]
    src = _source(base)
    if src is None:
        return _constante(base.default_value), emission, transparent
    if src.bl_idname == "ShaderNodeValToRGB":
        rampe = src.color_ramp
        plage = _source(src.inputs["Fac"])
        if plage is not None and plage.bl_idname == "ShaderNodeMapRange":
            xyz = _source(plage.inputs["Value"])
            if xyz is not None and xyz.bl_idname == "ShaderNodeSeparateXYZ":
                axe = "XYZ".index(plage.inputs["Value"].links[0].from_socket.name)
                a, b = plage.inputs["From Min"].default_value, plage.inputs["From Max"].default_value
                return (lambda co: tuple(rampe.evaluate(min(1.0, max(0.0, (co[axe] - a) / (b - a))))[:3])), emission, transparent
        return _constante(rampe.evaluate(0.55)), emission, transparent
    if src.bl_idname == "ShaderNodeTexChecker":
        return _constante(src.inputs["Color1"].default_value), emission, transparent
    return _constante(base.default_value), emission, transparent


# ---------------------------------------------------------------------------
# Préparation d'un objet
# ---------------------------------------------------------------------------
def en_maillage(objets):
    """Courbes, textes et modificateurs -> maillages simples."""
    bpy.ops.object.select_all(action="DESELECT")
    a_convertir = [o for o in objets if o.type in ("CURVE", "FONT") or (o.type == "MESH" and o.modifiers)]
    for o in a_convertir:
        o.select_set(True)
    if a_convertir:
        bpy.context.view_layer.objects.active = a_convertir[0]
        bpy.ops.object.convert(target="MESH")
    return [o for o in bpy.context.scene.objects if o in objets or o.name in {x.name for x in objets}]


def cuire(obj):
    """Écrit la couleur de chaque coin de face dans l'attribut 'Col' et retire les faces transparentes."""
    me = obj.data
    infos = [couleur_materiau(m) for m in me.materials] or [(_constante((0.8, 0.8, 0.8)), 0.0, False)]
    # faces transparentes (bulles, verres) : on les enlève
    a_retirer = [p.index for p in me.polygons if infos[min(p.material_index, len(infos) - 1)][2]]
    if a_retirer:
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in a_retirer], context="FACES")
        bm.to_mesh(me)
        bm.free()
    if "Col" in me.color_attributes:
        me.color_attributes.remove(me.color_attributes["Col"])
    attr = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    valeurs = [0.0] * (len(me.loops) * 4)
    sommets = me.vertices
    boucles = me.loops
    for p in me.polygons:
        fonction, emission, _t = infos[min(p.material_index, len(infos) - 1)]
        for li in p.loop_indices:
            c = fonction(sommets[boucles[li].vertex_index].co)
            valeurs[li * 4:li * 4 + 4] = (c[0], c[1], c[2], emission)
    attr.data.foreach_set("color", valeurs)
    ecrire_matieres(obj)


# Profondeur sous l'eau (pour les caustiques du jeu) : fonction (x, y, z) du monde -> mètres sous la surface (0 au sec).
# Réglée par le script du niveau avant l'export ; None : rien sous l'eau.
PROFONDEUR = None


def ecrire_matieres(obj):
    """Calques de coordonnées pour le shader Plouf/Decor du jeu :
    0 « UV » : coordonnées de texture des faces qui en ont (carreaux, tuyaux, briques) ;
    1 « Lightmap » : refait par Unity (éclairage précalculé) ;
    2 « Matiere » : u = n° de la matière (outils/textures.py) + 32 si la face a des coordonnées, v = profondeur sous l'eau."""
    import numpy as np
    import textures as T
    me = obj.data
    nf, nl = len(me.polygons), len(me.loops)
    if nf == 0:
        return
    noms = [l.name for l in me.uv_layers]
    premier = "UV" if "UV" in noms else (noms[0] if noms else None)
    for nom in noms:
        if nom != premier:
            me.uv_layers.remove(me.uv_layers[nom])
    if premier is None:
        me.uv_layers.new(name="UV")
    else:
        me.uv_layers[premier].name = "UV"
    index = np.array([T.INDEX.get((m.get("matiere") if m is not None else None) or "defaut", 0) for m in me.materials] or [0])
    mi = np.empty(nf, dtype=np.int64)
    me.polygons.foreach_get("material_index", mi)
    code = index[np.minimum(mi, len(index) - 1)]
    a = me.attributes.get("Avec UV")
    if a is not None and a.domain == "FACE":
        avec = np.zeros(nf, dtype=bool)
        a.data.foreach_get("value", avec)
        code = code + 32 * avec
    total = np.empty(nf, dtype=np.int64)
    me.polygons.foreach_get("loop_total", total)
    code_boucle = np.repeat(code, total).astype(np.float32)
    prof = np.zeros(nl, dtype=np.float32)
    if PROFONDEUR is not None:
        sommets_boucle = np.empty(nl, dtype=np.int64)
        me.loops.foreach_get("vertex_index", sommets_boucle)
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        mw = np.array(obj.matrix_world)
        co = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        par_sommet = np.array([PROFONDEUR(x, y, z) for x, y, z in co], dtype=np.float32)
        prof = par_sommet[sommets_boucle]
    me.uv_layers.new(name="Lightmap")
    calque = me.uv_layers.new(name="Matiere")
    calque.data.foreach_set("uv", np.stack([code_boucle, prof], axis=1).ravel())


def un_seul_materiau(obj):
    m = bpy.data.materials.get(NOM_MATERIAU) or bpy.data.materials.new(NOM_MATERIAU)
    obj.data.materials.clear()
    obj.data.materials.append(m)


def souder(obj, angle=40.0):
    """Soude les sommets confondus (chaque face d'un Lot a les siens) et rend vives les arêtes de plus de 'angle' degrés :
    tuyaux et cuvette vraiment lisses, boîtes nettes, et des morceaux d'un seul tenant pour les lightmaps du jeu."""
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    limite = math.radians(angle)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > limite:
            e.smooth = False
    bm.to_mesh(me)
    bm.free()


def uv_lightmap(objets, angle=60.0, marge=0.012):
    """Coordonnées des lightmaps (calque « Lightmap ») : projection intelligente objet par objet, sur les sommets soudés
    (les carreaux d'un mur forment un seul morceau). Unity ne les recalcule pas (il couperait à chaque carreau)."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objets:
        me = o.data
        if o.type != "MESH" or "Lightmap" not in me.uv_layers or len(me.polygons) == 0:
            continue
        actif = me.uv_layers.active_index
        me.uv_layers.active = me.uv_layers["Lightmap"]
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=marge, area_weight=0.0,
                                 correct_aspect=True, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode="OBJECT")
        o.select_set(False)
        me.uv_layers.active_index = actif


def preparer(objets):
    """Convertit, soude, cuit les couleurs, met un seul matériau. Renvoie les maillages prêts."""
    objets = en_maillage(objets)
    prets = []
    for o in objets:
        if o.type != "MESH" or len(o.data.polygons) == 0:
            continue
        souder(o)
        cuire(o)
        if len(o.data.polygons) == 0:
            continue
        un_seul_materiau(o)
        prets.append(o)
    return prets


def fusionner(objets, nom):
    """Applique les transformations et fusionne en un seul objet dont l'origine est l'origine du monde."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objets:
        o.parent = None
        o.select_set(True)
    bpy.context.view_layer.objects.active = objets[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    if len(objets) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = obj.data.name = nom
    return obj


def decouper(objets, taille=80.0, minimum=4000):
    """
    Découpe les gros objets (plus de 'minimum' triangles) en carreaux de 'taille' m vus de dessus.
    Unity ne dessine que les objets que la caméra voit : un seul objet « Coraux » qui couvre tout le circuit
    est dessiné en entier dès qu'un bout est visible ; en carreaux, seuls ceux devant la caméra le sont.
    Les normales d'origine sont gardées (pas de raccord visible entre deux carreaux), les couleurs aussi.
    Les carreaux s'appellent « <nom> #<n> ». Renvoie la nouvelle liste d'objets.
    """
    import numpy as np
    res = []
    for o in objets:
        me = o.data
        nf = len(me.polygons)
        if o.type != "MESH" or nf == 0:
            res.append(o)
            continue
        total = np.empty(nf, dtype=np.int64)
        me.polygons.foreach_get("loop_total", total)
        if int((total - 2).sum()) < minimum:
            res.append(o)
            continue
        nl, nv = len(me.loops), len(me.vertices)
        debut = np.empty(nf, dtype=np.int64)
        me.polygons.foreach_get("loop_start", debut)
        lisse = np.empty(nf, dtype=bool)
        me.polygons.foreach_get("use_smooth", lisse)
        centres = np.empty(nf * 3)
        me.polygons.foreach_get("center", centres)
        sommets_boucle = np.empty(nl, dtype=np.int64)
        me.loops.foreach_get("vertex_index", sommets_boucle)
        co = np.empty(nv * 3)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        normales = np.empty(nl * 3)
        me.corner_normals.foreach_get("vector", normales)
        normales = normales.reshape(-1, 3)
        attr = me.color_attributes.get("Col")
        couleurs, par_sommet = None, False
        if attr is not None:
            par_sommet = attr.domain == "POINT"
            couleurs = np.empty((nv if par_sommet else nl) * 4, dtype=np.float32)
            attr.data.foreach_get("color", couleurs)
            couleurs = couleurs.reshape(-1, 4)
        calques_uv = []
        for calque in me.uv_layers:
            uv = np.empty(nl * 2, dtype=np.float32)
            calque.data.foreach_get("uv", uv)
            calques_uv.append((calque.name, uv.reshape(-1, 2)))

        mw = np.array(o.matrix_world)
        centres = centres.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        cles = np.floor(centres[:, :2] / taille).astype(np.int64)
        _uniques, carreau = np.unique(cles, axis=0, return_inverse=True)
        carreau = carreau.ravel()
        face_de_boucle = np.repeat(np.arange(nf), total)   # les boucles sont rangées face par face

        for t in range(int(carreau.max()) + 1):
            faces = np.nonzero(carreau == t)[0]
            if len(faces) == 0:
                continue
            boucles = np.nonzero(carreau[face_de_boucle] == t)[0]
            utilises, nouvel_index = np.unique(sommets_boucle[boucles], return_inverse=True)
            m = bpy.data.meshes.new(f"{o.name} #{t}")
            m.vertices.add(len(utilises))
            m.vertices.foreach_set("co", co[utilises].ravel())
            m.loops.add(len(boucles))
            m.loops.foreach_set("vertex_index", nouvel_index.ravel())
            m.polygons.add(len(faces))
            nb = total[faces]
            m.polygons.foreach_set("loop_start", np.concatenate(([0], np.cumsum(nb)[:-1])))
            m.polygons.foreach_set("loop_total", nb)
            m.polygons.foreach_set("use_smooth", lisse[faces])
            m.update(calc_edges=True)
            if couleurs is not None:
                a = m.color_attributes.new("Col", "FLOAT_COLOR", "POINT" if par_sommet else "CORNER")
                a.data.foreach_set("color", (couleurs[utilises] if par_sommet else couleurs[boucles]).ravel())
                m.color_attributes.active_color = a
            for nom, uv in calques_uv:
                m.uv_layers.new(name=nom, do_init=False).data.foreach_set("uv", uv[boucles].ravel())
            m.normals_split_custom_set([tuple(n) for n in normales[boucles]])
            for mat in me.materials:
                m.materials.append(mat)
            obj = bpy.data.objects.new(m.name, m)
            bpy.context.scene.collection.objects.link(obj)
            obj.matrix_world = o.matrix_world
            res.append(obj)
        bpy.data.objects.remove(o, do_unlink=True)
    return res


def triangles(objets):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objets)


def exporter_fbx(objets, chemin):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objets:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objets[0]
    bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True, object_types={"MESH"}, apply_scale_options="FBX_SCALE_ALL",
                             bake_space_transform=True, axis_forward="-Z", axis_up="Y", colors_type="SRGB",
                             mesh_smooth_type="FACE", use_mesh_modifiers=True, add_leaf_bones=False, bake_anim=False)
    print(f"FBX {chemin} : {len(objets)} objets, {triangles(objets)} triangles", flush=True)


# ---------------------------------------------------------------------------
# Les coureurs : chaque perso sur son seabob, en un seul objet
# ---------------------------------------------------------------------------
def coureurs(dossier):
    """Ancien export des coureurs (persos refaits par script, sans squelette).
    Remplacé par animer.py, qui part des persos de l'équipe et ajoute squelette et animations."""
    raise SystemExit("export_unity.py coureurs est remplacé par animer.py : "
                     "blender -b -P outils/animer.py -- tous ../sae501-unity-anatidae/Assets/Plouf/Modeles")


def coureurs_sans_squelette(dossier):
    import persos as P
    import seabob as S
    for nom in P.CONSTRUCTEURS:
        A.nouvelle_scene()
        A.debut(nom)
        sb = S.Seabob(S.PLACES[nom], *S.COULEURS[nom])
        sb.construire(sillage=False)
        P.CONSTRUCTEURS[nom](seabob=sb)
        objets = [o for o in bpy.context.scene.objects if o.get("perso") == nom]
        prets = preparer(objets)
        obj = fusionner(prets, nom)
        # le jet du seabob (repère pour les bulles dans Unity) : on note sa position
        obj["arriere"] = list(sb.arriere)
        exporter_fbx([obj], os.path.join(dossier, f"{nom}.fbx"))
        print(f"ARRIERE {nom} {tuple(round(v, 3) for v in sb.arriere)}", flush=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    if args[0] == "coureurs":
        coureurs(os.path.abspath(args[1]))
