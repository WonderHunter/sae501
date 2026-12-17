# Découpage de la vidéo attract (600 images à 30 i/s). Les plans viennent de Tournage.cs (dossier tournage2/<circuit>/).
# PLANS : (dossier, première image, nombre d'images) ; "duo:A|B" = écran partagé. Chaque plan dure au moins 1,5 s.
# TEXTES : (début s, fin s, gros texte, bandeau en flèche, x, y, angle) ; CARTES : (début, fin, portrait, nom, pouvoir, couleur)
# ONOS : onomatopées du jeu (début, fin, image de Resources/Onomatopees, largeur, x, y, angle), au moment où le pouvoir est lancé au tournage
# VOLETS / FLASHS : numéros d'image des coupes.
PA, AQ, EG, NV = "tournage2/parc/", "tournage2/aquarium/", "tournage2/egout/", "tournage2/duo2/"
PLANS = [
    # accroche : le poisson-globe sort ses piquants, la caméra recule
    (PA + "01_revele_Poisson-globe", 0, 66),
    # les coureurs
    (AQ + "03_revele_Blobfish", 0, 48),
    ("tournage2/pieuvre/01_revele_Pieuvre", 18, 48),
    (PA + "02_orbite_Crabe", 6, 48),
    (NV + "02_revele_Poisson-clown", 0, 48),
    (NV + "01_revele_Huître", 0, 45),
    # les circuits, vus du ciel
    (PA + "04_plongee_Pieuvre", 0, 45),
    (AQ + "01_plongee_Poisson-globe", 15, 45),
    (EG + "01_plongee_Crabe", 9, 45),
    # turbo
    (AQ + "05_fouet_Huître", 0, 45),
    # à deux
    ("duo:tournage/parc/05_bas_Poisson-clown|tournage/aquarium/05_bas_Pieuvre", (30, 30), 51),
]
TEXTES = [
    (0.3, 2.1, "ACCROCHE-TOI !", None, 960, 880, -3),
    (2.3, 3.75, "6 COUREURS", "ZÉRO DIGNITÉ", 1440, 850, 2),
    (10.15, 14.55, "3 CIRCUITS", None, 960, 800, -2),
    (10.15, 11.55, "", "LE GRAND PLONGEON", 960, 945, 0),
    (11.65, 13.05, "", "L'AQUARIUM ENGLOUTI", 960, 945, 0),
    (13.15, 14.55, "", "TOUT À L'ÉGOUT", 960, 945, 0),
    (14.7, 16.05, "TURBO !", "DANS LES ANNEAUX", 960, 860, 3),
    (16.25, 17.75, "SEUL OU À DEUX", None, 960, 540, -2),
]
CARTES = [
    (2.25, 3.75, "blobfish", "BLOBFISH", "B5 · EN BOULE", (255, 111, 145)),
    (3.85, 5.35, "pieuvre", "PIEUVRE", "B5 · CLAQUES", (136, 74, 235)),
    (5.45, 6.95, "crabe", "CRABE", "B5 · PINCE", (232, 104, 94)),
    (7.05, 8.55, "poisson-clown", "POISSON-CLOWN", "B5 · GIFLES", (255, 148, 0)),
    (8.65, 10.05, "huitre", "HUÎTRE", "B6 · PERLES", (197, 250, 254)),
]
ONOS = [
    (0.5, 1.6, "globe_ulti", 520, 1480, 330, 6),
    (2.7, 3.6, "blobfish_capacite", 400, 1520, 300, -5),
    (3.9, 4.8, "pieuvre_capacite", 420, 1500, 320, 7),
    (5.6, 6.5, "crabe_capacite", 420, 1500, 320, -6),
    (7.75, 8.6, "clown_capacite", 480, 1480, 300, 5),
    (9.35, 10.05, "huitre_ulti", 480, 1480, 330, -6),
]
VOLETS = [66, 303, 438, 483, 534]
FLASHS = []
FIN = {"duree": 2.2, "texte": "À TOI DE JOUER !", "pastille": "1 OU 2 JOUEURS"}
