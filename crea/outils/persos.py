# Les persos du jeu de course sous-marin.
# Chaque fonction construit son perso à l'origine, tourné vers -Y, posé sur un podium dont le dessus est à z = -1.45.
import math

import bmesh
from mathutils import Matrix, Vector

import atelier as A


def yeux():
    return (A.materiau("Blanc des yeux", "F7FBFF", rugosite=0.2, vernis=0.6),
            A.materiau("Pupilles", "12082E", rugosite=0.35, vernis=0.0))


def joues(centre, echelle, x, z, hexa="FF9AB5"):
    m = A.materiau("Joues", hexa, rugosite=0.5, vernis=0.0, alpha=0.55)
    for cote in (-1, 1):
        d = Vector((x * cote, -0.76, z)).normalized()
        A.disque("Joue", m, A.surface(centre, echelle, d, -0.005), 0.15, d, haut=(0, 0, 1), echelle=(1.0, 0.7, 1.0))


def bras(m, x, y, z, longueur=0.27, largeur=0.18, seabob=None):
    """Petites nageoires sur les côtés, qui ressortent comme des bras ; sur un seabob, elles s'étirent jusqu'aux poignées."""
    for cote in (-1, 1):
        if seabob is None:
            A.sphere("Nageoire", m, (x * cote, y, z), 1.0, echelle=(0.06, longueur, largeur),
                     rotation=(-10, 18 * cote, 38 * cote), segments=16, anneaux=8)
        else:
            seabob.agripper("Nageoire", m, Vector((x * cote * 0.92, y, z)), cote, largeur)


def pince_agrippee(m_pince, m_bout, barre, s):
    """Pince refermée par le dessus sur une poignée (axe X) : un doigt devant, l'autre derrière.
    Renvoie le haut de la pince, où arrive l'avant-bras."""
    A.sphere("Pince", m_pince, barre + Vector((0, 0, 0.36 * s)), 1.0, echelle=(0.3 * s, 0.27 * s, 0.34 * s))
    A.fuseau("Doigt", m_bout, barre + Vector((0, -0.13 * s, 0.24 * s)), barre + Vector((0, -0.06 * s, -0.2 * s)),
             0.13 * s, 0.12 * s, plat=(0, -1, 0), depassement=0.03)
    A.fuseau("Pouce", m_bout, barre + Vector((0, 0.13 * s, 0.24 * s)), barre + Vector((0, 0.06 * s, -0.17 * s)),
             0.11 * s, 0.1 * s, plat=(0, 1, 0), depassement=0.03)
    return barre + Vector((0, 0, 0.6 * s))


# ---------------------------------------------------------------------------
def poisson_globe(seabob=None):
    A.debut("poisson-globe")
    m_corps = A.degrade("Corps", "Z", [(0.22, "FFF6CC"), (0.52, A.JAUNE), (1.0, "FFC400")], rugosite=0.35, vernis=0.5)
    m_piquant = A.materiau("Piquants", A.ORANGE, rugosite=0.4, vernis=0.4)
    m_nageoire = A.materiau("Nageoires", A.ORANGE, rugosite=0.4, vernis=0.3)
    blanc, pupille = yeux()
    m_lunettes = A.materiau("Lunettes", A.VIOLET, rugosite=0.3, vernis=0.7)
    m_elastique = A.materiau("Elastique", A.VIOLET_FONCE, rugosite=0.55, vernis=0.1)
    m_verre = A.materiau("Verres", A.CYAN_CLAIR, rugosite=0.05, vernis=1.0, alpha=0.1)
    m_levres = A.materiau("Levres", "FF6F91", rugosite=0.25, vernis=0.7)
    m_bouche = A.materiau("Bouche", A.INDIGO, rugosite=0.6, vernis=0.0)
    m_bulle = A.materiau("Bulle", A.CYAN_CLAIR, rugosite=0.05, vernis=1.0, alpha=0.3)

    echelle = (1.0, 0.97, 0.94)
    A.sphere("Corps", m_corps, (0, 0, 0), 1.0, echelle=echelle, segments=32, anneaux=16)

    hauteur = 0.30
    for cote, regard in ((-1, (0.05, -1, 0.07)), (1, (0.12, -1, -0.05))):  # regard un peu ahuri
        d = Vector((0.42 * cote, -0.85, hauteur)).normalized()
        A.oeil(d * 0.86, d, 0.26, blanc, pupille, regard=Vector(regard) * 0.35, taille_pupille=0.54)
        A.tore("Cadre lunettes", m_lunettes, d * 1.1, 0.3, 0.06, direction=d, segments=(24, 8))
        A.cylindre("Verre", m_verre, d * 1.16, 0.29, 0.025, direction=d)
        A.disque("Eclat verre", A.reflet(), d * 1.18 + Vector((-0.1 * cote, 0, 0.13)), 0.07, d, echelle=(1.0, 0.45, 1.0),
                 sommets=12)
    rayon_tete = math.sqrt(1 - hauteur ** 2) * 0.99
    A.tore("Elastique", m_elastique, (0, 0, hauteur * 0.94), rayon_tete, 0.045, segments=(40, 6))

    d_bouche = Vector((0, -1, -0.2)).normalized()
    A.tore("Levres", m_levres, d_bouche * 0.99, 0.15, 0.08, direction=d_bouche, haut=(0, 0, 1), echelle=(1.35, 0.85, 1.0),
           segments=(24, 10))
    A.cylindre("Bouche", m_bouche, d_bouche * 1.0, 0.1, 0.02, direction=d_bouche, haut=(0, 0, 1), echelle=(1.3, 0.75, 1.0),
               sommets=16)
    joues((0, 0, 0), echelle, 0.6, -0.08)

    bras(m_nageoire, 1.0, 0.08, -0.2, seabob=seabob)
    A.sphere("Nageoire dorsale", m_nageoire, (0, 0.6, 0.8), 1.0, echelle=(0.05, 0.24, 0.16), rotation=(-37, 0, 0),
             segments=16, anneaux=8)
    A.sphere("Queue base", m_nageoire, (0, 1.0, -0.02), 1.0, echelle=(0.12, 0.16, 0.12), segments=16, anneaux=8)
    for cote in (-1, 1):
        A.sphere("Queue", m_nageoire, (0, 1.18, 0.14 * cote), 1.0, echelle=(0.06, 0.28, 0.17), rotation=(32 * cote, 0, 0),
                 segments=16, anneaux=8)

    # Piquants : cônes répartis régulièrement (sphère de Fibonacci), sauf sur le visage, l'élastique, les nageoires et la queue
    bm = bmesh.new()
    nombre, angle_or = 110, math.pi * (3 - math.sqrt(5))
    for i in range(nombre):
        z = 1 - (i + 0.5) / nombre * 2
        r = math.sqrt(1 - z * z)
        d = Vector((math.cos(i * angle_or) * r, math.sin(i * angle_or) * r, z))
        if d.dot(Vector((0, -1, 0.05)).normalized()) > 0.55 or abs(d.z - hauteur * 0.94) < 0.11:
            continue
        if (abs(d.x) > 0.8 and d.z < 0.15 and d.y < 0.4) or d.y > 0.82 or (d.y > 0.4 and d.z > 0.62):
            continue
        longueur = 0.26
        centre = Vector((d.x, d.y * 0.97, d.z * 0.94)) * (1 + longueur / 2 - 0.05)
        rotation = Vector((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.1, radius2=0.03,
                              depth=longueur, matrix=Matrix.Translation(centre) @ rotation)
    A.maillage("Piquants", bm, m_piquant)

    A.sphere("Bulle bouche", m_bulle, d_bouche * 1.25 + Vector((0.18, 0, 0.05)), 0.07, decor=True)


# ---------------------------------------------------------------------------
def poisson_clown(seabob=None):
    A.debut("poisson-clown")
    orange, blanc_bande, contour = "FF8A00", "FFFFFF", A.INDIGO
    # bandes blanches bordées de noir le long du corps (de l'avant vers l'arrière)
    m_corps = A.degrade("Corps clown", "Y", [
        (0.0, orange), (0.25, contour), (0.27, blanc_bande), (0.38, contour), (0.40, orange),
        (0.585, contour), (0.605, blanc_bande), (0.70, contour), (0.72, orange)], rugosite=0.32, vernis=0.5, constant=True)
    m_nageoire = A.bordure("Nageoires clown", orange, contour, seuil=0.72)
    m_nez = A.materiau("Nez de clown", "FF2E4D", rugosite=0.15, vernis=1.0)
    m_bouche = A.materiau("Bouche", "3A1030", rugosite=0.6, vernis=0.0)
    m_langue = A.materiau("Langue", "FF7FA8", rugosite=0.35, vernis=0.4)
    m_dents = A.materiau("Dents", "FFFFFF", rugosite=0.25, vernis=0.6)
    blanc, pupille = yeux()

    centre, echelle = Vector((0, 0.05, 0)), (0.78, 1.1, 0.92)
    A.sphere("Corps", m_corps, centre, 1.0, echelle=echelle, segments=32, anneaux=16)

    for cote in (-1, 1):
        d = Vector((0.5 * cote, -0.86, 0.3)).normalized()
        A.oeil(A.surface(centre, echelle, d, 0.12), d, 0.24, blanc, pupille, regard=(0, 0, 0.12))

    A.sphere("Nez", m_nez, A.surface(centre, echelle, (0, -1, 0.02)) + Vector((0, -0.06, 0)), 0.17)
    bouche = A.surface(centre, echelle, (0, -1, -0.36), 0.05)
    A.sphere("Bouche", m_bouche, bouche, 1.0, echelle=(0.3, 0.1, 0.14))
    A.sphere("Langue", m_langue, bouche + Vector((0, -0.05, -0.06)), 1.0, echelle=(0.16, 0.06, 0.06))
    for cote in (-1, 1):
        A.sphere("Dent", m_dents, bouche + Vector((0.065 * cote, -0.075, 0.07)), 1.0, echelle=(0.055, 0.03, 0.075),
                 segments=12, anneaux=8)
    joues(centre, echelle, 0.55, -0.12)

    A.sphere("Nageoire dorsale", m_nageoire, (0, 0.05, 0.86), 1.0, echelle=(0.06, 0.5, 0.32), rotation=(-6, 0, 0),
             segments=24, anneaux=12)
    A.sphere("Nageoire dorsale arriere", m_nageoire, (0, 0.62, 0.72), 1.0, echelle=(0.05, 0.3, 0.22), rotation=(-25, 0, 0),
             segments=16, anneaux=8)
    bras(m_nageoire, 0.78, -0.2, -0.25, longueur=0.24, largeur=0.16, seabob=seabob)
    for cote in (-1, 1):
        A.sphere("Nageoire ventrale", m_nageoire, (0.3 * cote, -0.3, -0.86), 1.0, echelle=(0.04, 0.16, 0.12),
                 rotation=(20, 0, 15 * cote), segments=12, anneaux=8)
    A.sphere("Queue base", m_corps, (0, 1.0, 0), 1.0, echelle=(0.3, 0.3, 0.4), segments=24, anneaux=12)
    A.sphere("Queue", m_nageoire, (0, 1.38, 0), 1.0, echelle=(0.06, 0.34, 0.44), segments=24, anneaux=12)


# ---------------------------------------------------------------------------
def pieuvre(seabob=None):
    A.debut("pieuvre")
    m_peau = A.degrade("Peau pieuvre", "Z", [(0.0, "C59BFF"), (0.45, A.VIOLET), (1.0, "6B35C8")], rugosite=0.32, vernis=0.5)
    m_taches = A.materiau("Taches", "D9C2FF", rugosite=0.35, vernis=0.3)
    m_bonnet = A.materiau("Bonnet de bain", A.CYAN, rugosite=0.25, vernis=0.6)
    m_bande = A.materiau("Bande du bonnet", "FFFFFF", rugosite=0.3, vernis=0.4)
    m_bouche = A.materiau("Bouche", "3A1030", rugosite=0.6, vernis=0.0)
    m_langue = A.materiau("Langue", "FF7FA8", rugosite=0.3, vernis=0.6)
    blanc, pupille = yeux()

    centre, echelle = Vector((0, 0.12, 0.3)), (0.95, 0.92, 1.05)
    A.sphere("Tete", m_peau, centre, 1.0, echelle=echelle, segments=32, anneaux=16)

    # bonnet de bain : une calotte un peu plus grande qui dépasse sur le haut de la tête, avec une bande blanche
    A.sphere("Bonnet", m_bonnet, centre + Vector((0, 0.0, 0.28)), 1.0, echelle=(0.99, 0.96, 0.86), segments=32, anneaux=16)
    A.arc("Bande", m_bande, centre + Vector((0, 0.0, 0.28)), (1, 0, 0), 1.0, 0.05, moitie="haut", haut=(0, 0, 1),
          echelle=(0.985, 0.885, 1.0))

    for cote, regard in ((-1, (0.12, 0, 0.14)), (1, (0.04, 0, 0.18))):
        d = Vector((0.42 * cote, -0.86, -0.08)).normalized()
        A.oeil(A.surface(centre, echelle, d, 0.12), d, 0.28, blanc, pupille, regard=regard)

    sourire = A.surface(centre, echelle, (0, -1, -0.5), 0.02)
    A.arc("Sourire", m_bouche, sourire, Vector((0, -1, -0.35)), 0.16, 0.04, moitie="bas")
    A.sphere("Langue", m_langue, sourire + Vector((0.07, -0.06, -0.17)), 1.0, echelle=(0.09, 0.05, 0.13), rotation=(15, 0, -15))
    joues(centre, echelle, 0.62, -0.32, hexa="FF8FC8")

    for i, direction in enumerate([(0.75, 0.3, 0.1), (-0.8, 0.25, 0.0), (0.55, 0.65, -0.15), (-0.45, 0.75, 0.05),
                                   (0.0, 0.95, -0.1), (0.85, -0.05, -0.25), (-0.85, -0.1, -0.3)]):
        d = Vector(direction).normalized()
        A.disque("Tache", m_taches, A.surface(centre, echelle, d, -0.005), 0.07 + 0.03 * (i % 3), d)

    # 8 tentacules autour de la base ; celle de devant à droite fait coucou
    z = lambda h: Vector((0, 0, h))
    if seabob is not None:
        tentacules_seabob(m_peau, seabob)
        return
    for i in range(8):
        angle = math.radians(22.5 + 45 * i)
        u = Vector((math.cos(angle), math.sin(angle), 0))
        if i == 7:
            points = [u * 0.35 + z(-0.45), u * 0.85 + z(-0.65), u * 1.3 + z(-0.3), u * 1.42 + z(0.2), u * 1.25 + z(0.6),
                      u * 1.05 + z(0.68)]
        else:
            ondulation = Vector((-u.y, u.x, 0)) * 0.15 * math.sin(i * 1.7)
            points = [u * 0.35 + z(-0.45), u * 0.8 + z(-1.0), u * 1.15 + z(-1.3), u * 1.55 + z(-1.32),
                      u * 1.85 + z(-1.12) + ondulation, u * 1.72 + z(-0.88) + ondulation]
        A.tube("Tentacule", m_peau, points, [0.24, 0.21, 0.17, 0.13, 0.08, 0.0])


def tentacules_seabob(m_peau, seabob):
    """Sur le seabob : les deux tentacules de devant s'enroulent autour des poignées, une fait la fête en l'air,
    les autres flottent derrière à cause de la vitesse."""
    z = lambda h: Vector((0, 0, h))
    for i in range(8):
        angle = math.radians(22.5 + 45 * i)
        u = Vector((math.cos(angle), math.sin(angle), 0))
        base = u * 0.35 + z(-0.45)
        if i in (5, 6):
            cote = -1 if i == 5 else 1
            prise = seabob.poignee(cote)
            approche = [base, base.lerp(prise, 0.22) + z(0.08), base.lerp(prise, 0.55) + z(0.22),
                        prise + Vector((-0.17 * cote, 0.04, 0.16))]
            points, rayons = seabob.enrouler(cote, approche, [0.24, 0.2, 0.15, 0.12], 0.1, tours=1.6, sens=cote)
            A.tube("Tentacule", m_peau, points, rayons)
            continue
        if i == 7:  # youhou !
            points = [base, u * 0.85 + z(-0.4), u * 1.3 + z(-0.05), u * 1.42 + z(0.5), u * 1.22 + z(1.0), u * 1.0 + z(1.12)]
        else:
            s1, s2 = math.sin(i * 1.7), math.cos(i * 1.3)
            cote = u.x
            points = [base, u * 0.8 + z(-0.48), Vector((cote * 0.95, 0.85 + 0.2 * u.y, -0.42 + 0.1 * s1)),
                      Vector((cote * 1.05 + 0.12 * s2, 1.55, -0.3 + 0.15 * s1)),
                      Vector((cote * 1.1, 2.2, -0.45 - 0.12 * s2)), Vector((cote * 1.0, 2.7, -0.28))]
        A.tube("Tentacule", m_peau, points, [0.24, 0.21, 0.17, 0.13, 0.08, 0.0])


# ---------------------------------------------------------------------------
def blobfish(seabob=None):
    A.debut("blobfish")
    m_peau = A.degrade("Peau blobfish", "Z", [(0.0, "FFD6DF"), (0.5, "F7AFC0"), (1.0, "EE9BB0")], rugosite=0.22, vernis=0.7)
    m_nez = A.materiau("Nez", "E57D97", rugosite=0.22, vernis=0.7)
    m_bandeau = A.degrade("Bandeau", "Z", [(0.0, A.ORANGE), (0.38, "FFFFFF"), (0.62, A.ORANGE)], rugosite=0.6, vernis=0.1,
                          constant=True, plage=(-0.08, 0.08))
    m_bouche = A.materiau("Bouche", "5A1E3C", rugosite=0.6, vernis=0.0)
    m_sueur = A.materiau("Goutte de sueur", "8FE6FF", rugosite=0.05, vernis=1.0)
    blanc, pupille = yeux()

    # un seul blob qui s'affaisse : plus large en bas, avec le bas du visage qui tombe vers l'avant
    def affaisser(v):
        bas = max(0.0, -v.z)
        return Vector((v.x * (1 + 0.3 * bas),
                       v.y * (1 + 0.15 * bas) - 0.25 * bas * max(0.0, -v.y),
                       v.z * (0.8 if v.z < 0 else 1.0)))

    centre = Vector((0, 0.05, -0.5))  # posé bas : il a l'air lourd et avachi
    corps = A.sphere("Corps", m_peau, centre, 1.0, echelle=(1.05, 0.95, 0.85), segments=40, anneaux=20)
    A.deformer(corps, affaisser)

    # gros nez mou qui pendouille
    nez = A.sur(corps, (0, -1, 0.0), 0.1)
    A.sphere("Nez", m_nez, nez + Vector((0, -0.05, -0.1)), 1.0, echelle=(0.24, 0.21, 0.3), rotation=(-18, 0, 0))

    for cote in (-1, 1):
        centre_oeil = A.sur(corps, (0.42 * cote, -0.85, 0.42), 0.05)
        # le regard tombe vers le bas, et la paupière à moitié fermée (coin extérieur tombant) donne l'air blasé
        A.oeil(centre_oeil, (0.12 * cote, -1, -0.3), 0.2, blanc, pupille)
        A.demi_sphere("Paupiere", m_peau, centre_oeil, 0.2 * 1.13, avant=(0, -1, 0),
                      haut=(math.sin(math.radians(20)) * cote, -0.15, math.cos(math.radians(20))))

    # moue sous le nez (on voit ses deux bouts de chaque côté)
    A.arc("Moue", m_bouche, A.sur(corps, (0, -1, -0.35), -0.01), (0, -1, -0.2), 0.26, 0.045, moitie="haut")

    # bandeau d'athlète plaqué sur le front, et une goutte de sueur
    depuis = centre + Vector((0, 0, 0.6))
    rayon_x = (A.sur(corps, (1, 0, 0), depuis=depuis) - depuis).length
    rayon_y = (A.sur(corps, (0, -1, 0), depuis=depuis) - depuis).length
    A.tore("Bandeau", m_bandeau, depuis, 1.0, 0.09, echelle=(rayon_x - 0.03, rayon_y - 0.03, 1.7), segments=(48, 10))
    A.sphere("Goutte", m_sueur, A.sur(corps, (0.7, -0.5, 0.75), -0.03), 1.0, echelle=(0.06, 0.05, 0.09))

    bras(A.materiau("Nageoires", "F49AB0", rugosite=0.22, vernis=0.6), 1.12, 0.15, centre.z - 0.1, longueur=0.2, largeur=0.14,
         seabob=seabob)
    A.sphere("Queue base", m_peau, (0, 0.98, centre.z), 1.0, echelle=(0.18, 0.2, 0.18), segments=16, anneaux=8)
    A.sphere("Queue", m_peau, (0, 1.18, centre.z), 1.0, echelle=(0.05, 0.22, 0.24), segments=16, anneaux=8)


# ---------------------------------------------------------------------------
def crabe(seabob=None):
    A.debut("crabe")
    m_carapace = A.degrade("Carapace", "Z", [(0.0, "FF9F80"), (0.45, "F25C3B"), (1.0, "E3402A")], rugosite=0.35, vernis=0.5)
    m_patte = A.materiau("Pattes", "F0583A", rugosite=0.35, vernis=0.4)
    m_bout = A.materiau("Bouts des pinces", "A32716", rugosite=0.35, vernis=0.5)
    m_verres = A.materiau("Lunettes de soleil", A.INDIGO, rugosite=0.08, vernis=1.0)
    m_monture = A.materiau("Monture", A.JAUNE, rugosite=0.3, vernis=0.6)
    m_bouche = A.materiau("Bouche", "3A1030", rugosite=0.6, vernis=0.0)
    blanc, pupille = yeux()

    centre, echelle = Vector((0, 0, -0.55)), (1.2, 0.88, 0.55)
    A.sphere("Carapace", m_carapace, centre, 1.0, echelle=echelle, segments=32, anneaux=16)

    # yeux au bout de tiges, qui regardent par-dessus les lunettes de soleil
    centres_yeux = []
    for cote in (-1, 1):
        base, sommet = Vector((0.3 * cote, -0.48, -0.15)), Vector((0.38 * cote, -0.62, 0.3))
        A.segment("Tige", m_patte, base, sommet, 0.065)
        centre_oeil = sommet + Vector((0.02 * cote, -0.02, 0.15))
        A.oeil(centre_oeil, (0, -1, 0.05), 0.2, blanc, pupille, regard=(0, 0, 0.45))
        centres_yeux.append(centre_oeil)
        verre = centre_oeil + Vector((0, -0.21, -0.1))
        A.cylindre("Verre", m_verres, verre, 0.17, 0.04, direction=(0, -1, 0.15), sommets=24)
        A.tore("Monture", m_monture, verre, 0.17, 0.03, direction=(0, -1, 0.15), segments=(24, 6))
        A.disque("Eclat", A.reflet(), verre + Vector((-0.06, -0.03, 0.06)), 0.045, (0, -1, 0.15), echelle=(1.0, 0.45, 1.0),
                 sommets=10)
    A.segment("Pont", m_monture, centres_yeux[0] + Vector((0.17, -0.21, -0.1)), centres_yeux[1] + Vector((-0.17, -0.21, -0.1)),
              0.025, sommets=8)

    sourire = A.surface(centre, echelle, (0, -1, 0.1), 0.01)
    A.arc("Sourire", m_bouche, sourire, (0, -1, 0.1), 0.16, 0.035, moitie="bas", haut=(0.18, 0, 1))  # sourire en coin

    if seabob is None:
        # pince géante (à droite) levée, petite pince (à gauche) devant
        epaule, coude, poignet = Vector((0.95, -0.35, -0.6)), Vector((1.4, -0.55, -0.35)), Vector((1.45, -0.7, 0.15))
        A.segment("Bras", m_patte, epaule, coude, 0.11)
        A.sphere("Coude", m_patte, coude, 0.12, segments=16, anneaux=8)
        A.segment("Avant-bras", m_patte, coude, poignet, 0.11)
        A.sphere("Pince", m_carapace, (1.45, -0.72, 0.55), 1.0, echelle=(0.3, 0.24, 0.42), rotation=(0, -10, 0))
        # pince ouverte : les deux bouts se referment l'un vers l'autre
        A.sphere("Doigt", m_bout, (1.33, -0.74, 1.0), 1.0, echelle=(0.14, 0.13, 0.32), rotation=(0, 14, 0))
        A.sphere("Pouce", m_bout, (1.63, -0.74, 0.92), 1.0, echelle=(0.12, 0.11, 0.25), rotation=(0, -18, 0))

        epaule, coude = Vector((-0.95, -0.4, -0.65)), Vector((-1.3, -0.68, -0.6))
        A.segment("Bras", m_patte, epaule, coude, 0.08)
        A.sphere("Petite pince", m_carapace, (-1.38, -0.92, -0.55), 1.0, echelle=(0.16, 0.22, 0.14), rotation=(0, 0, -20))
        A.sphere("Doigt", m_bout, (-1.33, -1.18, -0.48), 1.0, echelle=(0.06, 0.16, 0.06), rotation=(0, 0, -15))
        A.sphere("Pouce", m_bout, (-1.47, -1.13, -0.6), 1.0, echelle=(0.05, 0.13, 0.05), rotation=(0, 0, -35))
    else:
        # sur le seabob : chaque pince se referme sur une poignée (la géante écrase la sienne)
        for cote, s, epaule, rayon in ((1, 1.0, Vector((0.95, -0.35, -0.6)), 0.11), (-1, 0.6, Vector((-0.95, -0.4, -0.65)), 0.08)):
            poignet = pince_agrippee(m_carapace, m_bout, seabob.poignee(cote), s)
            coude = (epaule + poignet) / 2 + Vector((0.3 * cote, 0.1, 0.3))
            A.segment("Bras", m_patte, epaule, coude, rayon)
            A.sphere("Coude", m_patte, coude, rayon * 1.1, segments=16, anneaux=8)
            A.segment("Avant-bras", m_patte, coude, poignet, rayon)

    # 3 pattes de chaque côté (sur le seabob, elles flottent vers l'arrière)
    for y in (-0.05, 0.25, 0.52):
        for cote in (-1, 1):
            a = Vector((1.0 * cote, y, -0.68))
            b = Vector((1.45 * cote, y + 0.12, -0.55))
            c = Vector((1.62 * cote, y + 0.2, -1.4))
            if seabob is not None:
                b, c = Vector((1.4 * cote, y + 0.3, -0.62)), Vector((1.55 * cote, y + 0.95, -0.95))
            A.segment("Patte", m_patte, a, b, 0.075)
            A.sphere("Genou", m_patte, b, 0.085, segments=12, anneaux=6)
            A.segment("Patte", m_patte, b, c, 0.07, rayon_fin=0.02)


# ---------------------------------------------------------------------------
def huitre(seabob=None):
    A.debut("huitre")
    m_coquille = A.coquille("Coquille", "B9B4E6", "7E77B8")
    m_nacre = A.nacre("Nacre", "F6EAF5", "CDEBFF", "FFC9E8")
    m_chair = A.materiau("Chair", "FFB3C7", rugosite=0.28, vernis=0.6)
    m_perle = A.nacre("Perle", "FBFBFF", "FFE3F3", "D8F1FF", rugosite=0.1)
    m_sourcils = A.materiau("Sourcils", A.INDIGO, rugosite=0.5, vernis=0.0)
    blanc, pupille = yeux()

    A.coupe("Valve du bas", [m_coquille, m_nacre], (0, 0, -1.0), (1.2, 1.05, 0.42), moitie="bas")
    A.sphere("Chair", m_chair, (0, -0.05, -1.02), 1.0, echelle=(0.85, 0.72, 0.25), segments=32, anneaux=16)
    m_langue = A.materiau("Langue", "FF7FA8", rugosite=0.3, vernis=0.6)
    if seabob is None:
        A.sphere("Langue", m_langue, (0, -0.82, -0.93), 1.0, echelle=(0.3, 0.32, 0.12), rotation=(18, 0, 0))
    else:
        # pas de bras : elle tient le seabob en enroulant sa langue autour de la poignée du nez
        prise = seabob.poignee(0)
        approche = [Vector((0, -0.55, -0.97)), Vector((0, -0.92, -0.9)), prise + Vector((0, 0.32, 0.24)),
                    prise + Vector((0, 0.12, 0.18))]
        points, rayons = seabob.enrouler(0, approche, [0.12, 0.12, 0.105, 0.1], 0.095, tours=1.4)
        A.tube("Langue", m_langue, points, rayons)
    A.sphere("Perle", m_perle, (0, -0.32, -0.62), 0.25, segments=32, anneaux=16)

    # valve du haut avec les yeux et les sourcils, ouverte autour de la charnière à l'arrière
    haut = [A.coupe("Valve du haut", [m_coquille, m_nacre], (0, 0, -1.0), (1.18, 1.03, 0.4), moitie="haut")]
    for cote in (-1, 1):
        centre_oeil = Vector((0.38 * cote, -0.9, -0.88))  # à cheval sur le bord avant de la coquille
        avant = Vector((0, -1, -0.6)).normalized()  # vers l'avant une fois la coquille ouverte
        haut.append(A.sphere("Oeil", blanc, centre_oeil, 0.26))
        vise = (avant + Vector((0.05 * cote, 0, 0.12))).normalized()
        pupille_obj = A.sphere("Pupille", pupille, centre_oeil + vise * 0.26 * 0.82, 0.26 * 0.55, direction=vise)
        pupille_obj.scale = (1, 1, 0.5)
        haut.append(pupille_obj)
        haut.append(A.sphere("Reflet", A.reflet(), pupille_obj.location + vise * 0.04 + Vector((-0.04, 0, 0.05)), 0.045,
                             segments=12, anneaux=6))
        haut.append(A.arc("Sourcil", m_sourcils, centre_oeil + Vector((0, 0.05, 0.3)), (0, -1, 0.2), 0.16, 0.035,
                          moitie="haut", haut=(-0.25 * cote, 0, 1)))
    charniere = A.vide("Charniere", (0, 1.05, -1.0))
    A.attacher(haut, charniere)
    charniere.rotation_euler = (math.radians(-34), 0, 0)


CONSTRUCTEURS = {
    "poisson-globe": poisson_globe,
    "poisson-clown": poisson_clown,
    "pieuvre": pieuvre,
    "blobfish": blobfish,
    "crabe": crabe,
    "huitre": huitre,
}

NOMS = {
    "poisson-globe": "POISSON-GLOBE",
    "poisson-clown": "POISSON-CLOWN",
    "pieuvre": "PIEUVRE",
    "blobfish": "BLOBFISH",
    "crabe": "CRABE",
    "huitre": "HUÎTRE",
}

# Cadrage de la vue principale : (point visé, distance, direction de la caméra) ;
# les vues orthographiques visent le même point
CAMERA = (-0.35, -0.92, 0.18)
CADRAGES = {
    "poisson-clown": ((0.1, 0.2, -0.05), 7.4, (-0.8, -0.58, 0.18)),  # plus de profil : on voit les bandes
    "pieuvre": ((0.1, 0, -0.3), 8.3, CAMERA),
    "blobfish": ((0.1, 0, -0.4), 6.8, CAMERA),
    "crabe": ((0.1, 0, -0.35), 7.6, CAMERA),
    "huitre": ((0.0, 0, -0.75), 6.4, CAMERA),
}

# Largeur cadrée par les vues face / profil / dos pour les persos plus larges que la moyenne
LARGEUR_VUES = {"poisson-clown": 3.7, "pieuvre": 4.3, "crabe": 4.4}
