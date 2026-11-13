# Génère les visuels des persos et du seabob (Blender en ligne de commande) :
#   blender.exe -b -P generer.py -- <perso> <dossier persos>              modèle .blend + rendu + vues d'un perso
#   blender.exe -b -P generer.py -- groupe <dossier persos>               photo de groupe de tous les persos
#   blender.exe -b -P generer.py -- seabob <perso|tous> <dossier persos>  chaque perso sur son seabob
#   blender.exe -b -P generer.py -- seabob-seul <dossier seabob>          le seabob seul (.blend + rendu + vues)
# Persos : poisson-globe, poisson-clown, pieuvre, blobfish, crabe, huitre
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import atelier as A  # noqa: E402
import persos as P  # noqa: E402
import seabob as S  # noqa: E402


def perso(nom, racine):
    dossier = os.path.join(racine, nom)
    os.makedirs(dossier, exist_ok=True)
    scene = A.nouvelle_scene()
    A.fond_marin(scene)
    A.lumieres(scene)
    P.CONSTRUCTEURS[nom]()
    cible, distance, direction = P.CADRAGES.get(nom, ((0.1, 0, -0.1), 7.2, P.CAMERA))
    A.podium()
    A.bulles(16, 4, ((-3.4, 3.4), (-1.0, 2.5), (-1.2, 2.2)), [(0, 0, 0)], 2.3)
    camera = A.camera(scene, cible, direction, distance, focale=40)
    A.reglages(scene, 1920, 1080)
    print(f"TRIANGLES {nom} = {A.triangles(scene, nom)}")
    A.rendre(scene, os.path.join(dossier, f"{nom}_rendu.png"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(dossier, f"{nom}.blend"))
    A.vues(scene, camera, dossier, centre=(0, 0, cible[2]), echelle=P.LARGEUR_VUES.get(nom, 3.3))


def groupe(racine):
    scene = A.nouvelle_scene()
    A.fond_marin(scene)
    A.lumieres(scene, largeur=2.2)
    positions = []
    for i, (nom, construire) in enumerate(P.CONSTRUCTEURS.items()):
        x = (i - 2.5) * 3.2
        construire()
        A.regrouper(scene, nom, (x, 0, 0))
        A.podium((x, 0), rayon=1.3)
        A.etiquette(P.NOMS[nom], (x, -1.45, -2.05), taille=0.36)
        positions.append((x, 0, 0))
    A.bulles(22, 7, ((-10, 10), (-1, 3), (-1.2, 2.6)), positions, 1.9)
    A.camera(scene, (0, 0, -0.3), (0, -1, 0.17), 19.2, focale=35)
    A.reglages(scene, 1920, 880)
    A.rendre(scene, os.path.join(racine, "equipe.png"))


def sur_seabob(nom, racine):
    """Le perso sur son seabob : vue 3/4 avant (fiche) et vue de dos (comme la caméra du jeu)."""
    dossier = os.path.join(racine, nom)
    os.makedirs(dossier, exist_ok=True)
    scene = A.nouvelle_scene()
    A.fond_marin(scene)
    A.lumieres(scene, largeur=1.4)
    A.debut(nom)
    s = S.Seabob(S.PLACES[nom], *S.COULEURS[nom])
    s.construire()
    P.CONSTRUCTEURS[nom](seabob=s)
    centre = s.position + Vector((0, -0.1, 1.0))
    groupe = A.regrouper(scene, nom, (0, 0, 0))
    groupe.rotation_euler = (math.radians(-3), math.radians(-6), 0)  # un peu penché : ça file !
    A.bulles(10, 5, ((-4.5, 4.5), (-1, 3), (-2.6, 2.2)), [tuple(centre)], 2.8)
    cam = A.camera(scene, centre, (-0.78, -0.58, 0.25), 6.7, focale=40)
    A.reglages(scene, 1600, 1200)
    A.rendre(scene, os.path.join(dossier, f"{nom}_seabob.png"))
    cam.location = centre + Vector((0.35, 0.85, 0.34)).normalized() * 7.2
    cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    A.rendre(scene, os.path.join(dossier, f"{nom}_seabob_dos.png"))


def seabob_seul(dossier):
    os.makedirs(dossier, exist_ok=True)
    scene = A.nouvelle_scene()
    A.fond_marin(scene)
    A.lumieres(scene, largeur=1.2)
    A.debut("seabob")
    s = S.Seabob((0, 0, 0))
    s.construire(sillage=False)
    print(f"TRIANGLES seabob = {A.triangles(scene, 'seabob')}")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(dossier, "seabob.blend"))
    s.sillage(decor=True)
    centre = Vector((0, -0.15, 0.2))
    cam = A.camera(scene, centre, (-0.62, -0.75, 0.38), 6.0, focale=40)
    A.reglages(scene, 1920, 1080)
    A.rendre(scene, os.path.join(dossier, "seabob_rendu.png"))
    A.vues(scene, cam, dossier, centre=centre, echelle=3.5)


args = sys.argv[sys.argv.index("--") + 1:]
if args[0] == "groupe":
    groupe(args[1])
elif args[0] == "seabob":
    for nom in (list(P.CONSTRUCTEURS) if args[1] == "tous" else [args[1]]):
        sur_seabob(nom, args[2])
elif args[0] == "seabob-seul":
    seabob_seul(args[1])
else:
    perso(args[0], args[1])
