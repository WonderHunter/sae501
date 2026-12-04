# Persos animés pour le jeu : squelette, pose sur le seabob, animations, export FBX vers Unity.
#   blender.exe -b -P animer.py -- <perso|tous> <dossier Modeles du projet Unity> [apercus]
#
# Part des persos de l'équipe (crea/persos/<perso>/<perso>.blend), leur ajoute le seabob et un squelette simple,
# cale les nageoires / pinces / tentacules / la langue sur les poignées, puis crée 4 animations :
#   Rouler    (boucle) le perso sur son seabob, en course
#   Capacite  la capacité (bouton B5)
#   Ulti      l'ultime (bouton B6)
#   Touche    quand il se fait toucher
# Sortie : <Modeles>/Coureurs/<perso>.fbx (un seul maillage déformé par le squelette, couleurs dans les sommets)
# et <Modeles>/Projectiles/<projectile>.fbx pour les ultis qui lancent quelque chose.
# Avec "apercus" : images de chaque animation dans crea/persos/<perso>/animations/ (pour la planche).
#
# Les durées et les moments clés (DUREES, MOMENTS) sont les mêmes que dans Unity (Scripts/Capacites/Capacites.cs).
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
import atelier as A  # noqa: E402
import export_unity as E  # noqa: E402
import seabob as S  # noqa: E402

CREA = os.path.dirname(ICI)
FPS = 30
PERSOS = ["poisson-globe", "poisson-clown", "pieuvre", "blobfish", "crabe", "huitre"]

DUREES = {
    "poisson-globe": {"Capacite": 3.0, "Ulti": 1.8},
    "poisson-clown": {"Capacite": 0.9, "Ulti": 2.6},
    "pieuvre": {"Capacite": 0.9, "Ulti": 0.6},
    "blobfish": {"Capacite": 3.0, "Ulti": 1.3},
    "crabe": {"Capacite": 0.8, "Ulti": 2.6},
    "huitre": {"Capacite": 3.0, "Ulti": 2.0},
}
ROULER, TOUCHE = 2.0, 1.0
TIRS_GLOBE = (0.5, 0.8, 1.1)          # salves de piquants
CLAQUES = (0.25, 0.42, 0.6, 0.75)    # claques de la pieuvre (droite, gauche, droite, gauche)
GIFLES_CLOWN = (0.25, 0.6)           # gifles du poisson-clown (aller, retour) ; Unity étire la queue jusqu'au visage
TIRS_HUITRE = (0.35, 0.55, 0.75, 0.95, 1.15, 1.35)

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
O = Vector((0, 0, 0))


def V(x, y, z):
    return Vector((x, y, z))


# ---------------------------------------------------------------------------
# Petites fonctions de temps et de géométrie
# ---------------------------------------------------------------------------
def lisse(a, b, t):
    """0 avant a, 1 après b, transition douce entre les deux."""
    if t <= a:
        return 0.0
    if t >= b:
        return 1.0
    x = (t - a) / (b - a)
    return x * x * (3 - 2 * x)


def entre(t, a, b, c, d):
    """Monte de a à b, reste à 1, redescend de c à d."""
    return lisse(a, b, t) * (1 - lisse(c, d, t))


def bosse(t, centre, largeur):
    return math.exp(-((t - centre) / largeur) ** 2)


def rebond(t, depart, amplitude, frequence=13.0, amorti=7.0):
    """Vibration qui s'éteint après 'depart' (le corps qui tremblote comme une gelée)."""
    if t < depart:
        return 0.0
    u = t - depart
    return amplitude * math.exp(-amorti * u) * math.sin(frequence * u)


def rot(axe, degres, centre=O):
    c = Vector(centre)
    return Matrix.Translation(c) @ Matrix.Rotation(math.radians(degres), 4, Vector(axe)) @ Matrix.Translation(-c)


def dep(v):
    return Matrix.Translation(Vector(v))


def echelle(centre, s):
    if isinstance(s, (int, float)):
        s = (s, s, s)
    c = Vector(centre)
    return Matrix.Translation(c) @ Matrix.Diagonal((s[0], s[1], s[2], 1.0)) @ Matrix.Translation(-c)


def mouvement(dx=0.0, dy=0.0, dz=0.0, tangage=0.0, roulis=0.0, lacet=0.0, pivot=O):
    """Mouvement d'ensemble du perso. tangage > 0 : le nez monte ; roulis > 0 : penche à droite ; lacet > 0 : tourne à gauche."""
    return dep((dx, dy, dz)) @ rot(Z, lacet, pivot) @ rot(X, -tangage, pivot) @ rot(Y, roulis, pivot)


def melange(a, b, f):
    return a.lerp(b, f)


def ligne(points, n):
    """Ré-échantillonne une polyligne en n+1 points régulièrement espacés."""
    longueurs = [0.0]
    for a, b in zip(points, points[1:]):
        longueurs.append(longueurs[-1] + (b - a).length)
    total = longueurs[-1]
    res = []
    for k in range(n + 1):
        cible = total * k / n
        i = 0
        while i < len(points) - 2 and longueurs[i + 1] < cible:
            i += 1
        seg = longueurs[i + 1] - longueurs[i]
        f = 0.0 if seg < 1e-9 else (cible - longueurs[i]) / seg
        res.append(points[i].lerp(points[i + 1], f))
    return res


def base_nom(nom):
    return nom.split(".")[0]


def centre_objet(o):
    co = np.array([v.co[:] for v in o.data.vertices]) if o.type == "MESH" else None
    if co is None or len(co) == 0:
        return o.matrix_world.translation.copy()
    return Vector(((co.min(0) + co.max(0)) / 2).tolist())


def extremites(o, pres_de):
    """Les deux bouts d'une pièce allongée (axe principal) : (celui près de 'pres_de', l'autre)."""
    co = np.array([v.co[:] for v in o.data.vertices])
    c = co.mean(axis=0)
    _u, _s, vt = np.linalg.svd(co - c, full_matrices=False)
    axe = vt[0]
    proj = (co - c) @ axe
    a, b = Vector((c + axe * proj.min()).tolist()), Vector((c + axe * proj.max()).tolist())
    pres_de = Vector(pres_de)
    return (a, b) if (a - pres_de).length < (b - pres_de).length else (b, a)


# ---------------------------------------------------------------------------
# Squelette
# ---------------------------------------------------------------------------
class Os:
    def __init__(self, nom, tete, queue, parent="Centre", deforme=True):
        self.nom, self.tete, self.queue, self.parent, self.deforme = nom, Vector(tete), Vector(queue), parent, deforme


def creer_squelette(liste):
    donnees = bpy.data.armatures.new("Squelette")
    arm = bpy.data.objects.new("Squelette", donnees)
    bpy.context.scene.collection.objects.link(arm)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for os_ in liste:
        eb = donnees.edit_bones.new(os_.nom)
        eb.head, eb.tail, eb.roll = os_.tete, os_.queue, 0.0
        eb.use_deform = os_.deforme
    for os_ in liste:
        if os_.parent:
            donnees.edit_bones[os_.nom].parent = donnees.edit_bones[os_.parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return arm


# ---------------------------------------------------------------------------
# Un perso : sa façon d'être découpé en os, sa pose sur le seabob et ses animations
# ---------------------------------------------------------------------------
class Perso:
    nom = ""
    pivot = O            # point autour duquel il tourne et se tortille
    centre_corps = O     # centre des déformations du corps (s'écrase, se gonfle)

    def __init__(self, sb):
        self.sb = sb
        self.lien = {}    # nom de pièce -> nom d'os, ou ("chaine", [os], [points au repos])
        self.R = {}
        self.L = {}
        self.parents = {}  # os -> os parent (rempli avec R et L)

    # --- à définir par chaque perso ---
    def definir(self, pieces):
        raise NotImplementedError

    def monture(self, t, m, **reglages):
        """Pose sur le seabob (cibles des os, dans le repère du perso au repos). m : mouvement d'ensemble."""
        raise NotImplementedError

    # --- outils ---
    def os_communs(self):
        p = self.sb.position
        return [Os("Racine", O, V(0, 0, 0.6), None, False),
                Os("Seabob", p, p + V(0, 0, 0.6), "Racine"),
                Os("Centre", self.pivot, self.pivot + V(0, 0, 0.8), "Racine", False)] + \
            [Os("Seabob_" + n, tete, queue, "Seabob") for n, (tete, queue) in self.sb.os.items()]

    def yeux_os(self, pieces, parent):
        """Un os par œil (le blanc) et un pour la pupille (pupille + reflet), centrés sur l'œil :
        Unity les fait cligner et regarder les voisins. Ils suivent 'parent' (Corps, Yeux du crabe, Couvercle de l'huître)."""
        liste = []
        centres = {}
        for o in pieces:
            if base_nom(o.name) == "Oeil":
                c = centre_objet(o)
                centres[1 if c.x > 0 else -1] = c
        for cote, c in centres.items():
            s = "D" if cote > 0 else "G"
            liste += [Os(f"Oeil_{s}", c, c + V(0, 0, 0.3), parent), Os(f"Pupille_{s}", c, c + V(0, 0, 0.25), f"Oeil_{s}")]
        for o in pieces:
            n = base_nom(o.name)
            if n in ("Oeil", "Pupille", "Reflet") and centres:
                c = centre_objet(o)
                cote = min(centres, key=lambda k: (centres[k] - c).length)
                self.lien[o.name] = ("Oeil_" if n == "Oeil" else "Pupille_") + ("D" if cote > 0 else "G")
        return liste

    def lier(self, pieces, regle):
        """Pièces pas encore attribuées -> os donné par regle(nom de base, centre de la pièce)."""
        for o in pieces:
            if o.name not in self.lien:
                self.lien[o.name] = regle(base_nom(o.name), centre_objet(o))

    def repos(self):
        # pas les yeux : sans pose à eux, appliquer() les laisse suivre leur parent (corps, tiges du crabe, couvercle)
        return {n: M.copy() for n, M in self.R.items() if not n.startswith(("Oeil_", "Pupille_"))}

    def rigide(self, n, M):
        return M @ self.R[n]

    def viser(self, n, de, vers, etirer=True, x_voulu=None):
        """Os dont la tête est en 'de' et qui pointe vers 'vers' (étiré pour y arriver)."""
        de, vers = Vector(de), Vector(vers)
        d = vers - de
        R0 = self.R[n].to_3x3().normalized()
        if d.length < 1e-6:
            d = R0.col[1] * 1e-3
        u = d.normalized()
        R = R0.col[1].rotation_difference(u).to_matrix() @ R0
        if x_voulu is not None:
            xv = Vector(x_voulu)
            xv = xv - u * xv.dot(u)
            if xv.length > 1e-4:
                xv.normalize()
                xa = R.col[0]
                R = Matrix.Rotation(math.atan2(u.dot(xa.cross(xv)), xa.dot(xv)), 3, u) @ R
        M = R.to_4x4()
        M.translation = de
        s = d.length / self.L[n] if etirer else 1.0
        return M @ Matrix.Diagonal((1.0, s, 1.0, 1.0))

    def chaine(self, cibles, noms, points):
        for k, n in enumerate(noms):
            cibles[n] = self.viser(n, points[k], points[k + 1])

    def suivre(self, cibles, parent, n, M_local=None):
        """Os qui suit son parent ; M_local : mouvement en plus, exprimé dans le repère du parent au repos."""
        M = M_local if M_local is not None else Matrix.Identity(4)
        cibles[n] = cibles[parent] @ self.R[parent].inverted() @ M @ self.R[n]

    def prise(self, cote, m):
        """Poignée du seabob vue depuis le perso (qui bouge de m)."""
        return m.inverted() @ self.sb.poignee(cote)

    def finir(self, cibles, m):
        cibles["Centre"] = m @ self.R["Centre"]
        return cibles

    def ecraser(self, cibles, sx, sy, sz):
        """Écrase le corps et tout ce qui y est collé (os enfants de Corps : pics, queue, bouche, couvercle...)."""
        S = echelle(self.centre_corps, (sx, sy, sz))
        for n in cibles:
            if self.sur_corps(n):
                cibles[n] = S @ cibles[n]

    def sur_corps(self, n):
        while n is not None and n != "Corps":
            n = self.parents.get(n)
        return n == "Corps"

    # nageoires-bras (poisson-globe, poisson-clown, blobfish) : 2 os, la base et le bout
    def nageoires_os(self, pieces, nom_piece, centre):
        liste = []
        self.points_nageoires = {}
        for o in pieces:
            if base_nom(o.name) != nom_piece:
                continue
            cote = 1 if centre_objet(o).x > 0 else -1
            s = "D" if cote > 0 else "G"
            racine, bout = extremites(o, centre)
            milieu = (racine + bout) / 2
            liste += [Os(f"Nageoire_{s}", racine, milieu), Os(f"Nageoire_{s}_bout", milieu, bout)]
            self.lien[o.name] = ("chaine", [f"Nageoire_{s}", f"Nageoire_{s}_bout"], [racine, milieu, bout])
            self.points_nageoires[cote] = (racine, milieu, bout)
        return liste

    def nageoires(self, cibles, m, lacher=0.0, gonfle=1.0, battement=0.0, mou=0.0):
        """Nageoires étirées jusqu'aux poignées, le bout replié par-dessus (lacher = 1 : elles reviennent au repos)."""
        for cote, (racine, milieu, bout) in self.points_nageoires.items():
            s = "D" if cote > 0 else "G"
            barre = self.prise(cote, m)
            a = barre + V(0, 0.02, 0.13)
            b = barre + V(0, -0.13, -0.06 - 0.06 * mou)
            r = self.centre_corps + (racine - self.centre_corps) * gonfle
            mi = self.centre_corps + (milieu - self.centre_corps) * gonfle
            bo = self.centre_corps + (bout - self.centre_corps) * gonfle
            a = melange(a, mi, lacher)
            b = melange(b, bo + V(0, 0, battement * 0.25), lacher) + V(0, 0, battement * 0.08)
            cibles[f"Nageoire_{s}"] = self.viser(f"Nageoire_{s}", r, a)
            cibles[f"Nageoire_{s}_bout"] = self.viser(f"Nageoire_{s}_bout", a, b)

    # --- les animations communes ---
    def phase(self, t):
        return 2 * math.pi * t / ROULER

    def rouler(self, t):
        """En course : il rebondit sur sa selle (écrasé en bas, étiré en haut), se dandine et regarde à droite, à gauche."""
        ph = self.phase(t)
        haut = math.sin(2 * ph)                       # 2 rebonds par boucle
        regarde = 7 * math.sin(ph) + 3 * math.sin(3 * ph + 0.5)
        m = mouvement(dz=0.07 * haut, roulis=4.5 * math.sin(ph + 1.0), tangage=2.5 * math.sin(2 * ph + 0.8), lacet=regarde,
                      pivot=self.pivot)
        c = self.monture(t, m, ph=ph)
        e = 0.07 * math.sin(2 * ph - 0.6)              # l'écrasement arrive juste après le bas du rebond
        self.ecraser(c, 1 - 0.6 * e, 1 - 0.6 * e, 1 + e)
        return self.finir(c, m)

    def touche(self, t):
        """Touché : il s'écrase d'un coup, part de travers, tremblote comme une gelée et se remet."""
        amorti = 1 - lisse(0.1, TOUCHE, t)
        saut = 0.45 * math.sin(math.pi * min(1.0, t / 0.4)) if t < 0.4 else 0.0
        m = mouvement(dz=saut, roulis=40 * math.sin(t * 22) * amorti, lacet=26 * math.sin(t * 15) * amorti,
                      tangage=14 * math.sin(t * 9) * amorti, pivot=self.pivot)
        c = self.monture(t, m, ph=self.phase(t), lacher=entre(t, 0.0, 0.08, 0.65, 0.95))
        k = -0.38 * bosse(t, 0.04, 0.05) + rebond(t, 0.08, 0.3, 19, 4.5)
        self.ecraser(c, 1 - 0.7 * k, 1 - 0.7 * k, 1 + k)
        return self.finir(c, m)

    def clips(self):
        d = DUREES[self.nom]
        return [("Rouler", ROULER, self.rouler, True), ("Capacite", d["Capacite"], self.capacite, False),
                ("Ulti", d["Ulti"], self.ulti, False), ("Touche", TOUCHE, self.touche, False)]

    # projectile de l'ulti : (nom, pièces à copier) ou None
    def projectile(self, pieces):
        return None


# ---------------------------------------------------------------------------
class PoissonGlobe(Perso):
    nom = "poisson-globe"

    def definir(self, pieces):
        liste = self.os_communs()
        liste += [Os("Corps", O, V(0, 0, 1)), Os("Piquants", O, V(0, 0, 0.9), "Corps"),
                  Os("Bouche", V(0, -0.8, -0.19), V(0, -1.1, -0.19), "Corps"), Os("Queue", V(0, 0.85, 0), V(0, 1.55, 0), "Corps")]
        liste += self.nageoires_os(pieces, "Nageoire", O)
        liste += self.yeux_os(pieces, "Corps")
        self.lier(pieces, lambda n, c: "Piquants" if n == "Piquants" else "Bouche" if n in ("Levres", "Bouche")
                  else "Queue" if n.startswith("Queue") else "Corps")
        return liste

    def monture(self, t, m, ph=0.0, lacher=0.0, gonfle=1.0, piquants=None, bouche=1.0):
        c = self.repos()
        k = gonfle
        c["Corps"] = echelle(O, k) @ self.R["Corps"]
        kp = piquants if piquants is not None else 1 + (k - 1) * 1.6
        c["Piquants"] = echelle(O, kp) @ self.R["Piquants"]
        h = self.R["Bouche"].translation
        c["Bouche"] = dep(h * (k - 1)) @ echelle(h, k * bouche) @ self.R["Bouche"]
        hq = self.R["Queue"].translation
        c["Queue"] = dep(hq * (k - 1)) @ rot(Z, 16 * math.sin(2 * ph), hq) @ self.R["Queue"]
        self.nageoires(c, m, lacher=lacher, gonfle=k, battement=0.3 * math.sin(2 * ph + 0.5))
        return c

    def capacite(self, t):
        """Se gonfle : il prend une grande inspiration (s'écrase), gonfle d'un coup en dépassant, tremblote,
        puis se dégonfle comme un ballon qui fuit (il tourne sur lui-même)."""
        inspire = bosse(t, 0.07, 0.05)
        g = lisse(0.1, 0.24, t) - lisse(2.55, 2.95, t)
        k = (1 - 0.12 * inspire + 0.5 * g + rebond(t, 0.22, 0.25, 15, 5) + 0.03 * math.sin(t * 9) * entre(t, 0.4, 0.6, 2.4, 2.55))
        fuite = entre(t, 2.55, 2.65, 2.85, 2.95)
        m = mouvement(dz=0.55 * (k - 1), roulis=5 * math.sin(t * 6) * g, lacet=720 * lisse(2.55, 2.95, t) + 6 * math.sin(t * 40) * fuite,
                      pivot=self.pivot)
        c = self.monture(t, m, ph=self.phase(t), gonfle=k, bouche=1 + 0.35 * g - 0.3 * inspire)
        self.ecraser(c, 1 + 0.1 * inspire, 1 + 0.1 * inspire, 1 - 0.15 * inspire)
        return self.finir(c, m)

    def ulti(self, t):
        """Se gonfle et tire des piquants droit devant."""
        g = lisse(0.0, 0.25, t) - lisse(1.4, 1.75, t)
        k = 1 + 0.38 * g
        kp = 1 + (k - 1) * 1.6
        recul = 0.0
        for tir in TIRS_GLOBE:
            kp += -0.25 * bosse(t, tir - 0.07, 0.04) + 0.45 * bosse(t, tir + 0.02, 0.04)
            recul += bosse(t, tir + 0.02, 0.05)
        m = mouvement(dy=0.18 * recul, dz=0.45 * (k - 1), tangage=6 * recul, pivot=self.pivot)
        c = self.monture(t, m, ph=self.phase(t), gonfle=k, piquants=kp, bouche=1 + 0.5 * g)
        return self.finir(c, m)

    def projectile(self, pieces):
        return "pic"


# ---------------------------------------------------------------------------
class PoissonClown(Perso):
    nom = "poisson-clown"
    centre_corps = V(0, 0.17, 0)

    def definir(self, pieces):
        liste = self.os_communs()
        liste += [Os("Corps", V(0, 0.17, 0), V(0, 0.17, 1)), Os("Bouche", V(0, -0.78, -0.3), V(0, -1.08, -0.3), "Corps"),
                  Os("Queue", V(0, 1.25, 0), V(0, 2.1, 0), "Corps")]
        liste += self.nageoires_os(pieces, "Nageoire", V(0, 0.17, 0))
        liste += self.yeux_os(pieces, "Corps")
        self.lier(pieces, lambda n, c: "Bouche" if n in ("Bouche", "Langue") else "Queue" if n == "Queue" else "Corps")
        return liste

    def monture(self, t, m, ph=0.0, lacher=0.0, queue=0.0, bouche=1.0):
        c = self.repos()
        hq = self.R["Queue"].translation
        c["Queue"] = rot(Z, 18 * math.sin(2 * ph) + queue, hq) @ self.R["Queue"]
        h = self.R["Bouche"].translation
        c["Bouche"] = echelle(h, (bouche, 1.0, bouche)) @ self.R["Bouche"]
        self.nageoires(c, m, lacher=lacher, battement=0.3 * math.sin(2 * ph + 0.5))
        return c

    def capacite(self, t):
        """Deux gifles avec la queue, aller puis retour : il se tord pour prendre de l'élan, fouette d'un coup
        (Unity étire la queue jusqu'au visage du voisin), dépasse, revient en sens inverse, puis tremblote."""
        g1, g2 = GIFLES_CLOWN
        # torsion du corps : élan à gauche, coup à droite, élan à droite, coup à gauche
        lacet = (-38 * bosse(t, g1 - 0.13, 0.07) + 48 * bosse(t, g1 + 0.02, 0.06)
                 + 40 * bosse(t, g2 - 0.13, 0.07) - 48 * bosse(t, g2 + 0.02, 0.06) + rebond(t, g2 + 0.1, 12, 16, 6))
        coups = bosse(t, g1, 0.05) + bosse(t, g2, 0.05)
        m = mouvement(lacet=lacet, roulis=-lacet * 0.35, dz=0.12 * coups, pivot=self.pivot)
        queue = 70 * (bosse(t, g1 - 0.1, 0.07) - bosse(t, g1 + 0.03, 0.06) - bosse(t, g2 - 0.1, 0.07) + bosse(t, g2 + 0.03, 0.06))
        c = self.monture(t, m, ph=self.phase(t), lacher=entre(t, 0.05, 0.12, 0.7, 0.85), queue=queue)
        k = 0.22 * coups - 0.12 * (bosse(t, g1 - 0.12, 0.06) + bosse(t, g2 - 0.12, 0.06)) + rebond(t, g2 + 0.05, 0.12, 18, 6)
        self.ecraser(c, 1 - 0.6 * k, 1 + 0.4 * k, 1 + 0.3 * k)
        return self.finir(c, m)

    def ulti(self, t):
        """Jet d'eau puissant : il se penche en arrière, gonfle les joues et crache."""
        inspire = entre(t, 0.0, 0.3, 0.32, 0.42)
        crache = entre(t, 0.32, 0.42, 2.2, 2.45)
        tremble = math.sin(t * 47) * crache
        m = mouvement(tangage=10 * inspire + 7 * crache + 1.5 * tremble, dy=0.12 * crache, pivot=self.pivot)
        c = self.monture(t, m, ph=self.phase(t), bouche=1 + 0.35 * inspire + 0.9 * crache + 0.08 * tremble)
        self.ecraser(c, 1 + 0.16 * inspire + 0.05 * crache, 1.0, 1 + 0.08 * inspire)
        return self.finir(c, m)


# ---------------------------------------------------------------------------
class Pieuvre(Perso):
    nom = "pieuvre"
    centre_corps = V(0, 0.1, -0.5)

    def definir(self, pieces):
        liste = self.os_communs()
        liste.append(Os("Corps", V(0, 0.1, -0.5), V(0, 0.1, 0.6)))
        self.tentacules = {}
        for o in pieces:
            if base_nom(o.name) != "Tentacule":
                continue
            pts = self.lignes[o.name]
            if (pts[0] - V(0, 0, -0.45)).length > (pts[-1] - V(0, 0, -0.45)).length:
                pts = pts[::-1]
            angle = math.degrees(math.atan2(pts[0].y, pts[0].x)) % 360
            i = int(round((angle - 22.5) / 45)) % 8
            pts = ligne(pts, 4)
            noms = [f"Tentacule{i}_{k}" for k in range(4)]
            for k, n in enumerate(noms):
                liste.append(Os(n, pts[k], pts[k + 1]))
            self.lien[o.name] = ("chaine", noms, pts)
            self.tentacules[i] = (noms, pts)
        liste += self.yeux_os(pieces, "Corps")
        self.lier(pieces, lambda n, c: "Corps")
        return liste

    def trainee(self, i, ph, onde=1.0):
        """Tentacule qui flotte derrière à cause de la vitesse."""
        p0 = self.tentacules[i][1][0]
        cote = 1 if p0.x > 0 else -1
        s1, s2 = math.sin(i * 1.7), math.cos(i * 1.3)
        dehors = Vector((p0.x, p0.y, 0)).normalized()
        pts = [p0, p0 + dehors * 0.45 + V(0, 0.15, -0.12), V(cote * 0.95, 0.95 + 0.15 * s2, -0.45 + 0.1 * s1),
               V(cote * (1.05 + 0.1 * s2), 1.6, -0.35 + 0.1 * s1), V(cote * 1.1, 2.25, -0.45 - 0.1 * s2)]
        for k in range(1, 5):
            pts[k] = pts[k] + V(0.05 * k * math.sin(ph * 2 + i), 0, onde * 0.06 * k * math.sin(ph * 2 + k * 0.9 + i))
        return pts

    def youhou(self, ph):
        noms, pts = self.tentacules[7]
        p0 = pts[0]
        return [p0 + rot(Y, 18 * math.sin(ph * 2 - k * 0.7) * (k / 4), p0).to_3x3() @ (q - p0) for k, q in enumerate(pts)]

    def agrippe(self, cote, m):
        p0 = self.tentacules[5 if cote < 0 else 6][1][0]
        barre = self.prise(cote, m)
        return [p0, p0.lerp(barre, 0.45) + V(0, 0, 0.18), barre + V(-0.12 * cote, 0.13, 0.16), barre + V(0, -0.15, 0.07),
                barre + V(0.05 * cote, -0.03, -0.13)]

    def monture(self, t, m, ph=0.0, lacher=0.0, onde=1.0, poses=None):
        c = self.repos()
        poses = poses or {}
        for i, (noms, pts) in self.tentacules.items():
            if i in poses:
                cible = poses[i]
            elif i in (5, 6):
                cible = self.agrippe(-1 if i == 5 else 1, m)
                if lacher:
                    cible = [a.lerp(b, lacher) for a, b in zip(cible, self.trainee(i, ph))]
            elif i == 7:
                cible = self.youhou(ph)
            else:
                cible = self.trainee(i, ph, onde)
            self.chaine(c, noms, cible)
        return c

    def claque(self, i, ph, f):
        """Tentacule qui part de l'arrière et vient claquer devant, sur le côté."""
        p0 = self.tentacules[i][1][0]
        cote = 1 if p0.x > 0 else -1
        repli = [p0, p0 + V(cote * 0.5, -0.2, 0.1), V(cote * 1.2, -0.75, -0.05), V(cote * 1.55, -1.35, -0.2),
                 V(cote * 1.35, -1.8, -0.45)]
        depart = self.youhou(ph) if i == 7 else self.trainee(i, ph)
        return [a.lerp(b, f) for a, b in zip(depart, repli)]

    def capacite(self, t):
        """Claques sur les fesses des voisins, à droite puis à gauche."""
        ph = self.phase(t)
        poses = {}
        quelles = {0: (CLAQUES[0], CLAQUES[2]), 7: (CLAQUES[0],), 3: (CLAQUES[1], CLAQUES[3]), 4: (CLAQUES[1],)}
        for i, moments in quelles.items():
            f = max(bosse(t, tc, 0.075) for tc in moments)
            poses[i] = self.claque(i, ph, f)
        a_droite = sum(bosse(t, tc, 0.08) for tc in CLAQUES[0::2])
        a_gauche = sum(bosse(t, tc, 0.08) for tc in CLAQUES[1::2])
        m = mouvement(roulis=24 * (a_droite - a_gauche), lacet=18 * (a_gauche - a_droite), dz=0.1 * (a_droite + a_gauche), pivot=self.pivot)
        c = self.monture(t, m, ph=ph, poses=poses)
        k = 0.24 * (a_droite + a_gauche) + rebond(t, CLAQUES[-1] + 0.05, 0.12, 17, 6)
        self.ecraser(c, 1 + 0.7 * k, 1 + 0.7 * k, 1 - k)
        return self.finir(c, m)

    def ulti(self, t):
        """Devient invisible : elle se tasse, puis s'étire en étoile (Unity la fait disparaître)."""
        tasse = bosse(t, 0.15, 0.08)
        etire = bosse(t, 0.36, 0.09)
        ph = self.phase(t)
        poses = {}
        for i, (noms, pts) in self.tentacules.items():
            if i in (5, 6):
                continue
            p0 = pts[0]
            dehors = Vector((p0.x, p0.y, 0)).normalized()
            etoile = [p0 + dehors * (0.55 * k) + V(0, 0, -0.1 * k) for k in range(5)]
            base = self.youhou(ph) if i == 7 else self.trainee(i, ph)
            poses[i] = [a.lerp(b, etire) for a, b in zip(base, etoile)]
        m = mouvement(dz=-0.15 * tasse + 0.2 * etire, pivot=self.pivot)
        c = self.monture(t, m, ph=ph, poses=poses)
        k = -0.4 * tasse + 0.45 * etire + rebond(t, 0.45, 0.18, 16, 7)
        self.ecraser(c, 1 - 0.6 * k, 1 - 0.6 * k, 1 + k)
        return self.finir(c, m)


# ---------------------------------------------------------------------------
class Blobfish(Perso):
    nom = "blobfish"
    pivot = V(0, 0, -0.5)
    centre_corps = V(0, 0, -1.15)

    def definir(self, pieces):
        liste = self.os_communs()
        liste += [Os("Corps", V(0, 0, -1.15), V(0, 0, 0.25)), Os("Nez", V(0, -0.72, -0.38), V(0, -1.22, -0.85), "Corps"),
                  Os("Levres", V(0, -0.42, -0.87), V(0, -0.92, -0.87), "Corps"), Os("Queue", V(0, 0.85, -0.5), V(0, 1.4, -0.5), "Corps")]
        for cote, s in ((-1, "G"), (1, "D")):
            oeil = V(0.36 * cote, -0.68, -0.14)
            liste.append(Os(f"Paupiere_{s}", oeil, oeil + V(0, -0.3, 0), "Corps"))
        liste += self.nageoires_os(pieces, "Nageoire", V(0, 0, -0.5))
        liste += self.yeux_os(pieces, "Corps")

        def regle(n, c):
            if n == "Nez":
                return "Nez"
            if n.startswith("Levre"):
                return "Levres"
            if n.startswith("Queue"):
                return "Queue"
            if n == "Paupiere":
                return "Paupiere_D" if c.x > 0 else "Paupiere_G"
            return "Corps"
        self.lier(pieces, regle)
        return liste

    def monture(self, t, m, ph=0.0, lacher=0.0, paupieres=0.0, nez=0.0, levres=(1.0, 1.0, 1.0), avance_levres=0.0):
        c = self.repos()
        hq = self.R["Queue"].translation
        c["Queue"] = rot(Z, 14 * math.sin(2 * ph), hq) @ self.R["Queue"]
        hn = self.R["Nez"].translation
        c["Nez"] = rot(X, 7 * math.sin(2 * ph + 0.8) + nez, hn) @ self.R["Nez"]
        hl = self.R["Levres"].translation
        c["Levres"] = dep(V(0, -avance_levres, 0.02 * avance_levres)) @ echelle(hl, levres) @ self.R["Levres"]
        for s in ("G", "D"):
            n = f"Paupiere_{s}"
            c[n] = rot(X, -28 * paupieres, self.R[n].translation) @ self.R[n]
        self.nageoires(c, m, lacher=lacher, battement=0.25 * math.sin(2 * ph + 0.5), mou=1.0)
        return c

    def rouler(self, t):
        c = super().rouler(t)
        ph = self.phase(t)
        self.ecraser(c, 1 + 0.02 * math.sin(2 * ph), 1 + 0.02 * math.sin(2 * ph), 1 - 0.03 * math.sin(2 * ph))
        return c

    def capacite(self, t):
        """Se recroqueville en boule : plus rien ne l'atteint."""
        r = lisse(0.0, 0.25, t) - lisse(2.65, 3.0, t)
        tremble = math.sin(t * 41) * entre(t, 0.25, 0.4, 2.5, 2.65)
        m = mouvement(dz=-0.1 * r, lacet=2.5 * tremble, roulis=2.0 * math.sin(t * 37) * r, pivot=self.pivot)
        c = self.monture(t, m, ph=self.phase(t), lacher=r, paupieres=r, nez=-25 * r, levres=(1 - 0.2 * r,) * 3)
        k = rebond(t, 0.25, 0.16, 15, 5)
        self.ecraser(c, (1 - 0.1 * r) * (1 - 0.6 * k), (1 - 0.1 * r) * (1 - 0.6 * k), (1 - 0.3 * r) * (1 + k))
        return self.finir(c, m)

    def ulti(self, t):
        """Gros smack : un bisou baveux qui colle l'adversaire sur place."""
        recul = entre(t, 0.0, 0.3, 0.38, 0.5)
        moue = entre(t, 0.15, 0.4, 0.75, 1.1)
        smack = bosse(t, 0.47, 0.06)
        m = mouvement(tangage=12 * recul - 14 * smack, dy=0.1 * recul - 0.25 * smack, pivot=self.pivot)
        # la moue : lèvres resserrées et projetées en avant (un « O »), pas élargies
        c = self.monture(t, m, ph=self.phase(t), paupieres=moue, nez=-15 * moue,
                         levres=(1 - 0.35 * moue, 1 + 0.5 * moue, 1 + 0.5 * moue), avance_levres=0.3 * moue + 0.18 * smack)
        k = 0.1 * recul - 0.25 * smack + rebond(t, 0.52, 0.18, 15, 5)
        self.ecraser(c, 1 - 0.6 * k, 1 + 0.25 * smack - 0.6 * k, 1 + k)
        return self.finir(c, m)

    def projectile(self, pieces):
        return "bisou"


# ---------------------------------------------------------------------------
class Crabe(Perso):
    nom = "crabe"
    pivot = V(0, 0, -0.55)
    centre_corps = V(0, 0, -1.05)
    EPAULE_D, COUDE_D, POIGNET_D = V(0.95, -0.35, -0.6), V(1.4, -0.55, -0.35), V(1.45, -0.7, 0.15)
    EPAULE_G, POIGNET_G = V(-0.95, -0.4, -0.65), V(-1.3, -0.68, -0.6)

    def definir(self, pieces):
        liste = self.os_communs()
        liste += [Os("Corps", V(0, 0, -1.05), V(0, 0, -0.1)), Os("Yeux", V(0, -0.5, -0.15), V(0, -0.62, 0.35), "Corps"),
                  Os("Bras_D", self.EPAULE_D, self.COUDE_D), Os("AvantBras_D", self.COUDE_D, self.POIGNET_D),
                  Os("Pince_D", self.POIGNET_D, V(1.45, -0.72, 0.95)),
                  Os("Doigt_D", V(1.36, -0.73, 0.72), V(1.3, -0.74, 1.25), "Pince_D"),
                  Os("Pouce_D", V(1.56, -0.73, 0.7), V(1.68, -0.74, 1.15), "Pince_D"),
                  Os("Bras_G", self.EPAULE_G, self.POIGNET_G), Os("Pince_G", self.POIGNET_G, V(-1.42, -1.22, -0.52))]
        # pattes : 3 de chaque côté, en deux morceaux (cuisse, puis genou -> griffe)
        self.pattes = {}
        genoux = [o for o in pieces if base_nom(o.name) == "Genou"]
        for g in genoux:
            cg = centre_objet(g)
            cote = 1 if cg.x > 0 else -1
            rang = sorted(round(centre_objet(x).y, 2) for x in genoux if (centre_objet(x).x > 0) == (cote > 0)).index(round(cg.y, 2))
            nom = f"Patte{rang}_{'D' if cote > 0 else 'G'}"
            griffe = min((o for o in pieces if base_nom(o.name) == "Griffe" and (centre_objet(o).x > 0) == (cote > 0)),
                         key=lambda o: abs(centre_objet(o).y - cg.y))
            bout = min((v.co.copy() for v in griffe.data.vertices), key=lambda p: p.z)
            hanche = V(1.0 * cote, cg.y - 0.06, -0.68)
            liste += [Os(nom + "_haut", hanche, cg), Os(nom + "_bas", cg, bout)]
            self.pattes[nom] = (cote, hanche, cg, bout)
        liste += self.yeux_os(pieces, "Yeux")

        def regle(n, c):
            cote = c.x > 0
            if n in ("Tige", "Oeil", "Pupille", "Reflet", "Monture", "Verre", "Pont", "Eclat"):
                return "Yeux"
            if n in ("Carapace", "Bosse", "Dent", "Sourire"):
                return "Corps"
            if n == "Bras":
                return "Bras_D" if cote else "Bras_G"
            if n in ("Avant-bras", "Coude"):
                return "AvantBras_D"
            if n == "Pince":
                return "Pince_D"
            if n == "Petite pince":
                return "Pince_G"
            if n in ("Doigt", "Pouce"):
                return (n + "_D") if cote else "Pince_G"
            if n in ("Patte", "Genou", "Articulation", "Griffe"):
                proche = min(self.pattes, key=lambda k: abs(self.pattes[k][2].y - c.y) + (0 if (self.pattes[k][0] > 0) == cote else 9))
                haut = n == "Patte" and abs(c.x) < 1.35
                return proche + ("_haut" if haut else "_bas")
            return "Corps"
        self.lier(pieces, regle)
        return liste

    def pince_d(self, c, poignet, vers, x_voulu, ouvre=0.0, taille=1.0, coude=None):
        coude = coude if coude is not None else (self.EPAULE_D + poignet) / 2 + V(0.3, 0.1, 0.3)
        c["Bras_D"] = self.viser("Bras_D", self.EPAULE_D, coude)
        c["AvantBras_D"] = self.viser("AvantBras_D", coude, poignet)
        c["Pince_D"] = self.viser("Pince_D", poignet, vers, etirer=False, x_voulu=x_voulu) @ Matrix.Diagonal((taille,) * 3 + (1,))
        base_d, base_p = self.R["Doigt_D"].translation, self.R["Pouce_D"].translation
        self.suivre(c, "Pince_D", "Doigt_D", rot(Y, 8 - 30 * ouvre, base_d))
        self.suivre(c, "Pince_D", "Pouce_D", rot(Y, -8 + 30 * ouvre, base_p))

    def tenir_d(self, m):
        barre = self.prise(1, m)
        return barre + V(0, 0, 0.72), barre + V(0, 0, -0.1)

    def monture(self, t, m, ph=0.0, lacher=0.0, droite=None, yeux=1.0):
        c = self.repos()
        c["Yeux"] = rot(X, 5 * math.sin(2 * ph + 1), self.R["Yeux"].translation) @ echelle(self.R["Yeux"].translation, (1, 1, yeux)) @ self.R["Yeux"]
        if droite is None:
            poignet, vers = self.tenir_d(m)
            self.pince_d(c, poignet, vers, (0, 1, 0))
        else:
            droite(c)
        barre_g = self.prise(-1, m)
        poignet_g = barre_g + V(0, 0.05, 0.36)
        poignet_g = poignet_g.lerp(self.POIGNET_G, lacher)
        c["Bras_G"] = self.viser("Bras_G", self.EPAULE_G, poignet_g)
        c["Pince_G"] = self.viser("Pince_G", poignet_g, barre_g.lerp(self.R["Pince_G"] @ V(0, self.L["Pince_G"], 0), lacher), etirer=False)
        for nom, (cote, hanche, genou, bout) in self.pattes.items():
            rang = int(nom[5])
            y = hanche.y
            g = V(1.4 * cote, y + 0.3, -0.62)
            b = V(1.55 * cote, y + 0.95 + 0.06 * math.sin(2 * ph + rang), -0.95 + 0.12 * math.sin(2 * ph + rang * 1.3 + (cote > 0)))
            c[nom + "_haut"] = self.viser(nom + "_haut", hanche, g)
            c[nom + "_bas"] = self.viser(nom + "_bas", g, b)
        return c

    def capacite(self, t):
        """Il pince l'adversaire d'à côté avec sa grosse pince."""
        f = entre(t, 0.05, 0.25, 0.5, 0.8)
        ouvre = entre(t, 0.12, 0.26, 0.36, 0.42) - 0.25 * bosse(t, 0.44, 0.04)
        m = mouvement(dy=-0.18 * bosse(t, 0.4, 0.1), roulis=6 * f, pivot=self.pivot)

        def droite(c):
            p_tenir, v_tenir = self.tenir_d(m)
            p_avant = V(1.35, -1.85, -0.45)
            poignet = p_tenir.lerp(p_avant, f)
            vers = v_tenir.lerp(p_avant + V(-0.05, -0.8, 0.05), f)
            self.pince_d(c, poignet, vers, V(0, 1, 0).lerp(V(0, 0, 1), f), ouvre=ouvre)
        c = self.monture(t, m, ph=self.phase(t), droite=droite, yeux=1 + 0.5 * bosse(t, 0.42, 0.06) + rebond(t, 0.45, 0.3, 18, 6))
        k = -0.15 * bosse(t, 0.1, 0.06) + 0.18 * bosse(t, 0.42, 0.05) + rebond(t, 0.48, 0.14, 16, 6)
        self.ecraser(c, 1 - 0.6 * k, 1 - 0.6 * k, 1 + k)
        return self.finir(c, m)

    def ulti(self, t):
        """Lance sa pince comme un boomerang et la rattrape."""
        elan = entre(t, 0.0, 0.28, 0.3, 0.4)
        lance = entre(t, 0.3, 0.42, 0.7, 1.0)
        rattrape = entre(t, 2.05, 2.2, 2.3, 2.6)
        partie = 0.46 < t < 2.2
        taille = 0.02 if partie else (1 + 0.3 * bosse(t, 2.24, 0.05))
        m = mouvement(lacet=-14 * elan + 10 * lance, dy=-0.12 * lance, pivot=self.pivot)

        def droite(c):
            p_tenir, v_tenir = self.tenir_d(m)
            arriere, avant = V(1.5, 0.6, 0.4), V(1.35, -1.8, 0.05)
            attrape = V(1.4, -1.5, 0.35)
            poignet = p_tenir.lerp(arriere, elan).lerp(avant, lance).lerp(attrape, rattrape)
            vers = v_tenir.lerp(arriere + V(0.1, 0.6, 0.4), elan).lerp(avant + V(0, -0.8, 0), lance).lerp(attrape + V(0, -0.5, 0.6), rattrape)
            self.pince_d(c, poignet, vers, (0, 1, 0), ouvre=0.6 * rattrape, taille=taille)
        c = self.monture(t, m, ph=self.phase(t), droite=droite, yeux=1 + 0.3 * rattrape + 0.25 * lance + rebond(t, 2.22, 0.3, 18, 6))
        k = -0.18 * elan + 0.2 * bosse(t, 0.4, 0.05) + rebond(t, 0.45, 0.12, 16, 6) - 0.2 * bosse(t, 2.22, 0.05)
        self.ecraser(c, 1 - 0.6 * k, 1 - 0.6 * k, 1 + k)
        return self.finir(c, m)

    def projectile(self, pieces):
        return "pince"


# ---------------------------------------------------------------------------
class Huitre(Perso):
    nom = "huitre"
    pivot = V(0, 0, -1.0)
    centre_corps = V(0, 0, -1.3)

    def definir(self, pieces):
        liste = self.os_communs()
        h = self.charniere
        liste += [Os("Corps", V(0, 0, -1.3), V(0, 0, -0.8)), Os("Couvercle", h, h + V(0, -1.0, 0), "Corps")]
        pts = [V(0, -0.78 - 0.2 * k, -0.94) for k in range(5)]
        noms = [f"Langue_{k}" for k in range(4)]
        for k, n in enumerate(noms):
            liste.append(Os(n, pts[k], pts[k + 1]))
        self.langue = (noms, pts)
        for o in pieces:
            if base_nom(o.name) == "Langue":
                self.lien[o.name] = ("chaine", noms, pts)
        liste += self.yeux_os(pieces, "Couvercle")
        couvercle = ("Valve du haut", "Oeil", "Pupille", "Reflet", "Sourcil")
        self.lier(pieces, lambda n, c: "Couvercle" if n in couvercle else "Corps")
        return liste

    def tient(self, m):
        p0 = self.langue[1][0]
        barre = self.prise(0, m)
        return [p0, p0.lerp(barre, 0.5) + V(0, 0, 0.1), barre + V(0, 0.14, 0.13), barre + V(0, -0.12, 0.08),
                barre + V(0, -0.04, -0.13)]

    def rentree(self):
        p0 = self.langue[1][0]
        return [p0 + V(0, 0.08 * k, -0.02 * k) for k in range(5)]

    def tiree(self, f=1.0):
        p0 = self.langue[1][0]
        return [p0 + V(0, -0.32 * k * f, 0.03 * k) for k in range(5)]

    def monture(self, t, m, ph=0.0, lacher=0.0, ferme=0.0, langue=None, ouvre=0.0):
        c = self.repos()
        angle = self.fermeture * ferme - 14 * ouvre + 2.5 * math.sin(2 * ph)
        c["Couvercle"] = rot(X, angle, self.charniere) @ self.R["Couvercle"]
        self.chaine(c, self.langue[0], langue if langue is not None else self.tient(m))
        return c

    def capacite(self, t):
        """Se referme : plus rien ne l'atteint."""
        f = lisse(0.0, 0.16, t) - lisse(2.7, 3.0, t)
        serre = 0.03 * math.sin(t * 30) * entre(t, 0.16, 0.3, 2.55, 2.7)
        m = mouvement(lacet=3 * math.sin(t * 23) * f, pivot=self.pivot)
        langue = [a.lerp(b, lisse(0.0, 0.1, t) - lisse(2.75, 3.0, t)) for a, b in zip(self.tient(m), self.rentree())]
        c = self.monture(t, m, ph=self.phase(t), ferme=min(1.0, f + serre), langue=langue)
        k = -0.25 * bosse(t, 0.17, 0.05) + rebond(t, 0.2, 0.14, 17, 6) + 0.2 * bosse(t, 2.85, 0.07)
        self.ecraser(c, (1 + 0.04 * f) * (1 - 0.6 * k), (1 + 0.04 * f) * (1 - 0.6 * k), (1 - 0.06 * f) * (1 + k))
        return self.finir(c, m)

    def ulti(self, t):
        """Salve de perles : elle ouvre grand et crache des perles en rafale."""
        ouvre = entre(t, 0.0, 0.25, 1.5, 1.85)
        crache = sum(bosse(t, tir, 0.045) for tir in TIRS_HUITRE)
        m = mouvement(dy=0.1 * crache, tangage=4 * crache + 3 * ouvre, pivot=self.pivot)
        rentre = entre(t, 0.05, 0.25, 1.5, 1.9)
        langue = [a.lerp(b, rentre) for a, b in zip(self.tient(m), self.rentree())]
        langue = [a.lerp(b, min(1.0, crache)) for a, b in zip(langue, self.tiree(0.8))]
        c = self.monture(t, m, ph=self.phase(t), ouvre=ouvre + 0.3 * crache, langue=langue)
        self.ecraser(c, 1 + 0.18 * crache, 1 + 0.18 * crache, 1 - 0.24 * crache)
        return self.finir(c, m)

    def projectile(self, pieces):
        return "perle"


CLASSES = {c.nom: c for c in (PoissonGlobe, PoissonClown, Pieuvre, Blobfish, Crabe, Huitre)}


# ---------------------------------------------------------------------------
# Préparation des pièces
# ---------------------------------------------------------------------------
def nettoyer_scene():
    for o in list(bpy.data.objects):
        n = base_nom(o.name)
        if o.type == "CAMERA" or n in ("Bulle", "Bulle reflet") or n.startswith("Podium"):
            bpy.data.objects.remove(o, do_unlink=True)


def lignes_courbes(objets):
    """Ligne centrale des courbes (tentacules, lèvres) avant de les transformer en maillages."""
    res = {}
    for o in objets:
        if o.type != "CURVE" or not o.data.splines:
            continue
        mw = o.matrix_world
        sp = o.data.splines[0]
        if sp.type == "BEZIER":
            res[o.name] = [mw @ p.co for p in sp.bezier_points]
        else:
            res[o.name] = [mw @ Vector(p.co[:3]) for p in sp.points]
    return res


def preparer(objets):
    """Courbes -> maillages, couleurs cuites, un seul matériau, transformations appliquées (sommets en coordonnées du monde)."""
    objets = E.en_maillage(objets)
    prets = []
    for o in objets:
        if o.type != "MESH" or len(o.data.polygons) == 0:
            continue
        if o.data.users > 1:
            o.data = o.data.copy()
        E.cuire(o)
        if len(o.data.polygons) == 0:
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        E.un_seul_materiau(o)
        prets.append(o)
    for o in prets:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = mw
    bpy.ops.object.select_all(action="DESELECT")
    for o in prets:
        o.select_set(True)
    bpy.context.view_layer.objects.active = prets[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return prets


def poids(o, lien):
    if isinstance(lien, str):
        vg = o.vertex_groups.new(name=lien)
        vg.add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
        return
    _type, noms, pts = lien
    groupes = [o.vertex_groups.new(name=n) for n in noms]
    n = len(noms)
    a = np.array([p[:] for p in pts[:-1]])
    b = np.array([p[:] for p in pts[1:]])
    ab = b - a
    long2 = np.maximum((ab * ab).sum(1), 1e-9)
    for v in o.data.vertices:
        p = np.array(v.co[:])
        u = np.clip(((p - a) * ab).sum(1) / long2, 0.0, 1.0)
        d = np.linalg.norm(a + ab * u[:, None] - p, axis=1)
        k = int(np.argmin(d))
        s = min(max(k + float(u[k]), 0.5), n - 0.5)
        i = min(int(math.floor(s - 0.5)), n - 2) if n > 1 else 0
        f = (s - 0.5 - i) if n > 1 else 0.0
        groupes[i].add([v.index], 1.0 - f, "REPLACE")
        if n > 1 and f > 0:
            groupes[i + 1].add([v.index], f, "REPLACE")


def materiau_apercu():
    """Matériau qui affiche les couleurs des sommets dans les aperçus (Unity a le sien)."""
    m = bpy.data.materials.get(E.NOM_MATERIAU) or bpy.data.materials.new(E.NOM_MATERIAU)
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
    p.inputs["Roughness"].default_value = 0.35
    arbre.links.new(p.outputs[0], sortie.inputs["Surface"])


# ---------------------------------------------------------------------------
# Animations
# ---------------------------------------------------------------------------
def appliquer(arm, perso, cibles, image, dernier):
    for pb in arm.pose.bones:
        b = pb.bone
        T = cibles.get(b.name, perso.R[b.name])
        if b.parent is None:
            B = b.matrix_local.inverted() @ T
        elif b.name not in cibles and b.parent.name not in ("Racine", "Centre"):
            B = Matrix.Identity(4)   # pas de pose à lui (les yeux) : il suit simplement son parent
        else:
            p = b.parent
            cadre = p.matrix_local if p.name in ("Racine", "Centre") else cibles.get(p.name, perso.R[p.name])
            L = p.matrix_local.inverted() @ b.matrix_local
            B = L.inverted() @ cadre.inverted() @ T
        loc, q, s = B.decompose()
        prec = dernier.get(b.name)
        if prec is not None and prec.dot(q) < 0:
            q.negate()
        dernier[b.name] = q.copy()
        pb.location, pb.rotation_quaternion, pb.scale = loc, q, s
        for chemin in ("location", "rotation_quaternion", "scale"):
            pb.keyframe_insert(chemin, frame=image, group=b.name)


def creer_clip(arm, perso, nom, duree, fonction, boucle):
    act = bpy.data.actions.new(nom)
    act.use_fake_user = True
    arm.animation_data_create()
    arm.animation_data.action = act
    n = max(2, round(duree * FPS))
    dernier = {}
    for f in range(n + 1):
        t = f / FPS
        if boucle:
            t %= duree
        appliquer(arm, perso, fonction(t), f + 1, dernier)
    act.use_frame_range = True
    act.frame_start, act.frame_end = 1, n + 1
    print(f"CLIP {perso.nom} {nom} {duree:.2f} s", flush=True)
    return act


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------
def exporter(objets, chemin, anime):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objets:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objets[0]
    types = {"ARMATURE", "MESH"} if anime else {"MESH"}
    bpy.ops.export_scene.fbx(filepath=chemin, use_selection=True, object_types=types, apply_scale_options="FBX_SCALE_ALL",
                             bake_space_transform=not anime, axis_forward="-Z", axis_up="Y", colors_type="SRGB",
                             mesh_smooth_type="FACE", use_mesh_modifiers=False, add_leaf_bones=False,
                             primary_bone_axis="Y", secondary_bone_axis="X", use_armature_deform_only=False,
                             bake_anim=anime, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
                             bake_anim_use_all_actions=anime, bake_anim_force_startend_keying=True, bake_anim_step=1.0,
                             bake_anim_simplify_factor=0.0)
    print(f"FBX {chemin}", flush=True)


def projectile(nom_proj, pieces, dossier):
    """Copie des pièces qui servent de projectile, centrée sur l'origine, nez vers -Y (l'avant)."""
    if nom_proj == "pic":
        m = A.materiau("Pic", A.ORANGE, rugosite=0.3, vernis=0.6)
        obj = A.segment("Pic", m, (0, 0.3, 0), (0, -0.45, 0), 0.12, rayon_fin=0.0, sommets=10)
        copies = [obj]
    else:
        noms = {"pince": ("Pince", "Doigt", "Pouce"), "perle": ("Perle",), "bisou": ("Levre du haut", "Levre du bas")}[nom_proj]
        copies = []
        for o in pieces:
            if base_nom(o.name) in noms and (nom_proj != "pince" or centre_objet(o).x > 0):
                c = o.copy()
                c.data = o.data.copy()
                c.vertex_groups.clear()
                bpy.context.scene.collection.objects.link(c)
                copies.append(c)
    copies = E.preparer(copies)
    obj = E.fusionner(copies, nom_proj)
    co = np.array([v.co[:] for v in obj.data.vertices])
    centre = (co.min(0) + co.max(0)) / 2
    for v in obj.data.vertices:
        v.co = Vector((np.array(v.co[:]) - centre).tolist())
    if nom_proj == "pince":  # la pince vole à plat, pointe vers l'avant
        obj.data.transform(Matrix.Rotation(math.radians(90), 4, "X"))
    E.exporter_fbx([obj], os.path.join(dossier, "Projectiles", f"{nom_proj}.fbx"))
    bpy.data.objects.remove(obj, do_unlink=True)


# ---------------------------------------------------------------------------
# Aperçus
# ---------------------------------------------------------------------------
def apercus(arm, perso, actions, dossier):
    scene = bpy.context.scene
    os.makedirs(dossier, exist_ok=True)
    A.reglages(scene, 480, 360)
    try:
        scene.eevee.taa_render_samples = 16
        scene.eevee.use_raytracing = False
    except Exception:
        pass
    centre = V(0, 0.1, -0.6)
    A.camera(scene, centre, (-0.78, -0.62, 0.32), 8.2, focale=40)
    for act in actions:
        arm.animation_data.action = act
        debut, fin = (int(x) for x in act.frame_range)
        for k in range(6):
            image = round(debut + (fin - debut) * k / 5)
            scene.frame_set(image)
            A.rendre(scene, os.path.join(dossier, f"{act.name}_{k}.png"))


# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Clips faits main : persos/<perso>/<perso>_anim.blend
#   Créé au premier passage avec les clips calculés, nommés « Rouler (calcul) », « Ulti (calcul) »…
#   Pour animer un clip à la main : renommer « Ulti (calcul) » en « Ulti » dans ce fichier, l'animer, enregistrer.
#   Au passage suivant, un clip qui porte le nom exact (Rouler, Capacite, Ulti, Touche) est exporté tel quel.
#   Le script ne réécrit jamais ce fichier (pour rafraîchir les clips calculés : le supprimer).
# ---------------------------------------------------------------------------
CALCUL = " (calcul)"


def clips_faits_main(chemin, clips):
    if not os.path.exists(chemin):
        return {}
    with bpy.data.libraries.load(chemin, link=False) as (source, dest):
        noms = [n for n, *_ in clips if n in source.actions]
        dest.actions = list(noms)  # Blender remplace les noms par les actions dans la liste donnée
    faits = dict(zip(noms, dest.actions))
    for n, duree, _f, _b in clips:
        act = faits.get(n)
        if act is None:
            continue
        act.use_fake_user = True
        debut, fin = act.frame_range
        print(f"CLIP {n} : fait main ({(fin - debut) / FPS:.2f} s)", flush=True)
        if abs((fin - debut) / FPS - duree) > 0.5 / FPS:
            print(f"ATTENTION {n} : {(fin - debut) / FPS:.2f} s au lieu de {duree:.2f} s, recaler les scripts Unity (Capacites)", flush=True)
    return faits


def sauver_atelier(chemin, actions):
    """Copie de la scène (perso riggé + clips calculés renommés « … (calcul) ») pour animer à la main."""
    for act in actions:
        act.name += CALCUL
    try:
        bpy.ops.wm.save_as_mainfile(filepath=chemin, copy=True)
    finally:
        for act in actions:
            act.name = act.name[:-len(CALCUL)]
    print(f"ATELIER {chemin}", flush=True)


def os_seabob(o, sb):
    """Pièce du seabob -> son os : l'aileron porte son anse et sa poignée ; le reste (coque, nez, siège) suit l'os Seabob.
    Les clips calculés laissent ces os immobiles : ils sont là pour animer à la main."""
    n = base_nom(o.name)
    s = "D" if centre_objet(o).x > sb.position.x else "G"
    if n in ("Aileron", "Anse", "Poignee"):
        return f"Seabob_Aileron_{s}"
    if n == "Stabilisateur":
        return f"Seabob_Stabilisateur_{s}"
    if n in ("Tuyere", "Jet"):
        return "Seabob_Jet"
    if n == "Derive":
        return "Seabob_Derive"
    return "Seabob"


def traiter(nom, dossier_unity, avec_apercus):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(CREA, "persos", nom, f"{nom}.blend"))
    nettoyer_scene()
    A.debut(nom)
    pieces = [o for o in bpy.data.objects if o.type in ("MESH", "CURVE")]
    charniere = bpy.data.objects.get("Charniere")
    lignes = lignes_courbes(pieces)

    sb = S.Seabob(S.PLACES[nom], *S.COULEURS[nom])
    avant = set(bpy.data.objects)
    sb.construire(sillage=False)
    pieces_seabob = [o for o in bpy.data.objects if o not in avant and o.type in ("MESH", "CURVE")]

    perso = CLASSES[nom](sb)
    perso.lignes = lignes
    if charniere is not None:
        perso.charniere = charniere.matrix_world.translation.copy()
        perso.fermeture = -math.degrees(charniere.matrix_world.to_euler().x)

    pieces = preparer(pieces)
    nom_proj = perso.projectile(pieces)
    if nom_proj:
        projectile(nom_proj, pieces, dossier_unity)
    pieces_seabob = preparer(pieces_seabob)
    if charniere is not None:
        bpy.data.objects.remove(charniere, do_unlink=True)

    liste = perso.definir(pieces)
    arm = creer_squelette(liste)
    perso.R = {b.name: b.matrix_local.copy() for b in arm.data.bones}
    perso.L = {b.name: b.length for b in arm.data.bones}
    perso.parents = {b.name: b.parent.name if b.parent else None for b in arm.data.bones}

    for o in pieces:
        poids(o, perso.lien[o.name])
    for o in pieces_seabob:
        poids(o, os_seabob(o, sb))
    bpy.ops.object.select_all(action="DESELECT")
    tout = pieces + pieces_seabob
    for o in tout:
        o.select_set(True)
    bpy.context.view_layer.objects.active = tout[0]
    bpy.ops.object.join()
    modele = bpy.context.view_layer.objects.active
    modele.name = modele.data.name = nom
    modele.parent = arm
    mod = modele.modifiers.new("Squelette", "ARMATURE")
    mod.object = arm

    sans_poids = sum(1 for v in modele.data.vertices if not v.groups)
    tris = sum(len(p.vertices) - 2 for p in modele.data.polygons)
    print(f"MODELE {nom} : {len(modele.data.vertices)} sommets, {tris} triangles, {len(arm.data.bones)} os, sans poids {sans_poids}", flush=True)

    bpy.context.scene.render.fps, bpy.context.scene.render.fps_base = FPS, 1.0  # les .blend de l'équipe sont à 24 images/s
    chemin_anim = os.path.join(CREA, "persos", nom, f"{nom}_anim.blend")
    faits_main = clips_faits_main(chemin_anim, perso.clips())
    arm.animation_data_create()
    actions = [faits_main.get(n) or creer_clip(arm, perso, n, d, f, b) for n, d, f, b in perso.clips()]
    arm.animation_data.action = actions[0]
    exporter([arm, modele], os.path.join(dossier_unity, "Coureurs", f"{nom}.fbx"), anime=True)
    if not os.path.exists(chemin_anim):
        sauver_atelier(chemin_anim, actions)

    if avec_apercus:
        materiau_apercu()
        apercus(arm, perso, actions, os.path.join(CREA, "persos", nom, "animations"))


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    qui = PERSOS if args[0] == "tous" else [args[0]]
    # Blender en français nomme les nouveaux nœuds en français : atelier.py ne retrouverait pas « Principled BSDF »
    vue = bpy.context.preferences.view
    traduire = vue.use_translate_new_dataname
    vue.use_translate_new_dataname = False
    try:
        for nom in qui:
            traiter(nom, os.path.abspath(args[1]), len(args) > 2 and args[2] == "apercus")
    finally:
        vue.use_translate_new_dataname = traduire
