# Export des modèles vers le projet Unity : FBX, couleurs cuites dans les sommets, un seul matériau par objet.
#   (les coureurs animés s'exportent avec animer.py, plus avec ce script)
# Le niveau s'exporte depuis son propre script : niveau_lagon.py -- <dossier> export
#
# Pourquoi cuire les couleurs : les matériaux procéduraux de Blender (dégradés, nacre...) ne passent pas en FBX.
# On calcule la couleur de chaque sommet (canal alpha = force de l'émission) et Unity n'a besoin que d'un shader
# "couleurs des sommets" : un seul matériau, donc un seul appel de dessin par objet.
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


def un_seul_materiau(obj):
    m = bpy.data.materials.get(NOM_MATERIAU) or bpy.data.materials.new(NOM_MATERIAU)
    obj.data.materials.clear()
    obj.data.materials.append(m)


def preparer(objets):
    """Convertit, cuit les couleurs, met un seul matériau. Renvoie les maillages prêts."""
    objets = en_maillage(objets)
    prets = []
    for o in objets:
        if o.type != "MESH" or len(o.data.polygons) == 0:
            continue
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
