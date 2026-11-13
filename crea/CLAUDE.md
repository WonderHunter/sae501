# Jeu de course sous-marine (SAE501)

Notes de la discussion depuis la création des persos (novembre 2026). À lire avant de toucher aux persos, au seabob ou aux niveaux.

## Le projet

- Jeu pour la **borne d'arcade Anatidae** : Unity, export WebGL en 1920x1080, 2 joueurs. La borne n'a pas de carte graphique, donc il faut surveiller le nombre de faces.
- Le brief de l'équipe :
  - un jeu de **course** ;
  - le perso principal est un **poisson-globe** ;
  - l'émotion visée est **drôle** ;
  - le thème est le **monde marin** ;
  - le style est la **3D façon Fall Guys** : formes rondes, brillantes, couleurs bonbon.
- Les persos foncent sur des **seabobs** (scooters sous-marins) et s'y accrochent avec leurs nageoires, tentacules ou pinces. Ceux qui n'ont rien pour s'accrocher utilisent leur langue (l'huître).

## Comment on travaille

- **Un dossier par chose** :

  | Quoi | Où |
  |---|---|
  | un perso | `persos/<perso>/` |
  | le véhicule | `seabob/` |
  | un niveau | `niveaux/<niveau>/` |
  | les scripts partagés | `outils/` |

  Ne jamais mélanger deux persos ou deux niveaux dans un même dossier.
- Répondre en **français, ton décontracté**.
- Il n'y a pas de générateur d'images IA. Les « images » de concept sont des **modèles 3D construits par script dans Blender, puis rendus**. Un concept montre donc directement le modèle.
- On avance en deux temps :
  1. **Concept** : rendu propre, poids libre (7 500 à 10 000 triangles, plusieurs matériaux). On le montre et on attend la validation.
  2. **Version jeu (low-poly)** : seulement après validation. Cible : **2 000 à 3 000 triangles, un seul objet, un seul matériau** (un appel de dessin par perso), export FBX, import dans Unity.
- Aucun nom de marque dans le jeu : le seabob n'affiche aucun logo.
- **Git** : le repo est `WonderHunter/sae501` (privé), avec ce contenu dans `crea/`. **Interdiction de signer les commits ou les PR par Claude** : pas de `Co-Authored-By`, pas de « Generated with Claude Code ».

## Direction artistique

- **Palette** (tirée du moodboard) :

  | Couleur | Code |
  |---|---|
  | jaune | `FFE500` |
  | orange | `FF9400` |
  | violet | `884AEB` |
  | violet foncé | `48238A` |
  | indigo | `1A0B4C` |
  | bleu | `2379AE` |
  | cyan | `0FCFFE` |
  | cyan clair | `C5FAFE` |

  Hors palette, un rose `FF6F91` sert de touche en plus (lèvres, coraux, huître).
- **Recette commune à tous les persos** :
  - formes rondes et brillantes, gros yeux ;
  - **un gag par perso** ;
  - une couleur dominante et une silhouette propres à chacun, pour qu'on le reconnaisse en pleine course.
- **Planches** : fond en dégradé indigo vers violet foncé, titres jaunes en Segoe UI Black.

## Les persos (`persos/`)

| Perso | Couleur | Gag | Statut | Triangles (concept) |
|---|---|---|---|---|
| Poisson-globe | jaune, ventre crème, piquants orange arrondis | lunettes de natation violettes, lèvres boudeuses avec une bulle, regard ahuri (les pupilles divergent), joues roses | **validé** (« ok ca me va ») | 7 696 |
| Poisson-clown | orange avec 2 bandes blanches | vrai nez de clown rouge, dents de lapin | en attente | 7 852 |
| Pieuvre | violet | bonnet de bain, langue tirée, une tentacule qui fait coucou | en attente | 10 302 |
| Blobfish | rose | gros nez qui pendouille, yeux mi-clos blasés, bandeau d'athlète, goutte de sueur | en attente | 7 568 |
| Crabe | rouge | lunettes de soleil, regard par-dessus, une pince géante levée | en attente | 9 232 |
| Huître | lavande nacré | la coquille ouverte fait la bouche, perle sur la langue, yeux sur le bord du couvercle | en attente | 9 920 |

Chaque dossier de perso contient :
- `<perso>.blend` ;
- `<perso>_rendu.png` ;
- `vue_face.png`, `vue_profil.png`, `vue_dos.png` ;
- `<perso>_planche.png` ;
- `<perso>_seabob.png` et `<perso>_seabob_dos.png` (le perso sur son seabob).

`persos/equipe.png` est la photo de groupe au format bannière.

Retouches déjà faites, à ne pas défaire :
- **Blobfish** : refait plusieurs fois. Il est maintenant posé bas et avachi, avec le regard qui tombe et des paupières mi-closes qui cachent les pupilles. Sa moue remonte de chaque côté du nez.
- **Crabe** : les doigts de la pince étaient écartés en V, ils sont maintenant refermés l'un vers l'autre.
- **Huître** : les yeux sont à cheval sur le bord avant de la coquille, pour ne pas transpercer l'intérieur.
- **Pieuvre** : bouts de tentacules effilés.
- **Cadrages** : le poisson-clown est montré plutôt de profil, parce que de face il ressemble à une balle. Les vues de la pieuvre, du crabe et du poisson-clown sont élargies (`LARGEUR_VUES`) pour que la grande pince et les tentacules ne soient pas coupées.

## Le seabob (`seabob/`)

- **Forme** : coque fuselée avec le nez sombre, des phares, la selle sur le dos et le jet lumineux à l'arrière. Des stabilisateurs et une dérive dorsale complètent la silhouette.
- **Poignées** :
  - Elles sont au bout de **deux ailerons à l'avant**, et non sur les flancs comme sur le vrai seabob. Nos persos sont ronds et larges, et leurs nageoires n'arrivaient pas jusqu'à des poignées collées à la coque.
  - Une **petite poignée sur le nez** sert uniquement à l'huître.
  - La forme des poignées est **à faire valider** par l'équipe.
- **Couleur de coque et de liseré, propre à chaque perso** (`COULEURS` dans `outils/seabob.py`) :

  | Perso | Coque | Liseré |
  |---|---|---|
  | poisson-globe | violet | jaune |
  | poisson-clown | cyan | blanc |
  | pieuvre | jaune | violet |
  | blobfish | orange | blanc |
  | crabe | bleu nuit `2E2470` | jaune |
  | huître | rose | blanc |

- **Comment ils se tiennent** (planche `seabob/seabob_prises.png`) :
  - **Poisson-globe, poisson-clown, blobfish** : nageoires étirées jusqu'aux poignées, le bout replié par-dessus. Le blobfish a les nageoires toutes molles.
  - **Pieuvre** : les 2 tentacules de devant s'enroulent autour des poignées, une autre est levée (« youhou ! ») et les autres traînent derrière.
  - **Crabe** : la grosse pince écrase la poignée droite, la petite tient la gauche, et les pattes traînent derrière.
  - **Huître** : la langue rose s'enroule environ 1,4 tour autour de la poignée du nez.
- **Poids** : environ 7 700 triangles en concept. Il sera allégé en même temps que les persos.
- **Fichiers** : `seabob.blend`, `seabob_rendu.png`, les 3 vues, `seabob_planche.png` et `seabob_prises.png`.

## Le niveau « Récif Bonbon » (`niveaux/recif-bonbon/`)

- Le nom est une **proposition, pas encore validée**.
- **Le circuit** : une boucle de **416 m**, 3 tours, 6 coureurs. La piste fait 16 m de large, en violet, avec des bordures roses et blanches et des bouées le long des bords, sur un fond de sable avec des dunes et des reflets de lumière.
- **Les zones, dans l'ordre du tour** :
  1. arche de départ gonflable avec un damier ;
  2. coraux géants (virages larges) ;
  3. village : maison coquillage, maison oursin, phare-bouteille ;
  4. 3 anneaux turbo à suivre ;
  5. forêt d'algues.
- **Au centre** : un **canard de bain géant englouti**, en clin d'œil à la borne Anatidae.
- **Gameplay suggéré par le décor** :
  - flèches au sol : accélération ;
  - anneaux : turbo ;
  - perles : à ramasser ;
  - bouées : bords de piste.
- **Les images** :

  | Image | Ce qu'elle montre |
  |---|---|
  | `vue_aerienne.png` | le circuit vu d'en haut |
  | `vue_course.png` | vue derrière le poisson-globe |
  | `vue_course_hud.png` | maquette d'écran de jeu (voir ci-dessous) |
  | `vue_village.png` | le peloton arrive de face à travers un anneau turbo |
  | `plan.png`, `plan_annote.png` | le plan, puis le plan avec les zones, le sens de la course et la légende |
  | `plan_reperes.json` | la position des zones en pixels et le tracé, utilisés par le HUD et le plan annoté |

  Le HUD de la maquette montre la position, le tour et le chrono, l'objet (« BULLE »), les perles, la jauge TURBO et la mini-carte.

## Le niveau « Volcan Plouf » (`niveaux/volcan-plouf/`)

- Demandé le 2026-11-12 : un 2e circuit **tropical, façon lagon bleu**, avec la **piste en sable**, un passage **sous l'eau** et un passage **sur l'eau** (lagon, île paradisiaque, volcan). Le jeu étant en 3D, la piste **monte et descend**.
- Le nom est une **proposition, pas encore validée**.
- **Le circuit** : une boucle de **610 m**, 3 tours, 6 coureurs. La piste de sable fait 16 m de large, bordée de **galets roses et blancs**. Les **bouées** flottent à la surface quand la piste est près de l'eau, et sont amarrées au fond quand elle est profonde. L'altitude va de **-31 m** (la faille) à **+1,2 m** (le tremplin). Le niveau de la mer est à z = 0.
- **Les zones, dans l'ordre du tour** :
  1. **départ** sous l'eau (-14 m), arche gonflable jaune et rose ;
  2. **jardin de corail** (-14 à -18 m) ;
  3. **la faille** : canyon entre des rochers violets, on descend à -31 m, des anémones lumineuses, et des anneaux en bas ou tout en haut (+13 m) pour jouer en hauteur ;
  4. **la remontée** : geyser de bulles qui propulse vers le haut, anneaux qui montent ;
  5. **le grand saut** : on jaillit hors de l'eau sur le récif, à travers un grand cerceau orange et jaune ;
  6. **le lagon** : à la surface, sur un banc de sable, le long de la plage ;
  7. **la passe** : on replonge sous le récif pour revenir au départ.
- **Au centre** : l'**île** (plage, palmiers, jungle en boules vertes) et son **volcan** (3 coulées de lave, lac de lave dans le cratère, panache de fumée). Autour : 3 **motus** (îlots) avec des palmiers sur la barrière de corail. Dans le lagon : un **canard de bain géant qui flotte** (clin d'œil Anatidae), une **paillote sur pilotis** avec son ponton, des bouées-anneaux, et des parasols et ballons de plage.
- **Gameplay suggéré par le décor** : flèches au sol, anneaux (certains très haut), perles (une ligne à 9 m de haut dans la faille), geyser, tremplin.
- **Les images** :

  | Image | Ce qu'elle montre |
  |---|---|
  | `vue_aerienne.png` | le lagon et l'île vus du ciel |
  | `vue_lagon.png` | le peloton à la surface, l'île et le volcan derrière (de trois quarts face) |
  | `vue_saut.png` | le poisson-globe dans le cerceau du grand saut, la pieuvre et le poisson-clown qui sortent de l'eau |
  | `vue_faille.png` | sous l'eau, derrière le poisson-globe, dans la faille |
  | `vue_faille_hud.png` | maquette d'écran de jeu sur la vue de la faille |
  | `plan.png`, `plan_annote.png` | le plan vu du dessus, puis annoté (étiquettes dans `plan_etiquettes.json`) |
  | `profil.png` | le profil d'altitude d'un tour : sous l'eau, au-dessus, la faille, le saut |
  | `plan_reperes.json` | repères en pixels, tracé, zones, profil d'altitude, anneaux |

- **Comment c'est fait** (`outils/niveau_lagon.py`) :
  - Le tracé est une spline 3D. Le sol est le relief naturel (île, lagon, récif, pente vers le large, volcan) **raccordé au lit de la piste** : on creuse la faille, on remblaie le banc de sable.
  - L'**eau** est une grille à z = 0 qui porte un attribut `profondeur`. Sa couleur, son opacité et l'écume (là où c'est très peu profond : plage, récif) en dépendent. La couleur de l'eau n'est **pas éclairée** (émission), seuls les reflets le sont, et ce qu'on voit à travers est **filtré** en turquoise (Transparent BSDF coloré). L'opacité se règle par vue (nœud `Opacite`) : 0,98 pour les vues rasantes, 0,5 pour le plan (pour voir la piste sous l'eau).
  - La brume d'eau (cube de volume) n'est allumée que pour les vues sous l'eau.

## Le prototype Unity (`../sae501-unity-anatidae/`)

- Commencé le 2026-11-13 : un **prototype jouable** de Volcan Plouf, fait avec les modèles de `crea/`. Le projet Unity est le toolkit Anatidae (Unity 6.3 LTS `6000.3.24f1`, Built-in Render Pipeline, ancien Input Manager, cible Web). Le package **Pipeline** (`com.unity.pipeline`) y est installé pour piloter l'Editor avec le CLI `unity`.
- **Tout le jeu est dans `Assets/Plouf/`.** On ne touche pas à `Assets/Anatidae/` ni à TextMesh Pro :

  | Dossier | Contenu |
  |---|---|
  | `Modeles/Coureurs/` | les 6 persos sur leur seabob, un FBX chacun (16 000 à 21 000 triangles) |
  | `Modeles/Niveaux/` | `volcan_plouf.fbx` (26 objets, environ 720 000 triangles) |
  | `Donnees/` | `volcan_plouf.json` : tracé, anneaux, cerceau, flèches, perles, geyser (coordonnées Blender) |
  | `Shaders/` | `CouleursSommets` (couleurs cuites dans les sommets, alpha = émission) et `Eau` |
  | `Materiaux/`, `Scenes/` | créés par le script d'éditeur ; la scène est `Scenes/Course_VolcanPlouf.unity` |
  | `Scripts/Course/` | `Piste` (lit le JSON), `Coureur` (tours, replacement), `Course` (titre, décompte, classement, score) |
  | `Scripts/Pilotage/` | `Seabob` (physique), `PiloteJoueur` (commandes de la borne), `PiloteIA` |
  | `Scripts/Bonus/` | anneaux, flèches, perles, tremplin, cerceau, geyser |
  | `Scripts/Camera/` | `CameraPoursuite`, `Ambiance` (brouillard bleu quand la caméra passe sous l'eau) |
  | `Scripts/Interface/` | `Hud`, `Menus`, `Ui` (interface fabriquée par code) |
  | `Scripts/Effets/` | bulles, écume, gerbes d'eau |
  | `Scripts/Editor/` | `ConstructeurScene` : menu **Plouf > Construire la scène de course** |

- **De Blender à Unity** (depuis `crea/`) :
  ```powershell
  & $blender -b -P outils\export_unity.py -- coureurs ..\sae501-unity-anatidae\Assets\Plouf\Modeles\Coureurs
  & $blender -b -P outils\niveau_lagon.py -- ..\sae501-unity-anatidae\Assets\Plouf export
  ```
  Puis, dans Unity : **Plouf > Construire la scène de course**. Ça règle l'import des FBX et crée les matériaux, puis reconstruit la scène et la met en tête du build. On peut le relancer après chaque export.
  - Les couleurs sont **cuites dans les sommets** (les dégradés et la nacre de Blender ne passent pas en FBX) : un seul matériau par objet. Les faces transparentes (bulles, verres) sont retirées.
  - En mode `export`, `decor.QUALITE = 0.5` divise par deux les segments du décor. Le sol et l'eau passent sur une grille de 3 m.
  - **Repère** : Unity = (−x, z, −y) par rapport à Blender (`Piste.Convertir`). Les persos regardent vers +Z.
- **Le jeu** :
  - **Commandes** (borne) : le stick dirige (gauche/droite) et fait monter ou plonger (haut/bas). B1 accélère, B2 freine ou recule, B3 lance le turbo (un tiers de jauge), B4 replace sur la piste. Au clavier, J1 joue avec ZQSD/WASD et F G H R, J2 avec les flèches et le pavé 1 2 3 4.
  - **Écran titre** : les adversaires font la course en fond. On choisit son perso au stick, START J2 fait rejoindre le 2e joueur (écran partagé haut/bas), START J1 lance la course.
  - **Course** : 3 tours, 6 coureurs. Les joueurs partent à l'arrière de la grille. Les perles remplissent la jauge de turbo. Le tremplin propulse dans le cerceau, le geyser pousse vers le haut. Le seabob est replacé automatiquement s'il se perd ou reste coincé.
  - **Score** : points de place (1er 6 000 … 6e 1 000), plus 100 par perle, plus un bonus de temps. Il est envoyé au highscore Anatidae (`GameName = "VolcanPlouf"`).
  - **Testé en Play mode** (2026-11-13) : titre, décompte, course complète en pilote automatique (environ 75 s pour 3 tours), écran des résultats et écran partagé. Seule erreur dans la console : le 404 du serveur de highscores, normal hors de la borne.
- **À faire** : réglages de pilotage avec une vraie manette, son, choix du perso plus visuel, passe low-poly (le niveau est trop lourd pour la borne), test du build WebGL.
- **Pièges** :
  - Un script de bonus a `[RequireComponent(typeof(Collider))]` : il faut ajouter le collider **avant** le script, sinon `AddComponent` renvoie `null`.
  - `unity command script eval` : les longs bouts de C# passent mieux par `--file`. Après une recompilation, attendre `unity status --until-ready` avant la commande suivante.
  - Pour tester sans manette : lancer la course par réflexion (`Course.Lancer`) et passer le joueur en `PiloteIA`.

## Inspirations (`../inspirations/`)

Ce sont des images de référence données par l'équipe pour les niveaux et le seabob :
- `images.jpg` : la photo d'un vrai seabob, qui a servi de modèle pour la forme ;
- `images (1).jpg` et `bob-leponge-bataille-bikini-bottom-test.jpg` : des jeux de course ou de runner dans un décor sous-marin, à l'ambiance cartoon ;
- `mario-kart-3ds-course-sous-leau.jpg` : une course de kart sous l'eau.

Les moodboards des persos ont été envoyés dans le chat, ils ne sont pas dans le dossier.

## Les outils (`outils/`)

Tout se génère en ligne de commande avec **Blender 5.2** (moteur EEVEE). L'exécutable est `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`.

| Fichier | Rôle |
|---|---|
| `atelier.py` | boîte à outils commune : matériaux, formes (`sphere`, `fuseau`, `tube`, `arc`…), yeux, scène de fond marin, lumières, caméra, rendu, vues orthographiques, comptage des triangles |
| `persos.py` | une fonction par perso (`CONSTRUCTEURS`), avec un paramètre `seabob=None` pour la pose sur le seabob ; cadrages par perso |
| `seabob.py` | la classe `Seabob` (construction, poignées, sillage de bulles, `agripper` pour les nageoires, `enrouler` pour les tentacules et la langue) et les tables `COULEURS`, `PLACES`, `PRISES` |
| `generer.py` | point d'entrée pour les persos et le seabob |
| `decor.py` | décor des niveaux (coraux, algues, rochers, maisons, canard, poissons, bulles, rayons de lumière ; et pour les tropiques : palmiers, buissons, tortue, paillote, nuages, éclaboussures, sillage d'écume, anémones lumineuses, bouées-anneaux) regroupé avec la classe `Lot` |
| `niveau.py` | le circuit Récif Bonbon : tracé, piste, départ, turbos, perles, décor, coureurs et vues |
| `niveau_lagon.py` | le circuit Volcan Plouf : tracé 3D, relief, eau, piste de sable, volcan, île, décor, coureurs et vues (`rapide` en 3e argument : 960x540, 16 échantillons, pour caler les caméras ; `export` comme vue : FBX et JSON pour Unity) |
| `export_unity.py` | export vers Unity : couleurs cuites dans les sommets, un seul matériau, FBX ; mode `coureurs` (les 6 persos sur leur seabob) |
| `planche.ps1` | planche de présentation d'un perso ou du seabob |
| `planche_seabob.ps1` | planche des 6 prises |
| `hud.ps1` | maquette d'écran de jeu |
| `plan_annote.ps1` | plan annoté du circuit (étiquettes, légende et titre lus dans `plan_etiquettes.json` s'il existe dans le dossier du niveau, sinon ceux du Récif Bonbon) |
| `profil.ps1` | profil d'altitude d'un circuit 3D |

Commandes, depuis `jeux/` (PowerShell) :

```powershell
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
& $blender -b -P outils\generer.py -- poisson-globe persos     # un perso : .blend, rendu, vues
& $blender -b -P outils\generer.py -- groupe persos            # photo de groupe
& $blender -b -P outils\generer.py -- seabob tous persos       # chaque perso sur son seabob
& $blender -b -P outils\generer.py -- seabob-seul seabob       # le seabob seul
& $blender -b -P outils\niveau.py -- niveaux\recif-bonbon plan,aerienne,course,village
& $blender -b -P outils\niveau_lagon.py -- niveaux\volcan-plouf plan,aerienne,lagon,saut,faille
[Environment]::CurrentDirectory = $PWD.Path   # sinon System.Drawing lit les chemins relatifs depuis un autre dossier
.\outils\planche_seabob.ps1 -Persos persos -Sortie seabob\seabob_prises.png
.\outils\hud.ps1 -Image niveaux\recif-bonbon\vue_course.png -Reperes niveaux\recif-bonbon\plan_reperes.json -Sortie niveaux\recif-bonbon\vue_course_hud.png
.\outils\plan_annote.ps1 -Dossier niveaux\recif-bonbon
.\outils\hud.ps1 -Image niveaux\volcan-plouf\vue_faille.png -Reperes niveaux\volcan-plouf\plan_reperes.json -Sortie niveaux\volcan-plouf\vue_faille_hud.png
.\outils\plan_annote.ps1 -Dossier niveaux\volcan-plouf
.\outils\profil.ps1 -Dossier niveaux\volcan-plouf -Titre "VOLCAN PLOUF"
```

Le niveau Volcan Plouf se construit en 1 min environ (dont 40 s pour les coureurs). Chaque rendu prend ensuite quelques secondes, mais le premier compile les shaders, ce qui ajoute environ 1 min.

Pour suivre l'avancement d'un long rendu, lancer Blender avec `Start-Process ... -RedirectStandardOutput ... -NoNewWindow -PassThru` puis `WaitForExit`.

**Conventions des scripts :**
- Le code est écrit en français.
- Un perso est construit à l'origine, tourné vers -Y, posé sur un podium dont le dessus est à z = -1,45.
- Les objets d'un perso portent la propriété `obj["perso"]` et sont regroupés sous un empty (`A.regrouper`) pour être déplacés ou tournés d'un bloc.
- Le rendu de concept se fait en 1920x1080, en EEVEE à 64 échantillons, avec la vue « Standard » et le look « Medium High Contrast ».

## Pièges connus

- **EEVEE** : un volume dans le World rend toute la scène noire. La brume d'eau va donc dans un grand cube avec un matériau Principled Volume.
- **bmesh** : `bmesh.ops.create_*` sur un gros maillage qui grossit est très lent. Le premier essai du niveau a dépassé 10 minutes. Il faut fabriquer chaque forme dans un petit bmesh, accumuler les sommets et les faces, puis faire un seul `mesh.from_pydata` (c'est ce que fait la classe `Lot`, le décor se construit maintenant en environ 10 s).
- **Sortie de Blender** : quand la sortie est redirigée, `print` est bufferisé, donc il faut utiliser `print(..., flush=True)`.
- **PowerShell 5.1** :
  - les `.ps1` qui contiennent des accents doivent être enregistrés en **UTF-8 avec BOM** ;
  - les variables ne sont pas sensibles à la casse : `$titre` écrase le paramètre `$Titre`.
- Blender laisse des copies `.blend1` à côté des `.blend`. On peut les supprimer.
- **Chemins de rendu** : un chemin relatif dans `scene.render.filepath` est résolu depuis la **racine du disque** (`C:\`), pas depuis le dossier courant. `niveau_lagon.py` passe donc le dossier de sortie en chemin absolu.
- **Transparence de l'eau** : EEVEE mélange en lumière linéaire, et le sable au soleil dépasse largement le blanc. Même 10 % de transparence délave tout, d'où l'eau très opaque et le filtre coloré décrits plus haut.
- **Reflets** : l'eau reflète la lumière du « monde » (les rayons qui ne viennent pas de la caméra), pas le dégradé du ciel. Si cette lumière est presque blanche, l'eau devient blanche en vue rasante.
- **Blender 5** : la sortie du nœud Attribut s'appelle « Factor » (l'identifiant `Fac` marche encore).
- **Décor posé à la main** (paillote, canard…) : il ne vérifie pas les places réservées aux caméras. Une fois, la caméra du lagon s'est retrouvée dans la paillote.

## Où on en est / la suite

1. **En attente de l'équipe** :
   - valider les 5 nouveaux persos ;
   - valider les poignées au bout des ailerons du seabob ;
   - valider le niveau Récif Bonbon et son nom ;
   - valider le niveau Volcan Plouf et son nom.
2. Le **prototype Unity** de Volcan Plouf tourne (voir plus haut) ; à faire tester par l'équipe.
3. Après validation, faire la **passe low-poly** des 6 persos et du seabob : 2 000 à 3 000 triangles, un seul matériau, export FBX, import dans le projet Unity (`../anatidae-toolkit/`), dans un dossier dédié au jeu.
4. **À côté** : l'API PHP du TD VPS (séance 3) n'a jamais été mise sur le VPS (erreur 404 le 2026-11-06). C'est à relancer si le sujet revient. C'est l'utilisateur qui tape lui-même son mot de passe.
