# Le seabob : le scooter sous-marin que chaque perso chevauche pendant la course (avant = -Y, comme les persos).
# Coque fuselée, siège, deux ailerons avant avec une poignée au bout (pour les nageoires, tentacules et pinces),
# une petite poignée sur le nez (pour la langue de l'huître) et le jet à l'arrière.
import math
import random

from mathutils import Vector

import atelier as A

SOMBRE = "1A0B4C"
AILE_Y = -0.45  # position des ailerons le long de la coque

# Couleurs de coque et de liseré de chaque perso : on reconnaît chacun pendant la course
COULEURS = {
    "poisson-globe": (A.VIOLET, A.JAUNE),
    "poisson-clown": (A.CYAN, "FFFFFF"),
    "pieuvre": (A.JAUNE, A.VIOLET),
    "blobfish": (A.ORANGE, "FFFFFF"),
    "crabe": ("2E2470", A.JAUNE),
    "huitre": ("FF6F91", "FFFFFF"),
}

# Où se trouve le seabob par rapport au perso (le perso est à l'origine, posé sur le siège)
PLACES = {
    "poisson-globe": (0, 0.2, -1.13),
    "poisson-clown": (0, 0.0, -1.1),
    "pieuvre": (0, 0.12, -1.0),
    "blobfish": (0, -0.1, -1.5),
    "crabe": (0, -0.6, -1.4),
    "huitre": (0, -0.3, -1.67),
}

# Comment chacun se tient (texte des planches)
PRISES = {
    "poisson-globe": "nageoires",
    "poisson-clown": "nageoires",
    "pieuvre": "tentacules enroulées",
    "blobfish": "nageoires (molles)",
    "crabe": "pinces",
    "huitre": "langue",
}


class Seabob:
    def __init__(self, position=(0, 0, 0), coque=A.ORANGE, lisere=A.JAUNE):
        self.position = Vector(position)
        self.coque, self.lisere = coque, lisere
        self.prises = {}
        self.os = {}   # pièces mobiles -> (tête, queue) de leur os, pour animer.py
        self.arriere = self.position

    def poignee(self, cote):
        """Centre de la poignée gauche (cote = -1), droite (+1) ou du nez (0)."""
        return self.prises[cote].copy()

    # --- construction -------------------------------------------------------
    def construire(self, sillage=True):
        p = self.position
        m_coque = A.degrade("Coque", "Z", [(0.0, SOMBRE), (0.45, self.lisere), (0.52, self.coque)],
                            rugosite=0.25, vernis=0.8, constant=True)
        m_uni = A.materiau("Coque unie", self.coque, rugosite=0.25, vernis=0.8)
        m_lisere = A.materiau("Lisere", self.lisere, rugosite=0.3, vernis=0.6)
        m_sombre = A.materiau("Caoutchouc", SOMBRE, rugosite=0.55, vernis=0.1)
        m_siege = A.materiau("Siege", "2E1A63", rugosite=0.65, vernis=0.1)
        m_anse = A.materiau("Anses", "F2F0FF", rugosite=0.25, vernis=0.6)
        m_phare = A.materiau("Phares", A.CYAN_CLAIR, emission=4.0)
        m_jet = A.materiau("Jet", A.CYAN, emission=6.0)

        def profil(v):
            avant, arriere = max(0.0, -v.y), max(0.0, v.y)
            x = v.x * (1 - 0.35 * avant ** 1.5) * (1 + 0.08 * arriere)
            y = v.y if v.y < 0.8 else 0.8 + (v.y - 0.8) * 0.35  # arrière tronqué pour la tuyère
            z = v.z * (0.7 if v.z < 0 else 1 - 0.3 * avant)
            return Vector((x, y, z))

        coque = A.sphere("Coque", m_coque, p + Vector((0, -0.15, 0)), 1.0, echelle=(0.8, 1.6, 0.44), segments=48, anneaux=24)
        A.deformer(coque, profil)

        nez = A.sur(coque, (0, -1, 0))
        A.sphere("Pare-chocs", m_sombre, nez + Vector((0, 0.07, -0.01)), 1.0, echelle=(0.3, 0.14, 0.17))
        for cote in (-1, 1):
            A.sphere("Phare", m_phare, A.sur(coque, (0.45 * cote, -1, 0.25), 0.02), 0.075, segments=16, anneaux=8)

        # siège : le perso s'y enfonce un peu, comme dans un kart
        A.sphere("Siege", m_siege, p + Vector((0, 0.05, 0.36)), 1.0, echelle=(0.62, 0.9, 0.13))

        # ailerons avant, avec une anse et sa poignée près du bout
        for cote in (-1, 1):
            racine = p + Vector((0.45 * cote, AILE_Y + 0.03, 0.06))
            bout = p + Vector((1.38 * cote, AILE_Y + 0.15, 0.3))
            A.fuseau("Aileron", m_lisere, racine, bout, 0.36, 0.08, plat=(0, 0, 1), depassement=0.06)
            centre = p + Vector((1.18 * cote, AILE_Y + 0.13, 0.29))
            A.arc("Anse", m_anse, centre, (0, -1, 0), 0.19, 0.045, moitie="haut", echelle=(1.0, 1.3, 1.0))
            prise = centre + Vector((0, 0, 0.19 * 1.3))
            A.cylindre("Poignee", m_sombre, prise, 0.065, 0.15, direction=(1, 0, 0), sommets=16)
            self.prises[cote] = prise
            self.os[f"Aileron_{'D' if cote > 0 else 'G'}"] = (racine, bout)

        # petite poignée sur le nez
        haut_nez = A.sur(coque, (0, -1, 0.3), 0.03)
        A.arc("Anse du nez", m_anse, haut_nez, (0, -1, 0), 0.17, 0.042, moitie="haut")
        prise = haut_nez + Vector((0, 0, 0.17))
        A.cylindre("Poignee du nez", m_sombre, prise, 0.06, 0.13, direction=(1, 0, 0), sommets=16)
        self.prises[0] = prise

        # jet et stabilisateurs à l'arrière
        self.arriere = A.sur(coque, (0, 1, 0))
        A.tore("Tuyere", m_sombre, self.arriere + Vector((0, -0.02, 0)), 0.17, 0.06, direction=(0, 1, 0), segments=(24, 8))
        A.disque("Jet", m_jet, self.arriere + Vector((0, 0.01, 0)), 0.15, (0, 1, 0), sommets=24)
        self.os["Jet"] = (self.arriere, self.arriere + Vector((0, 0.35, 0)))
        for cote in (-1, 1):
            a, b = p + Vector((0.3 * cote, 0.95, -0.02)), p + Vector((0.85 * cote, 1.35, -0.2))
            A.fuseau("Stabilisateur", m_lisere, a, b, 0.17, 0.05, plat=(0, 0, 1))
            self.os[f"Stabilisateur_{'D' if cote > 0 else 'G'}"] = (a, b)
        a, b = p + Vector((0, 0.95, 0.22)), p + Vector((0, 1.32, 0.55))
        A.fuseau("Derive", m_uni, a, b, 0.17, 0.05, plat=(1, 0, 0))
        self.os["Derive"] = (a, b)

        if sillage:
            self.sillage()

    def sillage(self, nombre=26, graine=3, longueur=3.2, decor=False):
        """Traînée de bulles derrière le jet (effet de vitesse)."""
        m_bulle = A.materiau("Bulles sillage", A.CYAN_CLAIR, rugosite=0.05, vernis=1.0, alpha=0.35)
        hasard = random.Random(graine)
        for i in range(nombre):
            t = i / (nombre - 1)
            ecart = 0.06 + 0.5 * t
            position = self.arriere + Vector((hasard.uniform(-ecart, ecart), 0.2 + longueur * t + hasard.uniform(-0.08, 0.08),
                                              hasard.uniform(-ecart, ecart) * 0.7 + 0.35 * t * t))
            rayon = (0.04 + 0.1 * t) * hasard.uniform(0.6, 1.1)
            A.sphere("Bulle sillage", m_bulle, position, rayon, segments=12, anneaux=6, decor=decor)
            A.sphere("Bulle reflet", A.reflet(), position + Vector((-0.3, -0.5, 0.45)).normalized() * rayon * 0.72,
                     rayon * 0.22, segments=8, anneaux=4, decor=decor)

    # --- façons de s'y tenir -------------------------------------------------
    def agripper(self, nom, mat, racine, cote, largeur, epaisseur=0.06):
        """Nageoire étirée depuis 'racine' jusqu'à une poignée, le bout replié par-dessus vers l'avant."""
        barre = self.prises[cote]
        prise = barre + Vector((0, 0.02, 0.07 + epaisseur))
        u = (prise - Vector(racine)).normalized()
        plat = u.cross(Vector((1, 0, 0)))
        if plat.length < 0.3:
            plat = Vector((0, 0, 1))
        A.fuseau(nom, mat, racine, prise, largeur, epaisseur, plat=plat, depassement=0.05, segments=16, anneaux=8)
        A.fuseau(nom + " (bout)", mat, prise + Vector((0, -0.05, -0.01)), barre + Vector((0, -0.12, -0.07)),
                 largeur * 0.85, epaisseur, plat=(0, -1, 0.7), depassement=0.03, segments=16, anneaux=8)

    def enrouler(self, cote, approche, rayons_approche, rayon_tube, tours=1.6, sens=1):
        """Points et rayons d'un tube qui arrive par 'approche' puis s'enroule autour d'une poignée (axe X)."""
        centre = self.prises[cote]
        r = 0.07 + rayon_tube * 0.9  # rayon de la poignée + celui du tube
        n = int(tours * 8)
        points, rayons = [Vector(q) for q in approche], list(rayons_approche)
        for k in range(n + 1):
            phi = 2 * math.pi * tours * k / n
            x = sens * (-0.08 + 0.13 * phi / (2 * math.pi))
            points.append(centre + Vector((x, -r * math.sin(phi), r * math.cos(phi))))
            rayons.append(rayon_tube * (1 - 0.55 * k / n))
        return points, rayons
