# Jeu de course sous-marine (SAE501)

Notes de la discussion depuis la création des persos (novembre 2026). À lire avant de toucher aux persos, au seabob ou aux niveaux.

## Le projet

- Le jeu s'appelle **Bloub Bloub Racing** (choisi le 2026-11-20 ; avant : « Course de Poissons Globe Drôles »). Dans un texte public, dire « scooter sous-marin » et jamais « Seabob », qui est une marque.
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
  | les visuels de promo (couverture…) | `promo/` |
  | les onomatopées du jeu (planche) | `onomatopees/` |
  | le HUD de course (aperçu de l'atlas) | `hud/` |

  Ne jamais mélanger deux persos ou deux niveaux dans un même dossier.
- Répondre en **français, ton décontracté**.
- Il n'y a pas de générateur d'images IA. Les « images » de concept sont des **modèles 3D construits par script dans Blender, puis rendus**. Un concept montre donc directement le modèle.
- On avance en deux temps :
  1. **Concept** : rendu propre, poids libre (7 500 à 10 000 triangles, plusieurs matériaux). On le montre et on attend la validation.
  2. **Version jeu (low-poly)** : seulement après validation. Cible : **2 000 à 3 000 triangles, un seul objet, un seul matériau** (un appel de dessin par perso), export FBX, import dans Unity.
- Aucun nom de marque dans le jeu : le seabob n'affiche aucun logo.
- **Git** : le repo est `WonderHunter/sae501` (privé), avec ce contenu dans `crea/`. **Interdiction de signer les commits ou les PR par Claude** : pas de `Co-Authored-By`, pas de « Generated with Claude Code ».
  - Branches : `main` et `capacites-persos`. On travaille sur `capacites-persos`, puis on avance `main` dessus (avance rapide) : les deux sont identiques (dernière fois le 2026-12-04, `4845102`). Avant de pousser, toujours `git fetch` pour vérifier qu'un collègue n'a rien poussé entre-temps : le 2026-12-04, deux collègues ont poussé pendant le travail, et un commit est même arrivé entre le `push` de la branche et celui de `main` (refusé sans dégât, il a suffi de refusionner `main`).
  - Pour vérifier l'état d'un fichier Unity : `git status` **depuis la racine du repo** avec le chemin complet (`sae501-unity-anatidae/Assets/...`). Avec `git -C ..` et un chemin relatif au projet Unity, la commande ne trouve rien et ne dit rien : c'est comme ça qu'une scène modifiée est passée inaperçue avant un build.
  - Les builds WebGL ne vont pas dans Git (`Build/`, `Builds/`, `*.zip`, `*.tar` sont ignorés).
- **Blender par le MCP** : l'utilisateur préfère qu'on pilote **son Blender ouvert par le MCP Blender** plutôt qu'en ligne de commande. Ouvrir un fichier (`open_mainfile`, `read_homefile`) se fait dans un appel à part, jamais au milieu d'un script.

## En ligne

| Quoi | Où |
|---|---|
| Fiche du projet sur **Sparkly** (plateforme de la SAÉ) | `sparkly.lbalocchi.fr/p/course-de-poissons-globe-droles-7gz0` (l'adresse garde l'ancien nom) |
| Site de gestion du jeu | `gestion.sae501.lbalocchi.fr` : le VPS `mmi24b02.mmi-troyes.fr` (45.155.170.66, Apache + PHP 8.3 FPM, pas chez IONOS), dossier `/var/www/gestion-sae501`. En ligne : la page d'attente, `/retours/` (avis des joueurs), `/admin/` (tableau de bord, refait en style petit SaaS le 2026-12-04 : vues Vue d'ensemble, Parties, Avis, Réglages du jeu ; voir `web/README.md`), `/jeu/` (le jeu en WebGL pour le tester) |

- **Sparkly** (MCP Sparkly) : l'utilisateur est chef de projet. Mis à jour le 2026-11-20 : nom, accroche, description, 5 questions de FAQ, 3 devlogs, planning (Prototypage terminé, jalon « Créa / Comm » ajouté), avancée 39 %. **Toujours montrer le contenu exact et attendre la validation avant de modifier quoi que ce soit sur Sparkly.** Ne pas toucher au lien du jeu sans demande.
- **Le code du site de gestion** est dans `../web/` (voir `web/README.md`) : le **site de promo** (`index.html`, fait le 2026-12-11 d'après une maquette validée par la prof ; rouge du crabe désaturé à `E8685E` à sa demande ; pas encore en ligne, la page d'attente y est toujours ; classement en direct par `api/classement.php` ; `grand-plongeon` ajouté aux deux `CIRCUITS`, l'API refusait ses parties), le **formulaire d'avis des joueurs** `/retours/` (pour le QR code de la borne, avec la partie jouée dans l'adresse), l'API PHP `api/retours.php` (SQLite hors du dossier public, anti-spam, message Discord par webhook) et `/admin/` (stats, export CSV, mot de passe). Fait le 2026-11-26 aux couleurs du jeu (Nunito Black + DM Sans ; `/admin` a son propre style depuis le 2026-12-04, `admin.css` ne dépend plus de `retours.css`), **déployé et en marche depuis le 2026-11-27** (détails du serveur dans `web/README.md`, section « Le serveur actuel »). La `config.php` du serveur est complète (webhook Discord, empreinte du mot de passe admin, sel, clé du jeu) ; elle n'est jamais dans Git et ses valeurs ne se recopient nulle part. Les notifs Discord : un message par avis, signé « Bloub Bloub Racing », couleur selon la note, champs vides cachés, mentions bloquées. Le **QR code** est sur l'écran des résultats du jeu (`Menus.cs` : une carte « TON AVIS ? » par joueur, à droite du classement ; lien `Menus.LienAvis` avec les paramètres courts `p`, `c`, `r`, `t`, `j`), fabriqué par `Scripts/Interface/QrCode.cs`, un générateur maison (mode octets, versions 1 à 10, correction M), vérifié en décodant ses QR codes avec OpenCV. Vérifié en Play mode le 2026-11-26 (courses en pilote automatique, en solo et à 2) : les QR codes capturés à l'écran se décodent avec la bonne partie.
- **Équipe** : Loris (chef de projet), Julie (créa), Titouan (dev), Mathis (dev), Laetitia (créa / com), Soren (com).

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

**Le 2026-11-20, l'équipe a refait 5 persos en meilleure qualité** (à la main, dans Blender 5.3 : poisson-clown, pieuvre, blobfish, crabe, huître ; le poisson-globe n'a pas changé). Leurs `.blend` sont dans `persos/<perso>/` et **font foi** : ne plus régénérer un perso avec `generer.py`, ça écraserait leur travail. Le crabe a maintenant les yeux au bout de tiges avec ses lunettes, et des pattes en 3 morceaux.

Chaque dossier de perso contient :
- `<perso>.blend` ;
- `<perso>_anim.blend` : le perso riggé sur son seabob, pour animer à la main (voir « Les capacités ») ;
- `animations.png` : planche des 4 animations de jeu (voir « Les capacités ») ;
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

## Les capacités (demandées le 2026-11-20)

Chaque perso a une **capacité** (bouton B5, **recharge de 15 s**, et **pas utilisable pendant les 15 premières secondes de course** : au départ, la jauge part de zéro, pour qu'on ne s'en serve pas sur la ligne) et un **ulti** (bouton B6). L'ulti se charge **uniquement avec les perles** : 8 perles = 1 ulti, et **4 ultis au maximum par course** (règles du 2026-11-20 : « 3 à 4 fois max par game » ; il y a 30 perles par tour, elles réapparaissent 8 s après). Réglages : `recharge`, `perlesParUlti`, `ultiMax` sur la capacité. La liste vient de l'équipe :

| Perso | Capacité (B5) | Ulti (B6) |
|---|---|---|
| Poisson-globe | se gonfle 3 s pour se défendre : invulnérable, **sans faire de dégâts** | se gonfle et lance 3 salves de 3 piquants **comme les carapaces de Mario Kart** : ils glissent sur la piste à 34 m/s (en suivant ses virages et son relief), rebondissent sur les bords, touchent le premier qui passe et durent 3,5 s ; stick tiré vers soi = vers l'arrière |
| Crabe | ses deux pinces se referment sur le voisin le plus proche (6 m), deux fois (CRAC ! CRAC !, à 0,5 et 0,68 s, animation de 1,6 s de la page 3D) | lance sa grosse pince en boomerang : boucle de 28 m devant lui, touche tout le monde au passage, part à 0,5 s et revient dans sa main à 2,2 s (animation de 2,8 s) |
| Huître | se referme 3 s : invulnérable | salve de 6 perles droit devant (même visée que le globe) |
| Pieuvre | 4 claques sur les fesses des voisins à 7,5 m, à droite puis à gauche (CLAC ! SCHLAK !, à 0,62 / 1,12 / 1,62 / 2,12 s, animation de 2,6 s de la page 3D) | POUF à 0,42 s, puis invisible et intouchable jusqu'à 5 s (shader `Plouf/Fantome`, les autres seabobs la traversent ; animation de 5,6 s) |
| Poisson-clown | deux gifles avec la queue, aller puis retour, sur les voisins à 6,5 m (PAF ! BAF !, à 0,46 et 0,74 s, animation de 1,5 s de la page 3D) | jet d'eau puissant de 0,4 à 1,6 s (animation de 2,2 s) : ceux qui sont dedans partent en vrille et ralentissent |
| Blobfish | se recroqueville en boule 3 s : invulnérable | « gros smack » : un bisou baveux à tête chercheuse qui colle l'adversaire sur place 2,5 s |

- **Quand on se fait toucher**, le seabob part **en vrille sur le côté** (tonneau autour de son axe, demandé par l'utilisateur : « vu qu'on flotte »), pas en toupie à plat comme dans Mario Kart. Il ne répond plus aux commandes et perd la moitié de sa vitesse. Les gifles du poisson-clown ne sont plus un tour sur lui-même : il se tord pour prendre de l'élan et sa queue va chercher le visage de la cible.
- « Smack » a été compris comme un **gros bisou** (ça colle le blobfish, ça fait rire). À changer si l'équipe pensait à une claque.
- L'IA utilise aussi ses capacités : elle regarde 2 fois par seconde s'il y a quelqu'un à portée, avec un peu de hasard.

**Comment c'est fait (Blender, `outils/animer.py`)** :
- Part des `.blend` de l'équipe, ajoute le seabob (`seabob.py`), cuit les couleurs dans les sommets (fonctions de `export_unity.py`) et fusionne tout en **un seul maillage** déformé par un **squelette simple** (9 à 36 os : Racine, Seabob, Centre, Corps, puis nageoires, queue, bouche, pinces, pattes, tentacules, langue, couvercle de l'huître…).
- La pose sur le seabob n'est plus modélisée : ce sont les os qui étirent les nageoires jusqu'aux poignées, enroulent les tentacules et la langue, referment les pinces.
- 4 animations par perso, calculées image par image à 30 images/s : **Rouler** (boucle de 2 s), **Capacite**, **Ulti**, **Touche** (1 s). Les durées et les moments clés (`DUREES`, `TIRS_GLOBE`, `CLAQUES`, `TIRS_HUITRE`) sont recopiés dans les scripts Unity : **changer les deux ensemble**.
- Export : `Modeles/Coureurs/<perso>.fbx` (15 000 à 18 000 triangles, perso + seabob) et les projectiles dans `Modeles/Projectiles/` (`pic`, `pince`, `perle`, `bisou`).
- Avec `apercus`, rend 6 images par animation dans `persos/<perso>/animations/` (hors Git) ; `planche_animations.ps1` en fait `persos/<perso>/animations.png`.
- **Clips faits main** (approche mixte choisie le 2026-11-27 : le script garde le squelette, la pose et l'export ; les clips poussés se font à la main) :
  - `persos/<perso>/<perso>_anim.blend` est créé au premier passage d'`animer.py` : perso riggé et clips calculés nommés « Rouler (calcul) », « Ulti (calcul) »… Le script **ne le réécrit jamais** (pour rafraîchir les clips calculés, le supprimer après avoir mis de côté les clips faits main).
  - Pour animer un clip à la main : dans l'Action Editor, renommer « Ulti (calcul) » en `Ulti` (nom exact : `Rouler`, `Capacite`, `Ulti`, `Touche`), l'animer, enregistrer. Partir du clip calculé, qui a une clé sur chaque os (Clé > Décimer pour l'alléger) : un os sans clé garde une pose quelconque, et les nageoires lâchent les poignées.
  - Au passage suivant, `animer.py` exporte ce clip tel quel au lieu de le calculer (`CLIP Ulti : fait main`). Si sa durée diffère de `DUREES`, il affiche `ATTENTION` : recaler les scripts Unity (`Capacites/Persos/Capacite<Perso>`).
  - Ne pas renommer les os ni toucher à la pose de repos : Unity et `Gelee` cherchent les os par leur nom. Rester à 30 images/s.
  - **Os du seabob** (2026-11-27), enfants de `Seabob` (qui porte la coque, le nez et le siège) : `Seabob_Aileron_G/D` (aileron + anse + poignée), `Seabob_Stabilisateur_G/D`, `Seabob_Derive`, `Seabob_Jet` (tuyère + jet). Positions notées par `seabob.py` (`Seabob.os`), pièces rangées par `os_seabob()` dans `animer.py`. Les clips calculés les laissent immobiles, ils servent à animer à la main. `Gelee` ne les touche pas (elle prend ses os par nom exact). Attention : si on bouge un aileron, la nageoire qui tient sa poignée ne suit pas toute seule, il faut la recaler à la main.
  - **Yeux** (corrigé le 2026-11-27) : `repos()` donnait une pose de repos à tous les os, donc les yeux restaient figés au lieu de suivre leur parent. Ils s'enfonçaient dans le poisson-globe gonflé et compensaient l'écrasement du corps. `repos()` exclut maintenant `Oeil_*` et `Pupille_*`, qui suivent le corps, les tiges du crabe ou le couvercle de l'huître. Les 6 `_anim.blend` ont été régénérés et les FBX réexportés.
  - **Os collés au corps** (2026-11-27) : pics, queue, bouche (globe, clown), nez, lèvres, paupières (blobfish), tiges des yeux (crabe) et couvercle (huître) sont **enfants de `Corps`**. `ecraser()` les écrase avec lui, et l'écrasement de `Gelee.cs` (atterrissage) les entraîne aussi. Avant, seuls les yeux suivaient et les pics rentraient dans le corps. Nageoires, bras, pinces, tentacules et langue restent sous `Centre` pour tenir les poignées. Un nouvel os posé sur le corps doit avoir le parent `"Corps"`. Changer le parent d'un os change le squelette : les clips faits main d'avant ne collent plus.
  - **Couvercle de l'huître** (2026-11-27) : **pas de ressort** dans `Gelee.cs`, il suit seulement l'animation de Blender et l'écrasement du corps. Les ressorts de `Gelee.cs` freinent la vitesse absolue, pas la vitesse par rapport au perso : en course, un membre traîne de amorti × vitesse / raideur derrière sa pose (1,1 m avec 160 / 8 à 22 m/s, 1,9 m avec 400 / 35). Sur une coque rigide de 1 m, elle traversait la coque du bas et fouettait dans les virages. Monter l'amortissement aggrave le problème.
  - Piège : `bpy.data.libraries.load` remplace les noms par les actions dans la liste donnée à `dest.actions` : lui passer une copie.

**Côté Unity (`Assets/Plouf/Scripts/Capacites/`)** :

| Script | Rôle |
|---|---|
| `Statut` | protégé, invisible, étourdi, collé ; toutes les attaques passent par `Toucher()`, qui ne fait rien sur un coureur protégé ou invisible |
| `Capacite` | classe de base : recharge, jauge d'ulti, Animator, outils (`Os("Bouche")`, `Adversaire()`, `Frapper()`, `Lancer()`), choix de l'IA |
| `Persos/Capacite<Perso>` | une classe par perso (Globe, Clown, Pieuvre, Blobfish, Crabe, Huitre) |
| `Projectile` | piquants, perles, bisou (tête chercheuse), pince (trajectoire imposée) ; touche sans la physique (6 coureurs seulement) |

- `Seabob` a gagné `Etourdi`, `Colle`, `Bousculer()` et la vrille ; `PiloteJoueur` lit B5 et B6 ; `PiloteIA` décide quand s'en servir ; `Hud` affiche les deux jauges (en bulles en haut à gauche depuis le 2026-12-11, voir « Le HUD de course ») ; `Effets` a les impacts, le jet d'eau, le nuage de la pieuvre et la bave rose.
- `ConstructeurScene` importe les FBX animés (type Generic, clips renommés, Rouler en boucle), crée un **Animator Controller par perso** dans `Assets/Plouf/Animations/`, et ajoute `Statut` et la bonne capacité à chaque coureur.
- **Testé en Play mode le 2026-11-20** : les 12 capacités se déclenchent. Dans un test de 20 s où toutes les jauges étaient rechargées en boucle, il n'y a eu aucune erreur : le bisou a collé 3 coureurs, les étourdissements et les protections se sont déclenchés, la pieuvre est restée invisible 5,4 s, et le boomerang est revenu dans la main du crabe à 2,2 s.
- **Touches au clavier** : J1 T (capacité) et Y (ulti) ; J2 pavé 5 et pavé 6.

## Le juice (demandé le 2026-11-20)

L'utilisateur trouvait les persos « trop rigides » : il les veut **mous, élastiques, cartoonesques, vivants**, avec des coups qui touchent vraiment (la queue du poisson-clown sur le visage, la tentacule de la pieuvre sur les fesses) et des **onomatopées de BD dans une bulle en étoile**.

- **`Scripts/Juice/Gelee.cs`** (sur chaque coureur, après l'Animator, dans `LateUpdate`) : la couche qui rend tout vivant, par-dessus les animations de Blender.
  - **Le corps** est un ressort. Il respire, s'écrase à l'atterrissage, s'étire en accélérant et penche avec du retard dans les virages, sans changer de volume.
  - **Les membres** sont des chaînes de ressorts qui ballottent avec du retard : queue, nez du blobfish, tiges des yeux du crabe, couvercle de l'huître, nageoires, tentacules, langue, pattes. Les membres qui tiennent une poignée sont plus raides.
    Depuis le 2026-12-04, les membres suivent tout de suite 90 % du chemin du coureur (`SuiviMembres`) et ne s'étirent plus qu'à 1,3 fois leur longueur (`EtirementMax`, 8 en frappant) : avant, en course, ils traînaient de 1 à 2 m et s'étiraient jusqu'à 2,2 fois (le crabe de la page 3D s'étirait « beaucoup trop »). Ils ballottent encore dans les virages et les accélérations. Un os de membre doit pointer le long du membre (`membres` dans `page3d.py`), sinon Gelee replace le genou au-dessus de la hanche.
  - **Les yeux** clignent (parfois deux fois de suite), s'écarquillent après un coup, et les pupilles suivent le voisin le plus proche.
  - **`Choc()`** : la tête part dans le sens du coup, le corps s'écrase.
  - **`Frapper(prefixe, cible, touche)`** : la chaîne la plus proche (« Queue », « Tentacule », « BrasD ») prend de l'élan, s'étire comme un élastique jusqu'à la cible (jusqu'à 8 fois sa longueur), appelle `touche` au contact, puis revient en vibrant.
  - **Autres réglages** : `Etirer()` (anneau, réapparition), `Recul()` (tirs) ; `intensite` règle tout (0 = animations de Blender seules).
- **Onomatopées, refaites le 2026-12-11** (demandé par l'utilisateur, avec 4 images de référence : mots de BD en 3D gonflés, très colorés, style jouet) :
  - **une seule par lancement**, au moment où l'on appuie sur la compétence ou l'ulti (`Capacite.Utiliser` / `UtiliserUlti` → `Crier`) ; **plus rien** quand la capacité se termine (PFFFT !, TADAAA !, HOP ! retirés) ni quand quelqu'un est touché (PAF !, BOING !… retirés, avec le paramètre `cri` de `Frapper` / `Statut.Toucher`) ;
  - **à côté du coureur et au-dessus**, jamais dessus (du côté où il y a de la place, elle reste dans la vue) et **plus petite** (`Onomatopees.Echelle` = 0,5 de l'image rendue en plein écran, 75 % de ça en écran partagé) ; elle suit le coureur, jaillit, tremblote comme de la gelée (écrasée / étirée) et s'efface en 1,15 s, avec une ombre portée indigo ; seul le joueur qui la lance la voit ;
  - **ce sont des images rendues dans Blender** (`outils/onomatopees.py`, Cycles, fond transparent, environ 1 min 20) : lettres en Cooper Black gonflées et vernies, côtés plus foncés, gros contour indigo, posées de travers ; **nuage** festonné blanc pour la compétence, **pétard** à pointes en deux couches pour l'ulti, plus étoiles, gouttes ou traits de vitesse. Une image par perso et par bouton : `Assets/Plouf/Resources/Onomatopees/<perso>_capacite|_ulti.png` (`<perso>` = nom de la classe sans « Capacite » : globe, clown, pieuvre, crabe, blobfish, huitre), importées en sprites (mipmaps, 1024 au plus). Planche : `onomatopees/planche.png`. Pour changer un mot ou une couleur : `BULLES` dans le script, relancer, Unity réimporte tout seul ;
  - **les mots** :

    | Perso | Compétence | Ulti |
    |---|---|---|
    | Poisson-globe | POUF! | PIOU PIOU! |
    | Poisson-clown | FIOUUU! | PSCHHHH! |
    | Pieuvre | FLAP FLAP! | POUF! |
    | Crabe | CLIC CLAC! | ZING! |
    | Blobfish | BLOB! | MWAAAH! |
    | Huître | CLAP! | PTOU PTOU! |

  - pièges du rendu : le biseau des lettres pousse vers l'extérieur et bouchait les trous (on lisait « MWΛΛΛH ») : la courbe est rentrée d'autant (`offset`) ; le vernis reflète le ciel, qui est donc clair vers le haut de l'image et sombre face à la caméra (sinon les aplats sortent délavés) ; l'ombre posée par un « shadow catcher » prenait toute l'image, elle est faite dans le jeu.
  - Avant (2026-11-20) : bulle en étoile dessinée par code, avec le mot en texte, sur le coureur, à chaque action et à chaque coup reçu (les messages « AÏE ! » du HUD avaient été remplacés par ces bulles). **Pas de bulle pour les accélérations** (anneaux, cerceau) : demandé le 2026-11-20.
- **Dans Blender** (`animer.py`) :
  - les animations sont plus exagérées : anticipation, dépassement, gelée qui tremblote (`rebond()`), rebonds sur la selle et coups d'œil autour dans Rouler, poisson-globe qui se dégonfle en tournant ;
  - chaque œil a 2 os, `Oeil_G/D` (le blanc) et `Pupille_G/D`, que Unity fait cligner et regarder.
- **Testé le 2026-11-20** : coureurs placés côte à côte sur la piste, puis capacité déclenchée. La queue du clown touche le visage, la tentacule de la pieuvre prend son élan, le bras du crabe va pincer. Aucune erreur sur 20 s de capacités en boucle.

## Le son (demandé le 2026-12-17)

- **Musiques** dans `Assets/Plouf/Resources/Audio/Musiques/` (fournies par l'utilisateur) : `menu_music.mp3` pour le titre et la sélection, `race_music.mp3` dès le décompte. Les futurs bruitages iront dans `Resources/Audio/` (par exemple `Audio/Sons/`).
- **Lecteur** : `Scripts/Audio/Musique.cs`, appelé par `Course.AllerAuTitre` (`Musique.MorceauMenu`) et `Course.Lancer` (`Musique.MorceauCourse`). Deux pistes et un **fondu croisé de 2 s à puissance constante**, fondu d'entrée au lancement. Le même morceau redemandé ne redémarre pas, et le lecteur survit aux changements de scène (passer d'un circuit à l'autre sur le titre ne coupe pas la musique). Volume : `Musique.volume` (0,7).
- Le fondu suit l'**horloge réelle** et démarre à la 1re image après le changement : sinon le chargement d'une scène mangeait le fondu d'entrée, et à 5 images/s (la borne) un pas plafonné l'aurait étiré à 12 s.
- Testé en Play le 2026-12-17 : fondu d'entrée, titre → décompte, retour au titre, changement de circuit.
- **Bruitages** (2026-12-18) : `Scripts/Audio/Sons.cs`. Un son = un fichier de `Resources/Audio/Sons/` (wav, ogg ou mp3) **appelé par son nom** : pour en changer, on remplace le fichier en gardant le nom. Fichier absent = pas de son, sans erreur. 8 sons en même temps au plus, une petite variation de ton au hasard (±6 %) pour que deux sons pareils ne sonnent pas pareil. Volume : `Sons.volume` (0,8).
  - Les noms : `turbo` (anneau), `perle`, `capacite`, `ulti`, `choc` (on touche ou on est touché), `plouf` (gerbe d'eau, plus ou moins fort), `repechage` (l'hameçon dépose le coureur), `decompte` (3, 2, 1), `depart` (PLOUF !), `arrivee`, `menu_deplacer`, `menu_valider`, `menu_retour` (sélection des persos).
  - **Les fichiers actuels** (2026-12-18) viennent de 3 packs **Kenney, licence CC0** (libres, crédit facultatif) : Interface Sounds, Impact Sounds, Digital Audio (kenney.nl). turbo = `phaserUp3`, perle = `glass_001`, capacite = `powerUp7`, ulti = `zapThreeToneUp`, choc = `impactPunch_medium_002`, plouf = `drop_004`, repechage = `phaseJump1`, decompte = `tone1`, depart = `highUp`, arrivee = `threeTone1`, menu_deplacer = `toggle_002`, menu_valider = `confirmation_001`, menu_retour = `close_001`. Tous passés dans un compresseur puis mis au **même niveau (≈ -13 dB RMS)**, plus fort que la musique (≈ -20 dB) : l'utilisateur trouvait certains sons « vides ». Pas de son de moins de 0,14 s (les clics de 0,04 à 0,12 s ne s'entendaient pas sous la musique). Pour un nouveau son, le mettre au même niveau (ffmpeg : `acompressor`, puis `volume` jusqu'à ≈ -13 dB, puis `alimiter`). Il n'y a aucun vrai son d'eau dans ces packs : `plouf` est un « bloup » d'interface.
  - Piège : un son absent n'est **pas** retenu comme absent (dans l'éditeur, Unity garde les variables statiques d'une partie à l'autre, et un fichier ajouté après coup restait muet).
  - En course, seulement pour **les joueurs** (`Sons.Joueur`) : avec les 4 IA, ce serait la cacophonie. Sons en 2D, pas de spatialisation (une seule oreille pour deux écrans).

## Anneaux turbo animés (2026-12-18)

Le visuel des anneaux est un maillage du décor ; la zone qui donne le turbo (`AnneauTurbo`) est un objet à part, invisible. `AnneauTurbo` y ajoute au démarrage `Effets.Aspiration` : des traits de lumière jaunes et cyan partent du bord, filent dans le sens de la course et se resserrent, comme aspirés. Au passage d'un coureur, les traits s'emballent (vitesse ×3,5 qui redescend en 0,6 s) et une salve part. Le sens est celui de l'axe de l'anneau dans le JSON du circuit (`anneaux[].direction`).

Volcan Plouf est **hors course** (`horsCourse` dans `ConstructeurScene.Circuits`) : plus dans le build ni sur l'écran titre, Tout à l'égout s'ouvre au lancement. On peut encore le construire.

## Le HUD de course (refait le 2026-12-11)

Demandé par l'utilisateur (« la c'est vraiment naze ») : même style que les onomatopées, **fausse 3D façon jouet**, inspiré de Mario Kart mais dans notre thème, avec **la tête des persos sur la mini-carte**.

- **Disposition** (plein écran ; en écran partagé tout est à 60 %, sauf les noms des capacités, à 75 % au moins pour rester lisibles) :

  | Où | Quoi |
  |---|---|
  | en haut à gauche | deux **bulles de verre** (anneau jaune B5, anneau rose B6, « B5 » / « B6 » dedans, nom de la capacité dessous, « x4 » = ultis restants) ; le liquide monte avec la recharge ; prête, la bulle gonfle d'un coup, tremblote puis bat, le liquide brille et le « B5 » ondule ; grise quand il n'y a plus d'ulti. La 2e bulle s'écarte si les noms sont longs |
  | en haut à droite | le chrono (chiffres à chasse fixe, cyan clair) |
  | en bas à gauche | « TOUR » + « 2/3 » en jaune, la perle + « x12 » |
  | en bas à droite | la **grosse place** (1er en or, 2e argent, 3e orange, 4e cyan, 5e violet, 6e rose) qui saute et s'écrase quand elle change ; « J1 » / « J2 » au-dessus |
  | à droite, au milieu | la **mini-carte** avec la tête de chaque perso |
  | au milieu | les messages (décompte, PLOUF !, TOUR 2, CHASSE D'EAU !…) en grosses lettres jaunes qui tombent une à une ; les alertes (REPÊCHÉ !, MAUVAIS SENS !, HORS PISTE) en rose, qui ondulent |

- **L'atlas** : `outils/hud.py` (Blender, Cycles, environ 45 s, `blender -b --factory-startup -P outils/hud.py`, réutilise les fonctions d'`onomatopees.py`) rend toutes les pièces dans une seule image, `Assets/Plouf/Resources/Hud/Hud.png` (2048 x 2048), avec `Hud.json` (place de chaque pièce, pivot sur la ligne de base, avance des lettres, hauteur des capitales). Aperçu : `hud/atlas.png` ; planche de tout le HUD monté comme dans le jeu : `hud/planche.png` (`outils/planche_hud.py`). Les pièces :
  - les **lettres et chiffres** en Cooper Black gonflés, **blancs avec les côtés gris** (le jeu les teinte), contour indigo (`CARACTERES` : majuscules, chiffres, accents, ponctuation, « x ») ;
  - `rang_1` à `rang_6` (couleurs dans `RANGS`), `perle`, `bulle_capacite` / `bulle_ulti` (les anneaux), `reflet` (le dôme de verre) ;
  - `tete_<perso>` : le haut du perso pris dans le **FBX du jeu** (`Modeles/Coureurs/`, les sommets du corps, sans les membres ni le seabob), en autocollant blanc à bord indigo. À refaire si l'équipe change un perso.
  Import dans Unity : Default, mipmaps, Trilinear, 2048, compressé.
- **Le code** (`Scripts/Interface/`) : `Hud3D` (charge l'atlas, `Piece(nom)`, `Perso(coureur)` = nom de la classe de capacité sans « Capacite »), `Texte3D` (un texte en lettres de l'atlas, lettres un peu de travers ; `vague`, `entree`, `chiffresFixes`, `Teinter`, `Alpha`), `Hud` (réécrit, mêmes `Afficher` / `Cacher` / `Message` qu'avant).
- **La mini-carte** est dessinée par code (texture de 512) en couches : ombre décalée, bord indigo, bord blanc, piste **violette sous l'eau** (surface à plus de 2 m au-dessus de la piste : tuyaux, faille, bassins) et **turquoise à la surface**, reflet, damier de la ligne d'arrivée. Les têtes dodelinent ; celle du joueur est plus grosse, avec un halo jaune qui bat, et passe par-dessus les autres (empilées par place, le premier dessus).
- **Testé en Play mode le 2026-12-11** (Tout à l'égout, 1920x1080, solo et écran partagé) : décompte, PLOUF !, CHASSE D'EAU !, SUPER SAUT !, jauges vides et pleines, onomatopées à côté du joueur, mini-carte ; aucune erreur. Pour les captures : la vue Game de l'éditeur est en « Free Aspect » (très large) et `capture game_view` étire l'image ; passer en 1920x1080 avec `PlayModeWindow.SetCustomRenderingResolution` le temps du test, puis remettre la taille d'avant. Chaque `unity command` prend environ 2 s : en tenir compte pour viser un moment précis (le décompte dure 4 s).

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
- **Gameplay suggéré par le décor** : 3 anneaux qui font accélérer (un très haut), perles (une ligne à 9 m de haut dans la faille), geyser, tremplin. Les flèches au sol et 3 des 6 anneaux ont été retirés le 2026-11-20 (`liste_anneaux` et `fleches` dans `niveau_lagon.py`).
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

## Le niveau « Tout à l'égout » (`niveaux/tout-a-l-egout/`)

- Demandé le 2026-12-03, d'après un **tracé fait à l'élastique** par l'utilisateur (`Tracé/IMG_9645.jpg` dans le dossier `sae501/`, hors Git : la 2e photo) : « un truc dans les toilettes avec des égouts », le tracé se croise, donc **on passe dans les toilettes et on en ressort**. La 3e photo est devenue « L'aquarium englouti ».
- Le nom est une **proposition, pas encore validée**.
- **Le circuit** : une boucle de **667 m**, 3 tours, 6 coureurs, piste de 16 m. Un tour prend environ 30 s aux IA. Le tracé de la photo est relevé point par point (`TRACE_PX`, 0,16 m par pixel, centre de la cuvette = origine), puis lissé pour que les virages restent assez larges pour les tuyaux.
- **Les zones, dans l'ordre du tour** :
  1. **départ** dans le **canal des égouts** (eau verte, z = 0), voûte violette, quais, lampes vertes ;
  2. **tuyau de cuivre** qui remonte sous le sol de la salle de bain (plein d'eau : on y nage dans tous les sens) ;
  3. **le bec** : le tuyau sort de la paroi de la cuvette sur 8 m (`BEC`) et crache dans la cuvette, à travers un **cerceau** jaune et orange, dans un nuage d'écume ;
  4. **la cuvette** : tour de l'eau bleue (z = 24) autour d'une **île de mousse** avec des canards de bain, un **tourbillon d'écume** et des bouées ;
  5. **le siphon** : on plonge sous la porcelaine ;
  6. **le tuyau en S** derrière les toilettes, en PVC bleu puis en fonte ;
  7. **la descente** vers les égouts, jusqu'au départ.
- **Les deux croisements** sont séparés en hauteur : le tuyau de cuivre passe sous le sol (z 4) et le tuyau en S au-dessus (z 28,6) ; dans la cuvette on est à la surface (z 24 à 28), le siphon passe dessous (z 7).
- **La chasse d'eau** : toutes les 25 s, pendant 5 s, un fort courant (10 m/s) part du bec jusqu'après le siphon, le tourbillon s'emballe et les joueurs voient « CHASSE D'EAU ! ». Il y a aussi des courants permanents : 2,5 m/s dans le canal, 3,5 dans la cuvette, 5 dans le siphon.
- **Décor** : salle de bain géante (carrelage en damier, murs, fenêtre, lampe), abattant levé violet avec « PLOUF ! » écrit dessous, réservoir, rouleau de papier, ventouse, brosse, tapis rose. Pas de marque.
- **Les images** :

  | Image | Ce qu'elle montre |
  |---|---|
  | `plan.png` | le circuit vu du dessus (le plafond est caché) |
  | `vue_aerienne.png` | la cuvette et la salle de bain de haut |
  | `vue_cuvette.png` | le peloton dans la cuvette, l'île de mousse |
  | `vue_chute.png` | le poisson-globe qui sort du tuyau de cuivre par le cerceau |
  | `vue_egout.png` | le canal des égouts |
  | `vue_tuyau.png` | dans un tuyau |

- **Comment c'est fait** (`outils/niveau_egouts.py`) :
  - Le tracé est une spline lissée (`Trace`). Les tuyaux sont des anneaux autour de l'axe de la piste ; là où ils traversent la cuvette ou le sol, des cylindres (`Cylindre`) découpent les faces **au ras du tuyau** (`Niveau.percer`, depuis le 2026-12-10 : près d'un tuyau, la face est coupée en quatre, encore et encore, seulement là où passe le bord du tuyau, jusqu'à des morceaux de 45 cm ; depuis le 2026-12-11, les morceaux du bord sont **coupés en ligne droite** (champ continu `Cylindre.hors` : distance à l'axe, et plan de la bouche) au milieu de l'épaisseur de la paroi (R_IN + 0,5 m), plus de morceaux entiers gardés ou retirés, qui faisaient des dents de scie sur l'eau en travers de l'entrée du siphon ; percés ainsi : porcelaine, sol, eau de la cuvette, île de mousse et leurs collisions ; avant, on retirait des faces entières de 4 à 6 m, ce qui laissait des jours autour du tuyau de cuivre et des **trous dans le fond de la cuvette**, là où le siphon passe juste dessous, par où l'on passait sous le décor).
  - Chaque point de la piste a une **surface d'eau** et un **milieu** (0 égouts, 1 tuyau, 2 cuvette). Dans les tuyaux, la surface est mise à 1 000 m : on est toujours sous l'eau.
  - Un maillage « Collision » invisible fait les murs (canal, tuyaux, cuvette, île), plus l'extérieur des tuyaux partout où ils percent la cuvette (le siphon passe sous son fond, plus bas que le sol), une **goulotte** (`Niveau.goulotte`, visible et en collision, 2026-12-11) au bout des tuyaux qui s'ouvrent dans la cuvette, voir plus bas et un **mur invisible au-dessus du bord de la cuvette** (jusqu'à 76 m) : on n'en sort plus par un saut.
- **Côté Unity** (ajouté pour ce niveau, et sans effet sur Volcan Plouf) :
  - le JSON a en plus `surfaces`, `milieux`, `ambiances` (brume dessous et dessus pour chaque milieu), `courants`, `chasse`, `tourbillon`, et `tremplin: false` ;
  - `Piste.Surface(s)`, `Piste.Ambiance(s)`, `Piste.Courant(s)`, `Piste.ChasseEnCours` ; `Coureur` donne au `Seabob` son `NiveauEau` et son `Courant` à chaque pas ;
  - `Ambiance` prend la brume du milieu où est la caméra ; `Bonus/Tourbillon.cs` fait tourner l'écume ;
  - `ConstructeurScene` : MeshCollider sur « Collision », matériaux `EauEgout` et `EauCuvette`, lumière d'intérieur ;
  - **choix du circuit sur l'écran titre** : stick gauche / droite (au clavier J1 : Q / D) charge la scène précédente ou suivante du build.
- **Étanchéité, eau et repêchage (2026-12-10)**, après des essais de l'utilisateur (on s'envolait par-dessus le tuyau de cuivre, on passait sous la carte, texture bizarre autour du tuyau) :
  - **l'eau dépend de la position** : `Piste.Surface(s, p)`. Dans un tuyau plein, l'eau va jusqu'en haut seulement **dans** le tuyau (par-dessus ou à côté, c'est l'eau libre la plus proche le long de la piste) ; dans une gerbe, l'eau monte jusqu'en haut du jet seulement **dans** le jet (le calcul balistique de la gerbe est refait dans `Piste.HautDuJet`). Le JSON n'a plus les gerbes dans `surfaces` (eau brute) et donne la forme des tuyaux (`tuyau` : décalage de l'axe, rayon). Avant, l'eau suivait seulement l'avancement : juste après la bouche, on avait 38 m d'eau sur toute la largeur de la cuvette, et on nageait dans le vide jusqu'à l'île. `Coureur`, `CameraPoursuite`, `Ambiance` et `OmbreRonde` utilisent la version avec la position ;
  - **le bec de cuivre et l'entrée du siphon (2026-12-10, suite)** : la bouche du cuivre était au ras de la paroi, qui penche ; comme le tuyau y entre en biais, le bas de la bouche restait dans la porcelaine et on ressortait du tuyau dans le **creux de la porcelaine** (tout le volume entre l'intérieur et l'extérieur de la cuvette). Le tuyau sort maintenant en **bec** (8 m de plus : la bouche est à s = 182 au lieu de 174), et le bas est rattrapé par une goulotte (voir plus bas). Le bord du bec est cuivré (il était violet : la couleur était prise au bout exact, déjà dans la zone suivante). L'île de mousse entrait dans le haut de l'entrée du siphon (une plaque de mousse dans le tuyau, et sa collision) : percée. Le JSON donne les bouches dans la cuvette (`tuyau.bouches` : s et sens de l'intérieur) ; `Tourbillon.cs` les passe au shader `Plouf/Decor` (`_TrouA0/B0`, `_TrouA1/B1`, `_TrouRayon`, rien par défaut) pour que l'écume qui tourne ne se dessine pas dans les bouches. Le perçage adaptatif fait passer le niveau de 238 000 à 158 000 triangles et la collision de 28 000 à 9 100 faces ;
  - **goulotte aux bouches (2026-12-11, demandé par l'utilisateur : « que le tuyau soit pas coupé comme ça »)** : le siphon plonge à 23° et sa bouche est à moitié sous le fond de la cuvette (7,4 m) ; avant, une **pente en biais** (`rampe`, et avant elle un bouchon plat de 7 m) remplissait le bas de la bouche : vue de dedans, une grande dalle blanche coupait le rond du tuyau. Maintenant **le bas du tuyau continue en goulotte creusée dans le fond** jusqu'à ce qu'il en ressorte (siphon : 23 m, cuivre : 5 m), comme une rigole : la bouche reste un rond entier. Les faces sont celles du tuyau prolongé, coupées à la hauteur du fond (`rogner`, raccord exact à la bouche) ; la fin est là où **toute** la coupe du tuyau est sortie (le fond penche : pas seulement le point du bas) ; le fond de la cuvette et sa collision sont ouverts au-dessus (`percer_creuse`, coupe en ligne droite, 5 cm de recouvrement) ; un **rebord arrondi** (porcelaine) suit la jointure en U : sur chaque rangée on cherche l'arc du tuyau qui est sous le fond autour de son point le plus enfoncé, et « dedans » est pris à plat **en travers de la jointure** (pris le long du rayon du tuyau, il tournait dans le sens de la jointure et le rebord se tordait). `profondeur` (caustiques et teinte de l'eau) compte la goulotte comme l'eau de la cuvette : sinon ses sommets étaient « au sec » (plus de 60 cm sous la porcelaine) et chaque face mélangeait mouillé et sec, **des dents de scie** le long des parois. Pour chercher ce genre de défaut : rayons dans Unity (collisionneurs ajoutés en jeu à tous les rendus, `Camera.aspect` forcé au format de la capture), objets cachés un par un, et rendu Blender du maillage avant export (s'il est propre, le défaut vient de la couleur ou de la profondeur cuites dans les sommets). 9 000 triangles de plus (175 500) ;
  - **vérifié (goulotte)** : remplissage depuis la piste de la cuvette et depuis l'intérieur des deux bouches, la goulotte comptée comme de la place permise (elle descend sous 15 m) : aucune sortie ; au cuivre, le test des bouches signale 50 cases dans le tuyau sous un « plancher » vu par en dessous : **déjà 47 avec l'ancienne pente**, ce sont des cases dans le tuyau (à 1-4 m de l'axe), un défaut du test, pas un trou ; 150 s de course d'IA en ×3 (19 tours × 6) sans aucun repêchage ;
  - **vérifié** : remplissage de l'espace depuis la piste de la cuvette (cases de 1,5 m, sphère de la taille d'un coureur) : plus aucune sortie, ni par le fond ni par le bord (avant : 15 600 cases sous la cuvette, par les trous au-dessus du siphon) ; remplissage depuis l'intérieur des deux tuyaux près de leur bouche (cases de 75 cm) : on ne passe ni sous la pente ni derrière la paroi (avant le bec : 57 000 cases dans le creux de la porcelaine) ; essais de vol à côté de la gerbe et par-dessus le tuyau : on reste à 24 m ; 10 tours de 6 IA sans aucun repêchage ;
  - **le repêchage** (`Scripts/Course/Repechage.cs`, sur tous les circuits) remplace le replacement instantané, façon « canne à pêche géante » : quand un coureur se perd (sorti de la piste, coincé, **passé sous le décor**, ou B4), un hameçon doré avec son bouchon rouge et blanc descend du ciel, le ferre, le balade au bout du fil en gigotant et le relâche dans l'eau sur la piste (environ 2,5 s ; « REPÊCHÉ ! » à l'écran). Pendant ce temps, le `Seabob` est `Suspendu` (cinématique, sans collisions) et `Coureur` ne compte plus rien. Nouveau cas « perdu » : plus de 4 m sous le plus bas des sols sous la piste (`Piste.Plancher`, mesuré une fois en jeu par des rayons). Maillage de l'hameçon fait par code (couleurs des sommets, matériau des coureurs).
- **Testé en Play mode le 2026-12-03** : les 6 IA font les tours en 29 à 30 s sans jamais être replacées (pas de coincement dans les tuyaux ni la cuvette) ; le changement de circuit sur l'écran titre marche ; aucune erreur à part celles d'Anatidae (scores, `BackToMenu`). L'eau de la cuvette était délavée par la porcelaine blanche : elle est maintenant plus opaque (`COULEURS_EAU`) avec un reflet bleu.
- **Refonte graphique (2026-12-04)** : l'utilisateur voulait « un truc digne du dernier Mario Kart » qui tienne 60 images/s sur la borne (WebGL, 1920x1080, pas de carte graphique, écran partagé possible). On a commencé par ce niveau. Tout l'éclairage est **précalculé** (lightmaps), il ne reste au jeu que des lectures de textures :
  - **Matières** (`outils/textures.py`, `blender -b --factory-startup -P outils/textures.py -- <Assets/Plouf>`) : 16 matières (21 depuis l'aquarium, le 2026-12-11) (carrelage, porcelaine, cuivre, PVC, fonte, brique, pierre, vase, métal, plastique, mousse, bois, tissu, papier, lampe, défaut) peintes par numpy dans deux planches 4x4 (`Textures/Matieres_Couleur.png` : couleur + salissure ; `Matieres_Relief.png` : lissé, normale, occlusion), plus `Vagues.png` (normales de l'eau : longues ondulations, **pas de grain fin**, sinon les reflets grésillent comme de l'herbe), `Caustiques.png`, et `Shaders/Matieres.cginc` (échelle, salissure, lissé, relief, métal, reflet de chaque matière).
  - **Dans Blender** : `D.mat(..., matiere="brique")` donne la matière d'une face ; `export_unity` écrit 3 calques de coordonnées (UV de la texture, **Lightmap** dépliée par `uv_lightmap` (smart_project), et « Matiere » : n° de matière + 32 si la face a des UV, et la profondeur sous l'eau) et **soude** les sommets (`souder`) : sans ça les tuyaux « lisses » étaient à facettes et les lightmaps en miettes.
  - **Shaders** (`Assets/Plouf/Shaders/`) : `Decor` (couleur des sommets x matière, projection biplanaire pour les faces sans UV, lightmap directionnelle, reflets de la sonde projetés sur sa boîte, **éclats** = reflet brillant dans la direction de la lightmap, caustiques sous l'eau, absorption de la lumière par l'eau, émission, fondu en pointillés près de la caméra), `EauVive` (deux couches de vagues qui se calment au loin, reflets de la pièce, vue d'en dessous), `Coureur` (lumière des sondes : lumière principale tirée de leur direction, liseré, reflets), `Particules` (disque doux éclairé par les sondes), `Rayons` (rayons de soleil additifs), `OmbreRonde` (ombre sous les coureurs), `PostRendu` (image finale).
  - **Image finale** (`Scripts/Camera/PostRendu.cs`, une par caméra) : rendu HDR, halo (5 paliers, seuil appliqué **après** l'exposition), exposition automatique (moyenne des logarithmes, bornes 0,25 à 1,7), tons ACES, saturation, vignette, FXAA, tramage. Le projet est passé en **espace de couleurs linéaire** (tous les circuits).
  - **Éclairage** (`Scripts/Editor/ConstructeurEclairage.cs`, appelé par `ConstructeurScene` quand le JSON a une section `eclairage`) : soleil et lampes **cuits** (le soleil passe par la fenêtre ; une lampe tous les 16 m dans le canal, une tous les 12 m sous les bandes lumineuses des tuyaux, plus douce sur le cuivre), lightmap de 1024 (3 texels/m, directionnelle, 3 rebonds, environ 40 s de calcul : menu **Plouf > Cuire l'éclairage de Tout à l'égout**), sondes de lumière tous les 5 m le long de la piste (elles éclairent les coureurs), sondes de reflets (pièce, tronçons de canal et de tuyaux), rayons de soleil (`Rayons soleil`), jet d'eau du tuyau de cuivre en particules (`jet` dans le JSON), ombres rondes sous les coureurs.
  - **Caméra** (`CameraPoursuite`) : la position voulue et la position lissée sont toutes les deux dégagées des parois (sphère de 0,45 m) ; jamais à cheval sur la ligne d'eau ; la brume vient du milieu où est la caméra (pas le coureur). Vérifié sur un tour entier en pilote automatique : plus de caméra dans le décor ni de coureur caché ; un seul petit saut par tour, quand la caméra évite l'île de mousse.
  - **Caméra, suite (2026-12-11, tous les circuits)** : l'utilisateur voyait encore la caméra sortir des murs, et les autres coureurs passer devant la caméra (« on peut juste réduire leur opacité »).
    - **Murs** : la sphère de la caméra grandit avec son cadrage (`RayonCamera`) pour que les **coins du plan proche** restent devant les parois : en écran partagé l'image est très large et ses coins sont à 75 cm de la caméra, alors que la sphère ne faisait que 45 cm (on voyait à travers les murs, surtout dans les tuyaux) ; le point d'où l'on vise (1,5 m au-dessus du coureur) est lui aussi gardé sous le plafond ; les parois sont vues des deux côtés (`Physics.queriesHitBackfaces` le temps des tests) et un rayon fin complète la sphère, qui ne voit pas une paroi qu'elle touche déjà au départ. Du **décor visible sans collision** (les collisions sont faites pour les coureurs, qui nagent plus bas) arrête aussi la caméra : `mursVisibles` (île de mousse, bouts du canal, rochers de la faille, rocher de la cascade, passerelle, arches de départ), copiés au chargement dans une **scène physique à part** que seule la caméra interroge (pas de couche ni de réglage du projet en plus ; ne pas y mettre la `Piste` de l'aquarium : c'est le chemin de sable au ras des coureurs).
    - **Coureurs devant la caméra** : ils s'effacent **en pointillés** (`_Fondu` dans `Plouf/Coureur` et `Plouf/CouleursSommets`, trame `PloufTrame`, comme les jeux de kart) : restent opaques pour le tri, pas de faces intérieures. Chaque caméra règle la visibilité de chaque coureur juste avant son rendu (`OnPreCull`, `MaterialPropertyBlock`), donc **en écran partagé chacun voit ce qui le gêne lui**. Un adversaire passe à `visibiliteDevant` (30 %) s'il est dans le cône qui va de la caméra à la silhouette du joueur, ou s'il est à moins de `distanceFondu` (5 m) de la caméra ; le joueur lui-même s'efface un peu seulement si la caméra est collée à lui (contre une paroi). Lissé sur 0,1 s.
    - **Mesuré** avec une sonde temporaire (retirée) : copies de tout le décor visible dans une scène physique à part, puis à chaque pose on regarde si la ligne coureur → caméra traverse une collision ou un mur visible, et si un coin du plan proche est derrière un mur visible. « Torture » : le coureur posé tous les 3 m, à 15 endroits de la largeur et de la hauteur (jamais dans un mur), dans 6 directions, caméra placée d'un coup puis lissée pendant un quart de tour brusque. Cas à problème avant → après (plein écran / écran partagé) : Tout à l'égout 208 / 2 232 → **0 / 43** ; Volcan Plouf 147 / 169 → 6 / 8 ; l'aquarium et le parc ne changent presque pas, ce qui reste est de l'eau (rideau du toboggan, jets, cascade), des objets fins qu'on traverse en une image (lignes d'eau, arceaux des tunnels, poteaux du cerceau) et, dans l'aquarium, des poses sous le chemin de sable (impossibles en jeu). En vraie course à 2 joueurs sur l'égout (6 tours) : aucun passage derrière un mur. Vérifié en images : un coureur posé entre la caméra et J1 cache tout sans le fondu, laisse voir J1 avec ; en écran partagé il ne s'efface que pour J1.
  - **Réglages** : les couleurs et la force des lumières sont dans `niveau_egouts.py` (`exporter`, section `eclairage`) ; les vagues dans `ConstructeurScene` (`MateriauEau`) ; l'image finale dans `PostRendu` ; la lumière assagie dans `EclairageNiveau` (ci-dessous).
  - **Lumière assagie (2026-12-11)** : l'utilisateur trouvait le niveau trop saturé, les lumières trop fortes et les ombres trop dures. Mesuré : la lumière cuite rebondit sur des murs très colorés et en prend toute la couleur (sondes du tuyau de cuivre à (0,98 ; 0,22 ; 0,05), du siphon bleu vif, canal vert à cause des lampes vert citron), et la face des coureurs tournée vers la caméra recevait 3 à 5 fois moins de lumière que l'autre. `PloufCommun.cginc` a `PloufGris` (lumière ramenée vers le blanc) et `PloufAssagir` (pareil, plus un **plancher** de lumière qui s'efface sous une lumière franche) ; ils sont appliqués à la lumière qui arrive, **pas à la couleur des matières** (les briques restent roses et vertes), dans `Decor`, `Coureur`, `Particules`, `Jet` et `Remous`. Réglés par `EclairageNiveau` (`lumiereAssagie` 0,7 et `plancher` 0,15, variables globales remises à 0 quand le niveau s'en va). Image finale plus douce : `exposition` 1 (au lieu de 1,15), `halo` 0,35 (0,55), `saturation` 0,92 (1,12), `contraste` 0,93 (1,04) ; saturation et contraste remontés à 1 et `lumiereAssagie` à 0,5 le même jour (voir « Nettoyage » plus bas). Les **perles** sortaient brunes : leur matériau (Standard) perdait `_EMISSION` (Unity le retire quand le drapeau de lumière globale vaut « émission noire », il faut `globalIlluminationFlags = None`) et la couleur d'émission, donnée en sRGB, ne faisait que 0,1 en linéaire (maintenant 0,75). Pas de nouvelle cuisson : tout se joue dans les shaders.
  - **Nettoyage du 2026-12-11 (relevé en course d'IA, captures)** :
    - **coureurs, perles, bulles et bouées sombres dans la moitié de la cuvette à l'ombre** : la cuisson ne met dans les **sondes de lumière que la lumière directe**, pas le rebond (vérifié en recuisant : même résultat). À s = 300, une sonde valait 0,17 alors que la porcelaine autour est à 2-9 dans les lightmaps ; au soleil, 6. `Scripts/Editor/RebondSondes.cs` (appelé par `ConstructeurEclairage` à la fin de chaque cuisson, une seule fois : ça s'ajoute) relance 384 rayons par sonde vers le décor cuit, lit la lightmap et l'émission à l'endroit touché, multipliées par la couleur des sommets, et ajoute à la sonde **seulement ce qui manque** (rebond × (rebond − cuit) / rebond, sur la luminance moyenne ; environ 5 s). Ajouté partout au premier essai, il aplatissait et délavait les coureurs dans le canal, déjà bien éclairé par les lampes (« au départ, la lumière est horrible, l'image est pâle »). Ombre de la cuvette : 0,2 → 2 à 3,5 ; tuyaux : 0,5 → 1,1 ; canal : inchangé. Tout ce qui est éclairé par les sondes en profite (coureurs, perles, bulles, bouées, canards) ;
    - **image plus franche** (demandé après coup : « pâle et insipide ») : `PostRendu` saturation 0,92 → 1, contraste 0,93 → 1 ; `EclairageNiveau.lumiereAssagie` 0,7 → 0,5 (valeurs par défaut du code et de la scène, seule Tout à l'égout les utilise) ;
    - **anneaux en pointillés quand on les traverse** (siphon) : le fondu près de la caméra de `Plouf/Decor` se faisait sur la distance, et un anneau de 4,4 m de rayon restait tout le passage dans la bande de 3 à 6 m. Il se fait maintenant sur la **profondeur devant la caméra**, de 1,5 à 3 m : l'anneau s'efface en quelques images ;
    - **cuvette délavée** : en vue rasante, l'eau reflétait la salle de bain blanche presque telle quelle. `EauCuvetteVive` : `_MaxReflet` 0,75 → 0,5, `_TeinteReflet` 0,35 → 0,65 (dans `ConstructeurScene` et dans le matériau) ;
    - **on ne voyait plus rien en traversant une gerbe** (entrée du tuyau de cuivre : grosses traînées blanches sur tout l'écran ; sortie du bec et descente dans le canal : voile laiteux pendant ~1 s) : la caméra passe dans la nappe. `Plouf/Jet` s'efface devant la caméra (profondeur 1,5 → 4,5 m vue de dehors, 4 → 12 m vue de l'intérieur), `Plouf/Remous` aussi (1,5 → 4,5 m) ; les grosses particules ont leur propre matériau qui s'efface plus loin (`ConstructeurEclairage.Variante` : `ParticulesBouillon` dès 3 m, `ParticulesBrume` dès 5 m, contre 1,5 m pour les autres) ; et quand la caméra n'est « sous l'eau » que parce qu'elle est dans un jet (au-dessus de l'eau plate, `Piste.Surface(s, p, avecJets: false)`), `Ambiance` divise la brume de l'eau par 4. Vérifié au ralenti (×0,3) aux 3 bouches : il reste une éclaboussure de ~0,4 s à l'arrivée du bec dans la cuvette ;
    - **barre blanche éblouissante sur l'eau à la ligne de départ** : la « Ligne de depart » est un seul quadrilatère avec une texture en damier dans Blender ; l'export cuit les couleurs dans les 4 sommets, le damier disparaît, il reste une bande blanche très éclairée. `ConstructeurEclairage.Damier` (appelé par `PreparerDecor`) la redécoupe dans Unity en 17 × 3 cases violettes et blanches (coordonnées et lightmap interpolées depuis les coins, pas de nouvelle cuisson ; maillage `Modeles/Niveaux/Effets/<fichier du niveau> ligne de depart damier.asset` ; jusqu'au 2026-12-18, un seul `Ligne de depart damier.asset` servait à tous les niveaux, et construire l'aquarium déplaçait la ligne de l'égout chez lui). Pas réexporté depuis le Mac : sans Segoe UI Black, les textes du niveau auraient changé de police ;
    - **décompte** (tous les circuits) : il partait de 3,99 et affichait « 4 » pendant la première seconde, à 60 % d'opacité. Maintenant 3, 2, 1, PLOUF ! (`Course.Decompte = 3`) ; l'opacité est réglée par le HUD en fausse 3D du collègue (commit `0eab56b`) ;
    - piège : lancer une course de test par script (`Course.Demarrer`, `MenuManager` désactivé) **hors Play mode** modifie la scène ouverte : le `MenuManager` de la borne est resté désactivé et a été enregistré avec la scène (texte « Retour au menu » en bas à droite). Le script de test vérifie maintenant `EditorApplication.isPlaying` ;
    - piège : un script de test qui ajoute des `MeshCollider` au décor (rayons sur la lightmap) doit les retirer même s'il plante (`try/finally`), sinon ils partent avec la scène enregistrée : 77 collisionneurs en trop, et des coureurs bloqués à s = 665 avant la ligne. `RebondSondes` travaille sur des copies cachées, sur le calque 31.
  - **Gerbes aux bouches des tuyaux** (2026-12-10, demandé par l'utilisateur : on passait d'un tuyau plein d'eau à l'eau plate à mi-hauteur d'un coup) : les tuyaux pleins **crachent leur eau comme une buse d'égout** aux 3 endroits où ils touchent une eau plate : la bouche du tuyau de cuivre dans la cuvette, la sortie de la descente dans le canal et l'**entrée du tuyau de cuivre après la ligne d'arrivée** (demandée en plus : on plonge dans la gerbe pour entrer). `niveau_egouts.py` (`cascade`, `bouche`, `haut_du_jet`) écrit `jets` dans le JSON (centre de la bouche, sens de l'eau, haut du cercle, rayon, niveau de l'eau, vitesse, teinte) ; `ConstructeurEclairage.Gerbes` fabrique dans Unity la **gerbe** (maillage balistique : chaque point du cercle part dans l'axe du tuyau et tombe, shader `Plouf/Jet` : eau transparente et traînées fines à la bouche, de plus en plus d'écume en tombant, ondulations, reflets plafonnés), le **bouillon** posé sur l'eau (`Plouf/Remous`, écume qui s'éloigne de la chute en « flowmap »), des embruns, des paquets d'écume, de la brume et des gouttes (particules qui meurent sur un plan à la surface de l'eau). Texture `Textures/Ecume.png` (`textures.py ... ecume`). **Le niveau de l'eau du jeu suit le dessus de la gerbe**, mais seulement dans le jet (`Piste.Surface(s, p)`, voir « Étanchéité » plus haut) : on sort d'un tuyau porté par l'eau, la caméra reste sous l'eau tant qu'elle est dans la gerbe. Les maillages sont dans `Modeles/Niveaux/Effets/`. Vérifié en course (pilote auto, au ralenti) aux 3 bouches.

## Le niveau « L'aquarium englouti » (`niveaux/aquarium-englouti/`)

- Demandé le 2026-12-03, d'après le 3e **tracé fait à l'élastique** (`Tracé/IMG_9646.jpg`, hors Git). C'est un **grand aquarium public qu'on visite** (pas un aquarium de salon : ce premier essai a été abandonné). L'utilisateur voulait **un mélange** : un coup on nage **dans les bassins**, un coup dans les **tunnels de verre des visiteurs, inondés**, avec requins, tortues, poissons et baleine.
- **Le décor s'inspire de photos de vrais aquariums** (montrées le 2026-12-04) : un **hall dans le noir** devant des **vitres géantes qui brillent en bleu**, des visiteurs en ombres chinoises, des **tunnels en arc avec des arceaux noirs**, des murets en tôle et un sol sombre. Un premier décor en couleurs bonbon (carrelage en damier, piliers violets) a été refusé.
- Le nom est une **proposition, pas encore validée**.
- **Le circuit** : une boucle de **626 m**, piste de 16 m ; virages de 10 m au plus serré. Le tracé de la photo est relevé point par point (`TRACE_PX`, 0,16 m par pixel), avec quelques retouches pour que les tunnels ne se touchent pas (axes à 16,6 m au plus près).
- **Les zones, dans l'ordre du tour** :
  1. **départ** dans le **bassin de la baleine** (fond z = 0, eau à 24) : sable, pitons de rocaille, laminaires, bancs de poissons argentés, une baleine de 30 m ;
  2. **le tunnel des requins** (tunnel de verre inondé) : il traverse le bassin des requins et monte en spirale autour d'une colonne de rochers et de coraux, jusqu'à z 22 ;
  3. **le lagon des tortues**, à l'étage, sous une **verrière** (fond 19,5, eau 27,5) : on nage à la surface, avec des bouées, un îlot avec un palmier et le cerceau du grand saut ;
  4. **le tunnel du récif** : il redescend à travers le bassin des poissons tropicaux (coraux, anémones, méduses) jusqu'au bassin de la baleine.
- **La baleine souffle** : toutes les 24 s, pendant 4,5 s, un courant de 9 m/s pousse dans la boucle du bassin de la baleine, et les joueurs voient « LA BALEINE SOUFFLE ! ». Dans les deux tunnels, un tapis roulant d'eau pousse à 3 m/s.
- **Le hall des visiteurs** (au sec, on ne le voit qu'à travers les vitres) : environ 65 visiteurs debout devant les vitres (certains prennent une photo avec leur téléphone, des enfants montrent du doigt), des gradins avec du monde assis devant la grande vitre de la baleine, des bancs, l'accueil et la boutique dans les coins, des panneaux lumineux au-dessus de chaque bassin, un plafond noir avec des petits spots. Au-dessus de chaque vitre, un grand mur noir monte jusqu'au plafond (béton clair autour du lagon, qui est au soleil).
- **Les images** :

  | Image | Ce qu'elle montre |
  |---|---|
  | `plan.png` | le circuit vu du dessus (plafond caché) |
  | `vue_aerienne.png` | tout le bâtiment de haut, sans le toit |
  | `vue_vitre.png` | depuis les gradins du hall : la grande vitre de la baleine (comme sur la photo de référence) |
  | `vue_dedans.png` | dans le bassin de la baleine, vers la vitre et les visiteurs |
  | `vue_depart.png` | le peloton au départ, à la sortie du tunnel du récif |
  | `vue_requins.png` | dans le tunnel des requins |
  | `vue_tortues.png` | le lagon sous la verrière |
  | `vue_recif.png` | dans le tunnel du récif, avec les méduses |

  Deux vues de contrôle ne sont pas dans la liste par défaut : `sortie` (dans le tunnel des requins, vers le lagon) et `entree` (l'entrée du tunnel des requins, depuis le bassin de la baleine).

- **Comment c'est fait** (`outils/niveau_aquarium.py`) :
  - Chaque bassin « possède » des morceaux de piste (`Plan` : début, fin, portée, avance). Une carte de champs, découpée en carrés (marching squares), dit à qui appartient chaque point. Les murs (socle, vitre, montants, collision) suivent les frontières entre bassins et entre un bassin et le hall. Ils sont percés là où passent les tunnels, avec un collier autour.
  - **Les tunnels sont pleins d'eau** (`SURFACE_TUNNEL` = 1 000, comme les tuyaux de l'égout ; depuis le 2026-12-18) : on y est toujours sous l'eau. Les surfaces d'eau des bassins (lagon compris) sont trouées là où passe un tunnel (`eau_trouee`), coupées en ligne droite au ras du verre et au plan des bouches. *(Du 2026-12-04 au 2026-12-17, l'eau des tunnels était au niveau du lagon, 27,5 m, avec de l'air au-dessus et une bande d'eau posée dans le tube : voir « Corrections du 2026-12-18 ».)*
  - **Le tunnel des requins commence 6 m avant la frontière des bassins** (`s_A0 - 6`) : le mur baleine / requins coupe son entrée en biais, et sinon un morceau de vitre et de collision restait devant le bas de l'entrée.
  - **Sous un tunnel, le sable épouse le tube** (0,5 m en dessous) et le rejoint au niveau de la piste sur les côtés. Avant, il y avait une large tranchée, et un coureur pouvait se coincer dans le recoin sous le flanc du tube (vu en Play mode à la sortie du tunnel du récif).
  - Les tunnels sont des anneaux autour de l'axe de la piste : sol jusqu'à 40° du fond, muret en tôle jusqu'à 60°, verre au-dessus. Arceaux noirs tous les 3,5 m, lignes de lumière au pied et en haut des murets, flèches au sol. Les objets transparents (eaux et verres) passent par la couleur des sommets, sans `preparer` (sinon `cuire()` supprime les faces trop transparentes). *(Avant la refonte du 2026-12-11, voir plus bas.)*
  - Les animaux (baleine, requins, tortues) sont des objets séparés, avec l'origine au centre de l'animal. Dans Unity, `Effets/Nageur.cs` les fait onduler sur place.
  - Pour les rendus seulement : le toit et les murs du bâtiment font de l'ombre, des projecteurs éclairent chaque bassin d'en haut, l'eau est un volume qui brille un peu, un ciel bleu est posé au-dessus de la verrière.
- **Refonte graphique (2026-12-11)**, demandée par l'utilisateur avec 4 captures : « tout le travail que tu as fait pour la map toilettes, on va faire la même chose pour la map aquarium » (baleine, textures, lumières, bugs à l'entrée et à la sortie des tuyaux, plus de raccourci après la ligne d'arrivée), en restant le plus léger possible pour la borne :
  - **Tunnels refaits** (`tunnel()`) : **plancher plat au niveau de la piste** (`PONT = DECAL` : l'axe du tube est 3 m au-dessus de la piste, comme les IA qui nagent à piste + 1,3 m), matière `tapis` (grille antidérapante), muret en tôle jusqu'à 13° au-dessus du plancher, verre au-dessus, dessous en béton et bouchons aux bouts ; arceaux tous les 4 m, 4 bandes de LED, flèches sur le plancher ; cadres noirs et arc de LED aux bouches ; collision : voûte à R_IN, plancher, anneau extérieur, bouchons des bouches. **Les bouches** : le sable continue jusqu'au plancher, sans dalle ni trou. Le sable creusé sous un tube (`hauteur`) ne l'est plus **devant** les bouches : un point du sable n'est creusé par un tube que si sa projection sur l'axe tombe entre le début et la fin du tunnel (avant, le creusement débordait de 7,75 m et laissait une fosse devant chaque bouche).
  - **Plus de raccourci après l'arrivée** : une **rocaille** (`champ_rocaille`, `rocaille()`) remplit la boucle du bassin de la baleine : une crête entre la piste qui part (de la sortie du récif à s ≈ 40) et la piste qui revient (s ≈ 40 jusqu'au tunnel des requins), là où les deux branches sont à plus de 60 m l'une de l'autre le long du tour, plus un massif au milieu de la boucle (`roc_boucle`). Contour par marching squares (grille de 1 m), falaise en anneaux bruités jusqu'à 26,8 m (au-dessus de l'eau, qui est à 24), dessus fermé, blocs et 9 coraux sur les flancs ; collision en prisme jusqu'à 34 m. Vérifié dans Blender (remplissage 2D depuis s ≈ 5 : aucune case atteinte sur le retour) et dans Unity (sphères de 0,8 m lancées en ligne droite entre s −30…45 et s 135…190, à 7 hauteurs : **0 trajet libre sur 4 032** ; témoin le long de la piste : 96 sur 96).
  - **Nouvelle baleine** (`baleine()`, 4 080 triangles) : corps lissé d'un seul tenant (25 anneaux × 24), bleu, dos plus foncé, ventre blanc à sillons, grand sourire (`tube`), gros yeux, joues roses, évent, nageoires à bout blanc, deux lobes de queue. Placée le long de la grande vitre, côté vitre, à 15 m de la piste (recherche autour de la vitre : dans son bassin, hors rocaille, **loin des pitons** qui montent à 13 m, à plus de 12 m de la piste). En jeu, elle est éclairée par les sondes (`ConstructeurEclairage.PreparerNageur`).
  - **Matières** : 5 nouvelles dans `textures.py` (`sable` ondulé, `roche` en blocs fissurés, `beton` banché, `corail` poreux, `tapis` à rainures) ; l'atlas passe à 21 cases (2048 × 3072, 4 colonnes × 6 rangées). Les nouvelles cases tirent leur hasard à part : vagues et caustiques restent identiques (`Ecume.png` ne se refait qu'avec l'argument `ecume`). Tout l'aquarium a sa matière (`MatiereParDefaut`, `matiere=` partout).
  - **Lumière cuite** comme l'égout : `Niveau.profondeur` (eau du bassin au-dessus du point, < 0 dans les tunnels), `X.uv_lightmap`, et la section `eclairage` du JSON (`eclairage_jeu`) : soleil par la verrière, une grille de lampes sous la surface de chaque grand bassin (plus une au-dessus de la piste là où il en manque), une lampe tous les 12 m dans les tunnels, 13 sondes de reflets (bassins, tronçons de 40 m des tunnels, hall). La force de chaque bassin est calculée pour que le sable reçoive 0,9 de lumière directe. Lampes **presque blanches** : le bleu vient de l'absorption du shader et de la brume (des lampes bleues donnaient un poisson-globe kaki). Sable plus soutenu (`SABLE`) et brume plus profonde : un sable presque blanc prenait toute l'image. Cuisson : **Plouf > Cuire l'éclairage de L'aquarium englouti** (1 min environ, 2 lightmaps de 512). Les sondes de lumière le long de la piste valent de 0,5 à 1 dans les bassins et les tunnels et 2 à 2,7 dans le lagon ensoleillé.
  - **Allègement** : 477 600 → **242 900 triangles** à l'export (dont 23 000 de collision), 220 000 dessinés dans Unity. Les bancs de poissons (`banc_simple` : 42 triangles par poisson au lieu de 225) : 181 000 → 30 000 ; le décor des bassins (`algue_legere`, `anemone_legere`, `corail_branchu_leger`, moins de coraux) : 58 000 → 27 700 ; les enseignes en lettres (`resolution_u` 3 à l'export) : 48 000 → 12 000.
- **Corrections du 2026-12-17** (2 captures de l'utilisateur : « boucher le trou », « que ça rentre pas dans le rocher ») :
  - **trou dans le lagon à la sortie du tunnel des requins** (s ≈ 394) : `hauteur()` creusait le sable du lagon pour des tubes qui passent 10 à 20 m plus bas, dans le bassin d'en dessous (le tunnel du récif, le bas de la spirale des requins) : fosse de 7 à 11 m. Un tube ne creuse plus le sable d'un endroit s'il passe tout entier dessous (`a.z + rc < z_ici - 0,5`). Ça a aussi rempli d'autres fosses du même genre dans le fond du lagon (jusqu'à 14 m). Et dans les 3,5 derniers mètres d'un tunnel (`BOUCHE_PLEINE`), le sable reste juste sous le plancher : avec le sol exporté en cases de 3 m, le creux sous le tube débordait encore de 1 à 3 m devant chaque bouche ;
  - **l'anneau turbo du demi-tour** (so(40), bassin de la baleine) rentrait dans la pointe du massif de rocaille : plus de rocaille à moins de 18 m de lui (`DEGAGEMENT_ANNEAU`). La rocaille est d'abord tirée « à blanc » comme avant puis le hasard est remis à sa place (`rocaille()` / `batir_rocaille()`) : tout le décor posé ensuite reste au même endroit. Le raccourci reste fermé (remplissage 2D vérifié) ;
  - **IA coincées sous le tunnel du récif** (repêchées à s = 576-579, déjà avant ces corrections) : les **faces de collision des murs ne regardaient que le bassin voisin ou le hall**, et une face de collision n'arrête un coureur que du côté où elle regarde. Les IA qui frôlaient l'entrée du tunnel du récif côté lagon glissaient à côté du tube, traversaient le mur lagon / récif par derrière, plongeaient dans le bassin du récif le long du tube et se coinçaient dessous. Les murs de collision sont maintenant **des deux côtés** (`un_mur` : 11 500 → 18 800 faces de collision), et une **collerette** invisible (`COLLERETTE`, anneau de R_OUT à R_OUT + 7 m) entoure cette seule entrée (à la sortie des requins, le disque couperait la spirale). Il reste un recoin en pointe accessible en nageant très large (à plus de 14,5 m de l'axe). Vérifié : 7 courses d'IA en ×3 sans aucun coureur arrêté plus de 2,5 s ni repêché (avant : à peu près un repêchage par course) ;
  - pour chercher ce genre de fuite : un remplissage 3D avec des sphères (`OverlapSphere`) ne la voit pas, puisqu'il ne tient pas compte du sens des faces ; noter le trajet des coureurs avant chaque repêchage (position le long de la piste, écart, hauteur) montre par où ils passent.
- **Corrections du 2026-12-18** (2 captures de l'utilisateur : « l'eau bug à certains endroits », « t'as pas réglé le problème de l'arche qui rentre dans le rocher », « l'eau ne ressemble pas à ce que tu as fait pour le niveau des égouts ») :
  - **l'arche qui rentrait dans la roche, c'était l'arche de départ** (jaune et rose, « L'AQUARIUM ENGLOUTI » au-dessus), pas l'anneau turbo du demi-tour corrigé la veille (il était déjà à 7,7 m de la roche). Au départ, la piste qui revient (s ≈ 160) n'est qu'à 18,7 m d'axe à axe, et la crête de rocaille passe entre les deux à 7,5 m de l'axe : le pied de l'arche normale (rayon 10,8 m, boudin de 1,15 m) était dedans. Pour l'aquarium seulement, `NL.depart` prend `rayon`, `decalage` et `epaisseur` (Volcan Plouf garde ses valeurs) : arche de 8,5 m, boudin de 0,9 m, décalée de 2 m (`ARCHE_*`), le pied côté roche s'arrête à 7,35 m de l'axe ; et sur 14 m autour de la ligne, la crête est plus fine (1,8 m au lieu de 2,8) et poussée de 0,5 m vers le retour (`champ_rocaille`, `roc_arche`). Pied → roche : 1 m (avant : dedans) ; l'autre pied est hors de la piste, à 1,3 m d'un rocher. Raccourci toujours fermé (remplissage 2D) ;
  - **la plaque d'eau dans les tunnels** : la bande d'eau posée dans le tube au niveau du lagon (de l'air au-dessus, là où le tube monte plus haut) était juste à la hauteur de la caméra dans le haut de la spirale des requins (piste à 22 m, eau à 27,5) et à l'entrée du récif : on la voyait comme une plaque plate qui coupait le tube, et en triangle là où le tube redescend. Les tunnels sont maintenant **pleins d'eau** (plus de bande ; les objets « Eau tunnel … » ont disparu du FBX) ;
  - **l'eau des bassins coupée au ras du verre** : `eau_trouee` gardait ou retirait des carrés entiers de 50 cm autour des tubes (dents de scie le long du verre) ; les carrés traversés sont coupés en ligne droite (`Cylindre.hors`, `garder_positif`), et le lagon des tortues est troué aussi (avant, sa surface traversait le tube) ;
  - **des morceaux d'eau manquaient** : des faces d'eau avaient deux sommets confondus (coins des cases du marching squares), soudés à l'export ; Unity les jetait entières (« A polygon of Mesh 'Eau recif' … is self-intersecting and has been discarded », jusqu'à 3 m de côté). `nettoyer()` retire les sommets à moins d'1 cm avant de poser la face : plus aucun avertissement ;
  - **l'eau comme à l'égout** : toutes les eaux de l'aquarium prennent `EauAquariumVive` (`Plouf/EauVive`, `ConstructeurEclairage.MateriauEauAquarium` : vagues 0,5, taille 7 m, reflet maximal 0,6, teinte des reflets 0,5 ; `ConstructeurScene` la donne aux objets « Eau … » de ce circuit), au lieu de `Plouf/Eau` (aplat sans vagues). Le lagon est plus soutenu et plus opaque (`TRANSPARENTS` : `1F98B8` à 0,82, avant `35BFCF` à 0,6) : il ressortait délavé, comme un voile, sur le sable blanc au soleil. Réglé en comparant 4 essais en jeu avec l'eau de la cuvette ;
  - vérifié en Play mode : captures aux mêmes endroits qu'avant (bouches et intérieur des deux tunnels, haut de la spirale, arche, lagon, bassin de la baleine), 2 courses d'IA en ×3 sans aucun repêchage ; planche avant / après : `niveaux/aquarium-englouti/corrections_2026-12-18.png`.
- **Ombre et allègement du 2026-12-18 (suite)** (capture de l'utilisateur : « règle ce petit problème d'ombre », et « l'optimisation de Tout à l'égout, exactement la même chose pour l'aquarium ») :
  - **la bande d'ombre sur la piste** (bassin de la baleine, s ≈ 60 à 90, en travers de la piste près de l'anneau turbo) venait de la lightmap de la `Piste`, pas d'un objet qui fait de l'ombre (piste cachée en Play mode : plus de bande). Deux causes :
    1. **lightmap périmée** : le FBX avait été réexporté (nouveaux UV) après la cuisson. Toujours recuire après le dernier export ;
    2. **texels jetés par la cuisson** : les `Linteaux` (murs noirs au-dessus des vitres, jusqu'au toit) n'ont qu'une face, tournée vers le hall ; depuis l'intérieur des bassins, 20 à 25 % des rayons partis de la piste tombaient sur leur dos. Unity jette alors le texel et le remplit avec ceux d'à côté (carrés de 32 texels dans la lightmap) : la piste du bassin de la baleine sortait presque toute en remplissage, plus sombre que le sable (2,35 contre 4 à 6). Les linteaux prennent maintenant le matériau `DecorDouble` (`Decor` avec la lumière globale double face, `ConstructeurEclairage.MateriauDecorDouble`). Après : piste 8,6 à 9,6, plus claire que le sable comme ailleurs, 0 point sous 0,6 fois le sable sur tout le tour ;
    pour chercher ce genre de texels jetés : des rayons au hasard depuis la surface, sur des copies des maillages du décor (couche 31, `Physics.queriesHitBackfaces`), en comptant ceux qui tombent sur le dos d'une face et sur quel objet. Restent des dos vus depuis des endroits cachés (sable sous la piste, rocaille enfoncée), sans effet à l'écran ;
  - **allègement**, mesuré avec le compteur de Unity (`UnityStats.batches`, J1 posé tous les 40 m, mode borne, seul) : **82 → 70 dessins par image en moyenne, 133 → 99 au pire** ; Tout à l'égout, même mesure : 73 en moyenne, 112 au pire. Avant tout ça, à la façon de `cout.sh` (un dessin par objet visible) : 118 en moyenne, 213 au pire, contre 80 et 140 à l'égout :
    - **découpe en carreaux seulement pour les gros objets** (`DECOUPE_MINIMUM` = 15 000 triangles) : sol du hall, plafond, socles, montants, sable et balises (5 000 à 12 000 triangles) restent d'un seul tenant (162 → 97 objets) ; ils coûtaient 5 à 8 dessins chacun pour presque rien d'évité. Les eaux, les verres et la collision gardent la découpe habituelle (un verre d'un seul tenant serait trié comme un seul objet transparent) ;
    - **perles dessinées ensemble** (GPU instancing sur `Perle.mat`, `ConstructeurScene`) **et sans sondes de reflets** (`Perle.cs`) : Unity ne regroupe que les perles qui ont la même sonde, et il y en a 13 dans l'aquarium ; 40 perles à l'écran faisaient 25 à 33 dessins, maintenant 3 à 5. Elles brillent par leur émission : pas de différence à l'œil. Vaut pour tous les circuits ;
  - vérifié : captures aux endroits de la bande avant / après et sur tout le tour, une course d'IA en ×3 (environ 600 tours en tout, les IA continuent après l'arrivée) sans aucun repêchage ni erreur.
- **Côté Unity** : le circuit est le 3e de `ConstructeurScene.Circuits` (scène `Course_Aquarium`). Les objets « Verre … » prennent le matériau `Verre` (shader `Plouf/Verre`), les « Eau … » `EauAquariumVive` (depuis le 2026-12-18), et les animaux reçoivent `Nageur` (et le matériau `Decor` éclairé par les sondes depuis la refonte). Depuis la refonte, le niveau est éclairé (`DonneesPiste.Eclaire`) : `ConstructeurScene` garde le `MeshCollider` du sable (« Terrain ») dans ce cas ; `ConstructeurEclairage` a les tailles de lightmap des grands objets de l'aquarium (`Echelle`), passe aux sondes les bancs de poissons et les enseignes (`EstEnseigne` : nom en majuscules), et lit le nombre de rangées de l'atlas des matières dans l'image (`ReglerTextures`, 4096 au plus). `ChasseDonnees` a un champ `annonce` (« CHASSE D'EAU ! » par défaut). Scène construite le 2026-12-04 dans l'éditeur ouvert (`unity command script eval`, en appelant `Construire` sur ce seul circuit).
- **Testé en Play mode le 2026-12-04** (6 IA, 3 puis 5 tours) : environ 25 s par tour (75 à 80 s pour 3 tours), aucune erreur à part le serveur des highscores injoignable. Au 1er essai, le crabe est resté coincé sous le flanc du tunnel du récif sans être replacé : en tremblotant, sa vitesse repassait au-dessus du seuil de `Coureur`. Corrigé côté décor (le sable sous les tubes) et côté jeu : **`Coureur` replace aussi un coureur qui accélère sans avancer sur la piste** (4 s pour une IA, 7 s pour un joueur). Au 2e essai sur 5 tours, aucun coureur n'a été replacé. En éditeur, `Coureur.Replacer` écrit « Plouf : … repêché à s = … » dans la console, pour voir où l'on se coince.
- **Testé en Play mode le 2026-12-11** (après la refonte, 1920x1080, IA, ×3) : 3 tours en 82 à 92 s, aucun repêchage, aucune erreur (à part l'envoi des stats, coupé exprès) ; captures aux bouches des deux tunnels, dans les tunnels, au lagon, au départ, la baleine et la rocaille vue d'en haut. Tout à l'égout revérifié avec le nouvel atlas.
- **Essai de nettoyage du 2026-12-11, annulé** (l'utilisateur reprend les maps une par une, faites chacune d'un seul prompt ; Volcan Plouf est laissé de côté, c'était une map de test). Des corrections ont été faites puis **toutes annulées** à la demande de l'utilisateur : la **refonte visuelle** (celle de Tout à l'égout) n'est pas encore faite sur cette carte, on corrigera après. À reprendre à ce moment-là :
  - **remarques de l'utilisateur** : le sol n'a aucune texture, il est plat et sans intérêt ; les **murs en verre rentrent dans les autres éléments** ; il y a parfois des bugs visuels ;
  - **relevé en Play mode** (6 IA, 3 tours, aucun repêchage) : 504 000 triangles (bancs de poissons 182 000, décor des bassins 57 000, perles 50 000 = sphères Unity de 768 triangles sur tous les circuits, textes 3D 48 000, visiteurs 33 000, arceaux 31 000) ; la caméra traverse l'anneau turbo du tunnel des requins (il bouche la moitié de l'écran) ; la surface des bassins vue d'en dessous fait une plaque cyan unie (`Plouf/Eau`, `_Dessous`) ; sable à grosses facettes (`Terrain` et `Piste` en `lisse=False`) ; image délavée (le « hall dans le noir » du concept ne se voit pas), lagon des tortues terne, bornes de bord de piste qui ressemblent à des cailloux enneigés, baleine anguleuse ;
  - **pistes essayées qui marchaient** : bancs de poissons légers à l'export (~50 triangles par poisson), `resolution_u = 3` sur les textes (504 000 → 335 000 triangles en tout), fondu en pointillés près de la caméra pour les anneaux, ondulations et transparence de l'eau vue de dessous, `lisse=True` sur le sable.
  - **Police sur Mac** : `A.etiquette` charge `C:/Windows/Fonts/seguibl.ttf` ; sur Mac le fichier manque et `fonts.load` ne dit rien (police par défaut de Blender, erreurs « Unable to pack file »). Prévoir Arial Black en secours si on exporte depuis le Mac.
  - Note du 2026-12-17 : la refonte visuelle de cette carte a été faite le 2026-12-11 dans une autre session (voir « Refonte graphique (2026-12-11) » plus haut : tunnels, rocaille, baleine, matières, lumière cuite, 242 900 triangles), poussée le 2026-12-17. Les remarques ci-dessus sont à revérifier dessus.
- **Attention, les courses de test envoient leurs résultats au vrai site** (`Statistiques.Adresse`) : pour un test, mettre `Plouf.Statistiques.Adresse` sur une adresse bidon au début du Play mode. Les parties 14 et 15 du 2026-12-04 sont des courses de test faites uniquement par des IA.

## Le niveau « Le grand plongeon » (`niveaux/grand-plongeon/`)

- Demandé le 2026-12-04, d'après le 4e et dernier **tracé fait à l'élastique** (`Tracé/IMG_9644.jpg`, hors Git). Thème choisi par l'utilisateur : un **parc aquatique**, en plein air. Comme pour l'aquarium, **le décor imite de vrais parcs aquatiques** (dalles beiges, margelles blanches, carrelage bleu, toboggans en fibre de couleur, tours en acier, transats et parasols) ; les couleurs vives vont bien ici.
- Le nom est une **proposition, pas encore validée**.
- **Le circuit** : une boucle de **634 m**, piste de 16 m ; virage le plus serré : 9,8 m. Le tracé de la photo est relevé point par point (`TRACE_PX`, 0,115 m par pixel). Le pied du tracé (la boucle du bas) devient la **tour des toboggans**, et la piste en fait le tour en hauteur. Les deux branches du tracé passent à 23,9 m l'une de l'autre au plus près.
- **Les zones, dans l'ordre du tour** :
  1. **départ** dans la **piscine à vagues** (eau à 0, fond à −4, avec une plage qui monte doucement côté extérieur) ; une île au milieu de la boucle, avec un snack ;
  2. **la rivière lente** (courant de 3 m/s) : faux rochers, cascade avec palmiers, une passerelle, des bouées et des canards ;
  3. **la remontée**, un toboggan vert qui **monte** de 0 à 14 m (6,8°) : des buses sur les côtés poussent l'eau vers le haut (courant de 9 m/s) ;
  4. **le bassin perché** (eau à 14 m), qui fait le tour de la tour des toboggans ;
  5. **le grand toboggan** jaune, qui redescend jusqu'à 6,5 m (courant de 5 m/s, plus 4 m/s dans la partie raide à 10,2°). L'eau déborde au bout en rideau, et **on saute** à travers le cerceau dans la piscine à vagues.
- **La vague** : toutes les 22 s, pendant 5 s, un courant de 8 m/s pousse dans la piscine à vagues, et les joueurs voient « LA VAGUE ! ». La machine à vagues est le bâtiment bleu au bout de la piscine.
- **Le décor du parc** : tour des toboggans ouverte (socle plein, étage et toit sur poteaux d'acier, escaliers, tentes de couleur, enseigne « LE GRAND PLONGEON »), trois toboggans tubes en spirale depuis le toit, une tour **kamikaze** rouge avec deux pistes presque à pic et leur bassin d'arrivée, une **pataugeoire** ronde (champignon, petit toboggan, jets d'eau), l'île des enfants (seau qui se renverse), des **vestiaires** et un **restaurant** avec terrasse, des **paillotes** sur les pelouses, des lignes d'eau, des maîtres-nageurs sur leur chaise, environ 140 transats, et des **baigneurs** (allongés, debout au bord de l'eau, dans l'eau peu profonde de la plage, des enfants dans la pataugeoire). Autour : une haie, des arbres, des collines.
- **Les images** :

  | Image | Ce qu'elle montre |
  |---|---|
  | `plan.png` | le circuit vu du dessus |
  | `vue_aerienne.png` | tout le parc de haut |
  | `vue_depart.png` | le peloton au départ, dans la piscine à vagues |
  | `vue_riviere.png` | la rivière lente, la passerelle et la cascade |
  | `vue_remontee.png` | la remontée, avec les jets et la tour |
  | `vue_bassin.png` | le bassin perché, le long de la tour |
  | `vue_toboggan.png` | la descente du grand toboggan |
  | `vue_saut.png` | le bout du grand toboggan, le rideau d'eau et le cerceau |
  | `vue_parc.png` | depuis la pelouse : la tour kamikaze et une paillote |

- **Comment c'est fait** (`outils/niveau_parc.py`) :
  - La ligne de la piste passe **1,6 m sous la surface** (`NAGE`) : on nage juste sous l'eau, comme ailleurs. La hauteur de l'eau le long du tour (`surface_brute`) est lissée, sauf à la lèvre du grand toboggan, qui reste franche ; après la lèvre, la ligne suit une parabole de saut sur 25 m.
  - Une **bande** (arbre kd le long de la piste) donne, pour chaque point du sol, sa distance au bord de l'eau. Les sols (pelouse, dalles), les fonds des bassins, l'eau et les murs sont découpés en carrés (marching squares) dans ces champs ; les murs suivent les bords (carrelage dans la piscine, faux rocher dans la rivière).
  - Les toboggans et le bassin perché sont des **coupes en U balayées** le long de la piste (`coupe_toboggan`, `coupe_bassin`). Le fond est peint en 7 couloirs, une bande d'eau est posée dedans, et un maillage « Collision » invisible suit les parois.
  - Le décor évite les bassins et ce qui est déjà posé avec `libre()` (grille `NL.Occupation`) ; la tour garde son pied (`dans_tour`).
  - Lancer : `blender -b -P niveau_parc.py -- <dossier> [vues] [rapide]`, `verif` pour les seules mesures, `export` avec `<…/Assets/Plouf>` pour Unity.
- **Côté Unity** : le circuit est le 4e de `ConstructeurScene.Circuits` (scène `Course_Parc`). Il a des maillages « Collision » (les toboggans) mais il est **en plein air** : le champ `dehors` du `Circuit` empêche la lumière d'intérieur que prennent les autres circuits qui ont des collisions. Les eaux « Eau parc » et « Eau toboggans » prennent le matériau `Eau`, avec la couleur dans les sommets. Scène construite le 2026-12-04 dans l'éditeur ouvert (même méthode que pour l'aquarium).
- **Testé en Play mode le 2026-12-04** (6 IA, 3 tours) : environ **19 s par tour** (le 1er arrivé en 68 s), personne replacé, aucune erreur à part l'envoi des statistiques, coupé exprès. C'est le circuit le plus rapide : les courants de la remontée et du toboggan poussent fort. À la fin de la course, l'écran « Nouveau record » de la borne s'ouvre : ne pas saisir de nom pendant un test.

## Le prototype Unity (`../sae501-unity-anatidae/`)

- Commencé le 2026-11-13 : un **prototype jouable** de Volcan Plouf, fait avec les modèles de `crea/`. Le projet Unity est le toolkit Anatidae (Unity 6.3 LTS `6000.3.24f1`, Built-in Render Pipeline, ancien Input Manager, cible Web). Le package **Pipeline** (`com.unity.pipeline`) y est installé pour piloter l'Editor avec le CLI `unity`.
- **Tout le jeu est dans `Assets/Plouf/`.** On ne touche pas à `Assets/Anatidae/` ni à TextMesh Pro :

  | Dossier | Contenu |
  |---|---|
  | `Modeles/Coureurs/` | les 6 persos sur leur seabob, un FBX animé chacun (squelette + 4 animations, 8 000 à 11 700 triangles), exportés par `page3d.py` (persos de la page 3D) |
  | `Modeles/Projectiles/` | les projectiles des ultis : `pic`, `pince`, `perle`, `bisou` |
  | `Animations/` | un Animator Controller par perso (créé par le script d'éditeur) |
  | `Scripts/Capacites/` | `Statut`, `Capacite`, `Projectile` et `Persos/Capacite<Perso>` (voir « Les capacités ») |
  | `Modeles/Niveaux/` | `volcan_plouf.fbx` (26 objets, environ 720 000 triangles) et `tout_a_l_egout.fbx` (80 carreaux, 98 000 triangles) |
  | `Donnees/` | `volcan_plouf.json`, `tout_a_l_egout.json` : tracé, anneaux, cerceau, flèches, perles, geyser, et pour l'égout surfaces, milieux, courants, chasse d'eau (coordonnées Blender) |
  | `Shaders/` | `CouleursSommets` (couleurs cuites dans les sommets, alpha = émission) et `Eau` |
  | `Materiaux/`, `Scenes/` | créés par le script d'éditeur ; une scène par circuit : `Scenes/Course_VolcanPlouf.unity` et `Scenes/Course_ToutALEgout.unity` |
  | `Scripts/Course/` | `Piste` (lit le JSON, hauteur de l'eau), `Coureur` (tours, replacement), `Repechage` (l'hameçon qui ramène un coureur perdu), `Course` (titre, décompte, classement, score) |
  | `Scripts/Pilotage/` | `Seabob` (physique), `PiloteJoueur` (commandes de la borne), `PiloteIA` |
  | `Scripts/Bonus/` | anneaux, flèches, perles, tremplin, cerceau, geyser, tourbillon (égout) |
  | `Scripts/Camera/` | `CameraPoursuite`, `Ambiance` (brouillard bleu quand la caméra passe sous l'eau) |
  | `Scripts/Interface/` | `Hud`, `Hud3D`, `Texte3D` (le HUD de course en fausse 3D), `Menus`, `Ui` (interface fabriquée par code) |
  | `Scripts/Effets/` | bulles, écume, gerbes d'eau |
  | `Scripts/Editor/` | `ConstructeurScene` : menu **Plouf > Construire les scènes de course** (tous les circuits dont le JSON existe, liste `Circuits`) ou **Plouf > Construire seulement Tout à l'égout** |

- **Version en ligne (WebGL)** : menu **Plouf > Exporter la version web (en ligne)** (`Scripts/Editor/ExportWeb.cs`). Il produit `Builds/VolcanPlouf-web/` et `Builds/VolcanPlouf-web.zip` (environ 20 Mo, hors Git) en 17 min la première fois (passage en WebGL), puis 1 à 2 min.
  - L'export est en gzip avec décompression de secours, donc il marche sur n'importe quel hébergeur sans réglage (itch.io : envoyer le .zip en projet HTML).
  - Il utilise la page `Assets/WebGLTemplates/PloufEnLigne` : jeu en 16:9 au centre de la fenêtre, barre de chargement, aide des touches pendant le chargement. **Pas de bouton plein écran** (retiré le 2026-12-04 à la demande de l'utilisateur, aussi dans le build de `builds/`, la copie d'anatidae-arcade et `/jeu/` en ligne, ancienne page gardée dans `~/jeu-index-avant-plein-ecran-2026-12-04.html` sur le serveur) : ne pas le remettre.
  - Les réglages WebGL du projet (ceux de la borne) sont remis comme avant.
  - `Assets/Plugin/BackToMenu.jslib` ne renvoie au menu de la borne (`localhost:3000`) que si la page est servie en local. En ligne, le retour automatique après 60 s sans manette ne fait rien.
  - En ligne, la console affiche des `ERR_CONNECTION_REFUSED` : c'est le tableau des scores de la borne, qu'on ne peut pas joindre hors de la borne. Sans conséquence.
  - Test local : configuration `volcan-plouf-web` dans `sae501/.claude/launch.json` (serveur Python sur le port 8090).
  - La **résolution qui s'adapte** est réglée par le jeu lui-même depuis le 2026-12-17 (`Scripts/Camera/Qualite.cs`, voir « Performances sur la borne ») : la page ne s'en occupe plus. Le jeu change `Module.devicePixelRatio` par `Assets/Plugin/Qualite.jslib` puis envoie un événement `resize` : sans cet événement, Unity ne relit pas la résolution.
- **Optimisations (2026-11-26)**, mesurées dans le navigateur sur ce PC (puce Intel UHD intégrée) :

  | Situation | Avant | Après |
  |---|---|---|
  | Écran titre, 1280x720 | 111 images/s | 144 images/s (limite de l'écran) |
  | Course, 1280x720 | 99 images/s | 144 images/s |
  | Course, 1920x1080 | — | 92 images/s |

  L'utilisateur voyait 15 images/s sur sa machine. Ce qui a été fait :
  - **Niveau découpé en carreaux de 80 m** à l'export (`export_unity.decouper`, appelé par `niveau_lagon.py export`) : 25 objets deviennent 298. Unity ne dessine que les carreaux devant la caméra. Les normales d'origine sont gardées, donc pas de raccord visible ;
  - **le décor ne projette plus d'ombres**, seuls les coureurs le font, sur 35 m (`Ambiance.distanceOmbres`) ;
  - **sous l'eau, on dessine jusqu'à 160 m seulement** (la brume cache le reste) ; au-dessus, jusqu'à 700 m ;
  - **shader `CouleursSommets` allégé** : éclairage maison (une seule lumière, diffus adouci + reflet) à la place du « Standard » de Unity ;
  - **qualité WebGL réglée sur « Medium »** : une lumière, ombres nettes sur une seule cascade, pas de reflets en temps réel.
- **Ambiance sous l'eau (2026-11-26)** : l'utilisateur avait « l'impression d'être dans le vide ». Désormais :
  - un fond marin en dégradé avec des rayons de lumière qui tombent de la surface (`Plouf/FondMarin`, matériau `FondMarin`) ;
  - une brume plus dense, qui teinte aussi ce qui est proche, et un soleil plus bleu ;
  - le décor qui bleuit avec la profondeur (moins sur les persos, matériau `Coureurs` avec `_TeinteEau` à 0,35) ;
  - des caustiques qui dansent sur le sable ;
  - de la « neige marine » : des particules qui flottent autour de la caméra et donnent la sensation de l'eau et de la vitesse.
- **De Blender à Unity** (depuis `crea/`) :
  ```powershell
  & $blender -b -P outils\animer.py -- tous ..\sae501-unity-anatidae\Assets\Plouf\Modeles            # persos animés + projectiles
  & $blender -b -P outils\animer.py -- crabe ..\sae501-unity-anatidae\Assets\Plouf\Modeles apercus   # un seul perso, avec les images d'aperçu
  & $blender -b -P outils\niveau_lagon.py -- ..\sae501-unity-anatidae\Assets\Plouf export
  & $blender -b -P outils\niveau_egouts.py -- ..\sae501-unity-anatidae\Assets\Plouf export     # Tout à l'égout (3 s)
  & $blender -b -P outils\niveau_aquarium.py -- ..\sae501-unity-anatidae\Assets\Plouf export   # L'aquarium englouti
  & $blender -b -P outils\niveau_parc.py -- ..\sae501-unity-anatidae\Assets\Plouf export       # Le grand plongeon (6 s)
  ```
  (`export_unity.py coureurs` est retiré : il réexportait les anciens persos, sans squelette.)
  Puis, dans Unity : **Plouf > Construire les scènes de course**. Ça règle l'import des FBX et crée les matériaux, puis reconstruit une scène par circuit et les met dans le build (Volcan Plouf en premier). On peut le relancer après chaque export.
  - Les couleurs sont **cuites dans les sommets** (les dégradés et la nacre de Blender ne passent pas en FBX) : un seul matériau par objet. Les faces transparentes (bulles, verres) sont retirées.
  - En mode `export`, `decor.QUALITE = 0.5` divise par deux les segments du décor. Le sol et l'eau passent sur une grille de 3 m.
  - **Repère** : Unity = (−x, z, −y) par rapport à Blender (`Piste.Convertir`). Les persos regardent vers +Z.
- **Le jeu** :
  - **Commandes** (borne) : le stick dirige (gauche/droite) et fait plonger ou remonter **comme un avion** : poussé vers l'avant, on plonge ; tiré vers soi, on remonte (inversé le 2026-12-18 à la demande de l'utilisateur, plus intuitif ; `PiloteJoueur.commeUnAvion`, décocher pour revenir à l'ancien sens ; au clavier, Z/W fait donc plonger). Pour l'ulti, le stick tiré vers soi tire toujours vers l'arrière. B1 accélère, B2 freine ou recule, B4 replace sur la piste (l'hameçon du repêchage), B5 capacité, B6 ulti (B3 ne sert plus : le turbo a été retiré le 2026-11-20). Au clavier, J1 joue avec ZQSD/WASD et F G R T Y, J2 avec les flèches et le pavé 1 2 4 5 6.
  - **Maniabilité** (2026-12-03, l'utilisateur trouvait les persos « super lourds et très durs à faire tourner ») :
    - le stick est lu **brut** (`GetAxisRaw`) et lissé par `PiloteJoueur.reactivite` (0,12 s jusqu'à plein braquage, retour au neutre 2 fois plus vite). L'Input Manager du toolkit mettait 1 s au clavier ;
    - `Seabob` : virage 95 → **125°/s** (75 % à l'arrêt, plein dès 6 m/s), adhérence 4 → **7** (ça glisse moins), accélération 15 → **20**, assiette plus vive (5) ; **freiner en tournant** (B2 + stick) fait tourner 1,4 fois plus serré ; caméra un peu plus vive (`souplesse` 6) ;
    - ces valeurs sont **enregistrées dans les scènes** : après un changement des valeurs par défaut dans le code, relancer **Plouf > Construire les scènes de course** (ou régler dans l'Inspector) ;
    - testé : les IA font toujours leurs 3 tours sans être replacées (26 à 32 s par tour sur les deux circuits). Reste à le faire valider manette en main.
  - **Ouvrir le jeu dans Unity** : `Assets/Plouf/Scenes/Course_VolcanPlouf.unity` ou `Course_ToutALEgout.unity` (double-clic dans la fenêtre Project), puis Play. Si une scène manque ou après un export : menu **Plouf > Construire les scènes de course**.
  - **Écran titre** : les adversaires font la course en fond. START (ou B1) ouvre l'écran de sélection ; START J2 l'ouvre avec le 2e joueur (écran partagé haut/bas). Le stick gauche / droite change de circuit (« CIRCUIT : … » sous le titre).
  - **Écran de sélection des persos** (`Scripts/Interface/SelectionPersos.cs`, ajouté le 2026-11-20) :
    - 6 cartes (3 x 2), avec un portrait de chaque perso sur son seabob, pris en direct sur les modèles du jeu à la première ouverture ;
    - un panneau par joueur : grand aperçu 3D animé (avec la gelée, il tourne, rebondit quand on change de perso, fait son ulti quand on valide), nom, capacité et ulti (`TexteCapacite` / `TexteUlti` de chaque capacité) ;
    - **commandes** : stick pour choisir, B1 ou START pour valider (tampon « PRÊT ! »), B2 pour annuler puis revenir au titre ; START J2 pour rejoindre ;
    - un perso validé par l'autre joueur est « PRIS ! » (la carte tremble si on essaie quand même) ; quand tous les joueurs sont prêts, la course part 1,1 s après ;
    - à l'arrivée, START ramène **directement à la sélection** (pratique pour essayer tous les persos) ;
    - **clavier** : J1 ZQSD, F ou X valider, G retour ; J2 flèches, pavé 1 ou 0 valider, pavé 2 retour ;
    - **comment c'est fait** : les aperçus sont filmés dans un « studio » à 600 m au-dessus du niveau, sur la couche 30 (que les caméras de course ne voient pas), dans des textures de rendu. Le contenu, prévu pour 1920x1080, est mis à l'échelle pour tenir dans n'importe quelle fenêtre.
  - **Course** : 3 tours, 6 coureurs. Les joueurs partent à l'arrière de la grille. Les perles comptent pour le score et chargent l'ulti (8 perles = 1 ulti, 4 au maximum par course). **Il n'y a plus de turbo** (demandé le 2026-11-20) : il reste seulement **3 anneaux** qui font accélérer (2 dans la faille dont un tout en haut, 1 dans la remontée) et le cerceau du grand saut ; plus de flèches au sol. Le tremplin propulse dans le cerceau, le geyser pousse vers le haut. Le seabob est repêché automatiquement (hameçon géant) s'il se perd ou reste coincé.
  - **Nom pour le highscore** (2026-11-26) : à chaque arrivée, le **meilleur des joueurs** (J1 ou J2) entre son nom avec la saisie Anatidae (3 lettres, stick + B1, J1 ou J2), même hors du top 10 et même si un nom a déjà été saisi, car ce sont des données à récupérer (`Course.EnvoyerScore`). Pendant la saisie, `Menus` masque le classement et les QR codes, met un fond indigo et un bandeau « Meilleur score : J1 (Poisson-clown), entre ton nom ! » ; tout revient après l'envoi. Au démarrage, `Course` passe le canevas `AnatidaeInterface` au-dessus de nos menus (ordre 20, il était à 0, donc caché) et lui ajoute un `CanvasScaler` 1920x1080 (le panneau du toolkit est en pixels : identique sur la borne, correct dans l'éditeur). **Toolkit modifié** : `Anatidae/Scripts/HighscoreNameInput.cs` lit aussi `P2_Horizontal` et `P2_B1`. Testé en Play mode : saisie affichée, nom envoyé (`{"name":"LRS","score":9617}`), retour aux résultats.
  - **Score** : points de place (1er 6 000 … 6e 1 000), plus 100 par perle, plus un bonus de temps. Il est envoyé au highscore Anatidae (`GameName = "BloubBloubRacing"`, renommé le 2026-11-26 : le dossier du build sur la borne doit s'appeler `public/BloubBloubRacing/`). Le serveur de la borne garde les scores dans `public/BloubBloubRacing/data.json`, **un seul score (le meilleur) par nom**.
  - **Chaque partie part aussi à l'API du site de gestion** (`Scripts/Course/Statistiques.cs` → `web/api/parties.php`) : dès l'arrivée (circuit, tours, joueurs, version, et les 6 coureurs : perso, J1/J2/ordinateur, place, temps, perles, score), puis le nom saisi la complète. Sur la borne, via le proxy Anatidae. Stats et export CSV dans `/admin`. Testé le 2026-11-26 contre un serveur PHP local (partie et nom bien enregistrés).
  - **Réglages modifiables depuis `/admin`** (2026-12-04, `Scripts/Course/Reglages.cs` ← `web/api/reglages.php`) : tours, niveau des adversaires (multiplie le `talent` de chacun via `PiloteIA.Niveau`), vitesse max / turbo, accélération, virage, adhérence, durée du turbo des anneaux, réapparition des perles, poussée du geyser, recharge de la capacité, perles par ulti, ultis par course, message sur l'écran titre (bandeau jaune, `richText` coupé), QR code des avis oui / non (classement recentré sans lui), distance des ombres.
    - Lus au démarrage, puis redemandés au retour au titre s'ils datent de plus d'une minute ; requête de 4 s au plus (via le proxy Anatidae sur la borne), portée par un objet `DontDestroyOnLoad` pour survivre au changement de circuit. Appliqués **hors course** seulement (`Course.AllerAuTitre`, `Course.Lancer`, ou dès réception sur le titre / la sélection).
    - **Version 0** (rien d'enregistré dans l'admin) ou pas de réseau : `Reglages.Appliquer` ne touche à rien, les scènes gardent leurs valeurs. Chaque partie envoie la version des réglages (`reglages` dans `parties.php`, colonne ajoutée toute seule à la base) : les temps ne se comparent qu'à réglages égaux.
    - Les valeurs par défaut et les bornes sont **en double** : `REGLAGES` dans `web/api/lib.php` et `Reglages.Valeurs` / `Borner()` dans Unity. Changer les deux ensemble ; les défauts doivent rester égaux aux valeurs des scènes (vérifié le 2026-12-04 sur les deux circuits). Pour ajouter un réglage : une ligne dans `REGLAGES`, un champ du même nom dans `Valeurs`, une ligne dans `Borner()` et dans `Appliquer()`.
    - À ne pas mettre dans l'admin : les temps calés sur les animations de Blender (pince du crabe, tirs…), recopiés depuis `animer.py`.
    - Testé le 2026-12-04 contre un serveur PHP local : enregistrement dans l'admin (vitesse turbo sous la vitesse max ramenée à la vitesse max), message et 2 tours vus en Play mode, QR code caché à l'arrivée, version envoyée avec la partie ; sans serveur (404), le jeu garde ses valeurs.
  - **Nom du jeu** : écran titre « BLOUB BLOUB RACING » (sous-titre sans « seabob »), `productName` Unity « Bloub Bloub Racing ».
  - **Testé en Play mode** (2026-11-13) : titre, décompte, course complète en pilote automatique (environ 75 s pour 3 tours), écran des résultats et écran partagé. Seule erreur dans la console : le 404 du serveur de highscores, normal hors de la borne.
- **À faire** : réglages de pilotage avec une vraie manette, son, choix du perso plus visuel, passe low-poly (le niveau est trop lourd pour la borne), une course complète sur le build en ligne (QR codes et envoi des parties pas encore vérifiés dans le build), copier le build sur la borne.
- **Pièges** :
  - Un script de bonus a `[RequireComponent(typeof(Collider))]` : il faut ajouter le collider **avant** le script, sinon `AddComponent` renvoie `null`.
  - `unity command script eval` : les longs bouts de C# passent mieux par `--file`. Après une recompilation, attendre `unity status --until-ready` avant la commande suivante.
  - Pour tester sans manette : lancer la course par réflexion (`Course.Lancer`) et passer le joueur en `PiloteIA`. Si le J1 reste en `PiloteJoueur` sans manette, il ne part pas et la course ne finit jamais : pratique pour tester les capacités des autres.
  - **Fichiers à ne pas committer** (modifiés exprès ou par Unity, laissés de côté le 2026-12-04) : `Assets/TextMesh Pro/.../LiberationSans SDF - Fallback.asset` et `Assets/_Recovery/` (scène de secours de Unity). `Perle.mat` en est sorti le 2026-12-18 : il porte maintenant un vrai changement (GPU instancing).
  - **Piloter l'Editor ouvert** (MCP `unity-editor-mcp`) : quand l'utilisateur veut voir le jeu, `editor_focus` puis `editor_playmode_start` dans **son** Unity ouvert, et `editor_set_auto_tick` (sinon, fenêtre pas au premier plan, la boucle de jeu ne tourne pas : `frameCount` reste à 1). `capture_game_view` pour vérifier, `console_get` pour les erreurs. Le rechargement de domaine est actif : les champs `static` (`Reglages.Version`…) repartent de zéro à chaque Play.
  - **Sur le PC de l'utilisateur**, Unity est en `6000.3.23f1` (le projet est en `6000.3.24f1`). L'ouvrir réécrit `ProjectVersion.txt`, la police de secours de TextMesh Pro et un réglage de couverture de code : **ne pas les committer**.
  - **Unity 6.3 et les nouveaux scripts** : des `.cs` créés pendant le tout premier import du projet ont été ignorés par la compilation, même après des recompilations (« type introuvable »). La solution : les déplacer avec `AssetDatabase.MoveAsset`, ce qui les fait voir comme nouveaux.
  - Le FBX animé (sans `bake_space_transform`, avec `bakeAxisConversion` dans Unity) arrive tourné de 180° : `ConstructeurScene` le remet face à la route.
  - **Os que l'animation ne bouge pas** : Unity ne réécrit pas leur pose à chaque image. Un script qui les modifie dans `LateUpdate` empile donc ses changements, et l'os part à l'infini. `Gelee` garde la pose de base de chaque os et repart de là (`LirePoses` / `NoterPoses`).
  - **Durée des clips** : `NommerClips` compare aussi les images de début et de fin. Sinon, une animation rallongée dans Blender restait coupée à l'ancienne durée dans Unity.
  - **Tester un duel** : placer les coureurs avec `Coureur.Preparer(s, decalage)` (sur la piste), pas avec `Seabob.Placer`. Un coureur posé loin de son avancement sur la piste est aussitôt replacé (règle « perdu »).
  - **Recompiler pendant le Play mode** casse la partie en cours (HUD nul, `NullReferenceException` à chaque image) : arrêter le Play mode avant.
  - **Caméras qui filment dans une texture** : `Ambiance` remettait le ciel et le brouillard derrière toutes les caméras du jeu. Elle laisse maintenant tranquilles celles qui ont une `targetTexture` (fond transparent).
  - **Photo dans une texture de rendu** : son contenu n'est pas garanti dans le temps (les portraits se vidaient). On la copie tout de suite dans une `Texture2D` (`ReadPixels`), qui reste.
  - **Brouillard absent du build** (corrigé le 2026-11-27) : le brouillard bleu sous l'eau est allumé par script (`Ambiance.cs`). Avec le tri du brouillard en « Automatique » (Graphics Settings), Unity retire du build les shaders de brouillard que les scènes enregistrées n'utilisent pas : dans le build, plus de teinte sous l'eau, on voit le ciel. `GraphicsSettings` est maintenant en tri **Custom** (Exp2 gardé). Ne pas le remettre en Automatique.
  - **Modèles décalés dans leur coureur** (2026-11-27) : la scène avait été enregistrée avec les modèles des persos déplacés de côté (jusqu'à 11 m) sous `Coureur - X/Pivot`. La caméra vise le centre du coureur, donc le perso apparaissait au bord de l'écran, et les portraits de sélection (photos des mêmes modèles) étaient décentrés. Le modèle doit être à `x = 0` (seuls `y` et `z` viennent de `PLACES`, voir `ConstructeurScene`). Avant un build, comparer la scène avec Git.
  - À la sortie du Play mode, le `MenuManager` du toolkit lance aussi une `EntryPointNotFoundException: BackToMenu` (`OnApplicationQuit`) : c'est normal dans l'éditeur.
  - Dans l'éditeur, au bout de 60 s sans manette, le `MenuManager` du toolkit Anatidae appelle `BackToMenu` (une fonction de la page web de la borne) à chaque image : la console se remplit de `EntryPointNotFoundException`. Ça n'existe pas sur la borne ; pour tester longtemps, désactiver le `MenuManager` le temps du Play mode.

## Mettre le jeu en ligne (build WebGL)

- **Sur la borne** : le build va dans `public/<NomDuJeu>/` de l'interface [anatidae-arcade](https://github.com/XariusExcl/anatidae-arcade), avec `index.html`, `thumbnail.png` (carré conseillé, 1920x1920 au maximum) et `info.json` (nom, description, créateurs, année, genre, joueurs, type de score). Le dossier doit porter **exactement** le nom du jeu dans le code (`NomJeu = "BloubBloubRacing"` dans `Course.cs`), donc `public/BloubBloubRacing/`. Pour tester comme sur la borne : cloner anatidae-arcade, `npm install`, mettre le build dans `public/`, `node server.js`, puis `localhost:3000`. Fait le 2026-11-27 (copie dans `D:\Cours\MMI\S5\anatidae-arcade\public\BloubBloubRacing\`) : la fiche s'affiche (miniature, description, créateurs avec accents), le jeu se lance, les highscores répondent, sans erreur dans la console.
- **Ce que la borne exige, déjà en place** : retour au menu par le bouton blanc maintenu 1,5 s (axe `Coin` = bouton 8 de la manette 1) et au bout de 60 s sans toucher à rien, par le `MenuManager` du préfab `AnatidaeInterface`, présent dans la scène de course. `thumbnail.png` et `info.json` sont posés à côté du build (`builds\BloubBloubRacing\`), avec une copie dans `promo/`. En option : `attract.mp4` (20 s au plus, joué sans son). **Fait le 2026-12-11** : `promo/attract.mp4` (20 s, 1920x1080, 30 i/s, sans piste son, 30 Mo), copié dans `builds\BloubBloubRacing\`. Façon attract de borne de kart : accroche, défilé des coureurs avec leur carte (nom + pouvoir), les 3 circuits vus du ciel, le turbo, avec les onomatopées du jeu (images de `Resources/Onomatopees`) au moment où chaque pouvoir est lancé au tournage, l'écran partagé, carton de fin ; volets en biais jaune/framboise/indigo entre les parties. Pendant le tournage, l'effacement en pointillés des coureurs près de la caméra est coupé (`visibiliteDevant` = 1), sinon le perso filmé devient fantôme. Gameplay filmé dans Unity par `Assets/Plouf/Scripts/Camera/Tournage.cs` (en Play sur l'écran titre : `Tournage.Lancer(dossier, "revele:Poisson-globe:75:u18:f2;orbite:Crabe:60:c12")` ; caméras du jeu `poursuite`, `face`, `bas`, `drone` et caméras en mouvement `revele`, `orbite`, `portrait`, `passage`, `fouet`, `plongee` ; options `x2` ralenti, `f2` flou de mouvement, `c<n>`/`u<n>` capacité/ultime à l'image n ; pendant le tournage, rendu 2880x1620, ombres et halo poussés), puis monté par `outils/attract/monter.py` (découpage, textes, cartes, volets dans `decoupage.py`, planche contact `planche.py`, encodage FFmpeg crf 20). La borne affiche déjà le nom du jeu et la phrase d'accroche en haut à gauche, et coupe la vidéo à 19 s : rien n'est placé en haut à gauche et le carton de fin arrive à 17,8 s. Dans Tout à l'égout, la baignoire filmée à contre-jour sort trop sombre : seuls les plans dans les tuyaux sont gardés.
- **La version en ligne** : `gestion.sae501.lbalocchi.fr/jeu/`, mise à jour le 2026-12-04 (build de la version 0.5.0 : 3 circuits, réglages lus depuis `/admin`, pas de bouton plein écran, QR codes et parties avec le bon circuit ; page en `?v=20261204-2`). Le dernier build est aussi sur le disque dans `D:\Cours\MMI\S5\SAE501\builds\BloubBloubRacing\` (hors Git) : c'est lui qu'il faut copier sur la borne.
- **Le build de la borne est dans Git depuis le 2026-12-17** (demandé par l'utilisateur, alors que les builds étaient jusque-là hors Git) : `builds/BloubBloubRacing/` à la racine du dépôt (environ 59 Mo : `index.html`, `Build/` en Gzip avec décompression de secours, `thumbnail.png` = `promo/miniature_borne.png`, `info.json`). Pour la borne : `git pull`, puis copier ce dossier dans `public/BloubBloubRacing/` d'anatidae-arcade. `attract.mp4` n'y est pas (ignoré par Git, voir plus haut) : le copier à part. Build du 2026-12-17 : version 0.5.0 avec l'aquarium refait, le mode borne et la caméra plus haute de l'équipe ; adresses en `?v=20261217`. Testé dans Chrome sans fenêtre (égout seul, aquarium à deux : mode borne, résolution adaptative, pas d'erreur). **À chaque nouveau build, remplacer ce dossier** (même nom de fichiers) et changer le `?v=`. Le plus gros fichier (`.data.unityweb`, 48 Mo) doit rester sous les 100 Mo de GitHub.
- **Comment on le fait** (2026-11-27) :
  - Build depuis l'éditeur ouvert : `unity command build run --output-path "D:/Cours/MMI/S5/SAE501/builds/BloubBloubRacing" --confirm true`, puis attendre `unity command build status` jusqu'à `completed`. Le nom du dossier donne le nom des fichiers (`Build/BloubBloubRacing.*`).
  - Compression : le projet est en « Disabled ». Pour le build, on passe le temps du build en **Gzip + Decompression Fallback** (`PlayerSettings.WebGL`) : ça se charge partout sans réglage du serveur, sur le VPS comme sur la borne. Ensuite, remettre Disabled et enregistrer, sinon `ProjectSettings.asset` change.
  - **La page** : on ne garde pas l'`index.html` du template Minimal. On reprend la page faite à la main (jeu en 16:9 au centre, écran de chargement aux couleurs du jeu) et on y change seulement le nom des fichiers. **Depuis le 2026-12-17, elle ne doit plus baisser la résolution elle-même** (le bloc `compter` / `echelle` des anciennes pages) : c'est le jeu qui le fait, et les deux se battraient. Repartir de `Assets/WebGLTemplates/PloufEnLigne/index.html`. On ajoute un numéro de version aux adresses (`?v=20261127-2`) pour que les navigateurs ne gardent pas l'ancien build en cache : **le changer à chaque nouveau build**.
  - Mise en ligne par SSH (clé déjà configurée, `sudo` sans mot de passe) : envoyer une archive, l'extraire dans `/var/www/gestion-sae501/jeu.nouveau`, groupe `www-data`, puis remplacer `jeu/`. Les anciennes versions sont gardées sur le serveur : `~/jeu-volcanplouf-2026-11-26` et `~/jeu-0.4.2-2026-12-04` ; sur le disque, `builds\BloubBloubRacing-0.4.2-2026-11-27`.
- **En ligne, c'est normal** : les highscores Anatidae visent `localhost:3000` et échouent (deux erreurs dans la console), sans gêner le jeu. Le `MenuManager` du toolkit renvoie aussi vers `localhost:3000` au bout de 60 s sans manette.
- **Tester dans le navigateur de l'app** : le jeu y tourne beaucoup trop lentement pour jouer une course (pas de carte graphique), on peut seulement vérifier l'écran titre, la sélection et le départ. Pour comparer avec l'éditeur : lancer une course par script (`Course.Demarrer(0, -1)`) et `unity command capture game_view`.
- Le niveau (environ 720 000 triangles) risque de ramer sur un PC sans carte graphique, donc sur la borne.

## Performances sur la borne (2026-12-17)

- **Le problème** : l'équipe a testé Tout à l'égout sur la borne, **5 images/s**. La borne : Intel Core i5-7200U avec la puce Intel HD 620 (pas de carte graphique), 8 Go, Debian 12, **Firefox ESR**, écran 1920x1080 (fiche de `anatidae-arcade/readme.md`).
- **Ce PC sert de banc** : son autre puce, l'Intel UHD (Tiger Lake, 32 unités), est du même genre que la HD 620, en 1,5 à 2 fois plus rapide. Sur elle, dans Chrome sans fenêtre, le même niveau tourne entre 50 et 200 images/s selon la résolution. Un écart de 10 à 40 fois ne s'explique pas par le matériel : **Firefox dessine sans doute le WebGL sans la puce graphique (rendu logiciel « llvmpipe »)**. À vérifier sur la borne : `about:support` dans Firefox, lignes « WebGL 2 Driver Renderer » (ça doit parler d'Intel HD 620 / Mesa Intel, pas de llvmpipe ni de « software »). Ou dans le jeu : B3 du joueur 1 maintenu 1,5 s (ou F3, ou `?perf=1` dans l'adresse) affiche les images/s, la résolution et le nom de la puce graphique vue par le jeu. Si c'est du rendu logiciel, ça se règle sur la borne (pilote Mesa, accélération de Firefox), pas dans le jeu.
- **« Ne pas charger le décor derrière nous »** : Unity le fait déjà, il ne dessine que les morceaux du décor qui sont dans le champ de la caméra (le décor est découpé en carreaux). Sur le banc, **ne plus dessiner du tout le décor** ne fait gagner que 25 à 35 % : l'« occlusion culling » (ne pas dessiner ce qui est caché derrière un mur) ne gagnerait qu'une partie de ça.
- **Le mode « borne »** (`Scripts/Camera/Qualite.cs`, actif d'office dans le navigateur ; `?qualite=haute` dans l'adresse pour tout avoir ; l'éditeur est en « haute », la commande `borne=1` de `Perf` le passe en « borne ») :
  - **résolution** : le jeu dessine 0,67 fois la taille de l'écran (1280x720 sur la borne) et s'adapte en regardant la médiane des images sur 2,5 s : sous 45 images/s il baisse de 0,1 (jusqu'à 0,5), à plus de 57 pendant 5 s il remonte (jusqu'à 0,8). S'il doit redescendre juste après une hausse, il ne retente plus si haut. `?res=0.75` fixe l'échelle. C'est le **premier levier** : sur le banc, l'égout en mode borne prend 8 ms de puce graphique en 1080p, 3,3 ms en 720p, 2 ms en 540p ;
  - décor en shader léger (`Plouf/Decor`, sous-shader LOD 150 : une seule texture, lightmap simple, pas de relief ni de reflets) et image finale sans halo ni antialiasing (`PostRendu.Leger`) ;
  - **particules à 40 %** (`Qualite.Particules`, un peu plus grosses) : gerbes de la scène (réglées au chargement), neige marine, bulles et écume des seabobs, gerbes et éclats d'`Effets` ; le jet du poisson-clown et la colonne du geyser gardent 60 et 50 % (on doit les voir) ;
  - pas d'ombres en temps réel (Volcan et Parc) ;
  - persos : `Animator` en `CullUpdateTransforms` (pas animés hors de l'écran) et `Gelee` coupée hors de l'écran ou à plus de 45 m des caméras de la course (une frappe en cours continue toujours : c'est elle qui touche la cible) ;
  - HUD : ne réécrit le chrono, le tour, les perles, l'échelle de la place et du message que quand ça change.
- **Mesures** (banc, mode borne, ancien build contre nouveau, même moment de la course) :

  | | Processeur en course, avant → après | Tout, en 1280x720, avant → après |
  |---|---|---|
  | Égout, seul | 3,6 → 2,7 ms (particules vivantes 2 076 → 840) | 5,9 → 5,1 ms |
  | Égout, à deux | 5,2 → 4,8 ms (2 200 → 761) | 6,3 → 6,5 ms (plus de persos à l'écran) |
  | Aquarium, seul | 4,5 → 3,8 ms | 6,7 → 5,7 ms |
  | Aquarium, à deux | 5,8 → 5,5 ms | 8,2 → 7,3 ms |

  Ce qui reste le plus cher côté processeur : l'envoi des dessins à WebGL (`FinishFrameRendering`, 1 à 3 ms pour 60 à 250 dessins), le skinning des persos (0,3 à 0,6 ms, fait par le processeur en WebGL), l'interface (0,2 à 0,4 ms).
- **Essayés et abandonnés** :
  - **batching statique** pour WebGL : Unity fusionne les maillages du décor au build et les `MeshCollider` ne peuvent plus les lire (« CollisionMeshData couldn't be created… Combined Mesh ») : il reste coupé ;
  - **un petit canevas par morceau du HUD** (chrono, carte, jauges) : plus de dessins et un peu plus de temps d'interface, rien de gagné.
- **Allègement propre à l'aquarium (2026-12-18)** : le mode borne vaut pour tous les niveaux ; l'aquarium dessinait en plus 40 % de dessins de plus que l'égout. Ramené à 70 dessins par image en moyenne (99 au pire) contre 73 (112) à l'égout : voir « Ombre et allègement du 2026-12-18 (suite) » dans la section de l'aquarium.
- **Outils de mesure** :
  - `Scripts/Camera/Perf.cs` : le compteur à l'écran (plus haut) et des commandes envoyées par la page, `ploufInstance.SendMessage("Perf", "Regler", "...")`, séparées par des `;` : `borne=0/1`, `hdr=0/1`, `scene=N` (0 Volcan, 1 Égout, 2 Aquarium, 3 Parc), `course` (seul, IA), `course2` (à deux), `pause=1/0`, `decor=0`, `eau=0`, `particules=0`, `post=0`, `hud=0`, `rendu=0`, `coureurs=0`, `animateurs=0`, `script:Gelee=0`, `profil=1` puis `zero` puis `etat` (temps de chaque étape de la boucle de Unity, mesuré dans le jeu même, sans build de développement ; `etat` écrit une ligne « PERF » dans la console). Les courses lancées ainsi n'envoient rien au site (adresse des statistiques faussée) ;
  - le banc : Chrome sans fenêtre (puppeteer d'`anatidae-arcade/node_modules`), avec `--use-angle=d3d11 --enable-gpu --ignore-gpu-blocklist --disable-frame-rate-limit --disable-gpu-vsync`, temps de la puce graphique par `EXT_disjoint_timer_query_webgl2`. Dans Chrome, une image qui attend la puce graphique bloque aussi le temps du processeur : pour le processeur seul, mesurer en résolution minuscule (`devicePixelRatio` 0,15). Les mesures en course varient avec l'endroit où sont les persos : comparer deux builds au même moment de la course, pas deux réglages l'un après l'autre.

## Les visuels de promo (`promo/`)

- **`couverture_1080p.png`** (2026-11-26, validée : « Elle me va ») : couverture 1920x1080. Le peloton fonce vers la caméra sous l'eau, le poisson-globe en gros plan à gauche, les 5 autres derrière ; titre en 3D « BLOUB BLOUB » (jaune, côtés orange) et « RACING » (blanc sur pastille rose) accroché à la caméra ; rayons de lumière, bancs de poissons, sillages de bulles, brume. `couverture.blend` est la scène.
- Faite avec **`outils/couverture.py`**, piloté par le MCP Blender :
  1. pour chaque perso, ouvrir son `.blend` (appel à part), puis `poser(nom, clip, t, dossier)` : la pose du jeu (squelette et clips de `animer.py`, ici « Rouler ») est figée dans un maillage rangé dans `<dossier>/<nom>.blend` ;
  2. `read_homefile(use_empty=True)` (appel à part), puis `composer(dossier_poses, sortie, largeur, hauteur, echantillons)`.
  Réglages : `POSES` (clip et instant par perso), `PLACEMENT` (x, y, z, lacet, échelle), `TITRE`. Pour caler, rendre en 960x540 à 16 échantillons.
- Les persos y gardent les **couleurs cuites dans les sommets** (comme dans le jeu), avec un matériau vernis (`materiau_brillant`).
- **`couverture_carree.png`** (2026-11-27) : la même scène en 1920x1920 (`couverture_carree.blend` : focale 36, décalage vertical 0,06, titre agrandi de 25 % et remonté). **`miniature_borne.png`** = cette image avec le bandeau rouge « EN DÉVELOPPEMENT » en coin haut gauche (`outils/bandeau.ps1`), demandé par l'utilisateur ; c'est le `thumbnail.png` de la borne.
- **`affiche_course/`** (2026-12-10) : mise en place d'une affiche d'après une image de référence de l'équipe (`reference.png` : le peloton qui fonce vers nous, le globe en gros plan). **Seulement la caméra et les 6 persos** (demandé par l'utilisateur, qui fait le décor et le compositing lui-même) : `affiche_course.blend`, avec la référence en fond de la vue caméra (50 %). Fait par `outils/affiche_course.py` : `poser(nom)` importe le FBX du jeu (les persos de la page 3D, `Assets/Plouf/Modeles/Coureurs/<perso>.fbx` : à refaire si Titouan les change) et fige la pose « Rouler » dans `poses/` (scooters aux couleurs du jeu ; l'import FBX doit passer par `temp_override` avec une fenêtre, sinon il échoue par le MCP), puis `composer()` charge les poses, place la caméra (`CAMERA`) et `caler()` déplace chaque perso jusqu'à ce que son cadre à l'écran tombe sur son cadre dans la référence (`CIBLES`, en fraction de l'image), avec les orientations de `ORIENTATIONS` (cap, plongée et inclinaison relevés sur la référence : tout le peloton descend vers le bas à gauche en penchant dans le virage). Les positions trouvées sont dans `PLACEMENT` ; refaire `caler()` si on change la caméra.
- **`info.json`** : la fiche du jeu pour la borne (copie de celle posée à côté du build). Créateurs : Mathis LEMARIÉ, Titouan GANGLOFF, Loris BALOCCHI ; score de type `score`, trié en `desc` (plus de points = mieux).
- Le skill **product-shots** est installé, mais sans clé d'API pour son service d'images : l'utilisateur a choisi de faire les visuels **dans Blender** en suivant sa méthode (perso star, place pour le titre, palette). Le skill **brag** (vidéo de lancement) est installé aussi ; FFmpeg manque sur le PC (brag peut l'emprunter avec `uv run --with imageio-ffmpeg`, demander avant).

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
| `niveau_egouts.py` | le circuit Tout à l'égout : tracé relevé sur la photo, canal, tuyaux, cuvette, salle de bain, gameplay et vues (`rapide` et `export` comme pour `niveau_lagon.py`) |
| `niveau_aquarium.py` | le circuit L'aquarium englouti : bassins, tunnels de verre, hall des visiteurs, animaux, gameplay et vues |
| `niveau_parc.py` | le circuit Le grand plongeon : piscine à vagues, rivière, toboggans en U, tour, attractions et baigneurs, gameplay et vues |
| `niveau_lagon.py` | le circuit Volcan Plouf : tracé 3D, relief, eau, piste de sable, volcan, île, décor, coureurs et vues (`rapide` en 3e argument : 960x540, 16 échantillons, pour caler les caméras ; `export` comme vue : FBX et JSON pour Unity) |
| `export_unity.py` | export vers Unity : couleurs cuites dans les sommets, un seul matériau, FBX (utilisé par `animer.py` et `niveau_lagon.py`) |
| `page3d.py` | persos de la page « Personnages 3D » -> FBX du jeu, avec leurs animations (source : `persos/<perso>/*.glb`). Retire à la fin les **faces cachées** (jamais vues de l'extérieur sur une image sur 2 des 4 clips, 150 directions de vue) : −6 à −24 % selon le perso, image identique (vérifié au pixel près le 2026-12-10, sauf des liserés d'un pixel au bord des pupilles). L'allègement plus fort (2 400 à 7 500 triangles par perso) a été essayé et abandonné : yeux en étoile, carapace du crabe en pyramide, corps du globe effondré. ~3 min par perso |
| `animer.py` | persos animés pour le jeu : squelette, pose sur le seabob, animations Rouler / Capacite / Ulti / Touche, FBX et projectiles ; `apercus` en 3e argument pour les images |
| `planche_animations.ps1` | planche des animations d'un perso (`persos/<perso>/animations.png`) |
| `onomatopees.py` | les onomatopées du jeu (une image par compétence et par ulti), rendues dans `Assets/Plouf/Resources/Onomatopees/` (voir « Le juice ») |
| `hud.py` | l'atlas du HUD de course (lettres 3D, places, bulles, perle, têtes des persos), rendu dans `Assets/Plouf/Resources/Hud/` (voir « Le HUD de course ») |
| `couverture.py` | image de couverture (`promo/`) : `poser` fige chaque perso dans sa pose de jeu, `composer` monte et rend la scène (voir « Les visuels de promo ») |
| `bandeau.ps1` | bandeau en diagonale dans le coin haut gauche d'une image (par défaut « EN DÉVELOPPEMENT » en rouge) |
| `planche.ps1` | planche de présentation d'un perso ou du seabob |
| `planche_seabob.ps1` | planche des 6 prises |
| `planche_hud.py` | planche de toutes les pièces du HUD (`hud/planche.png`) : écrans plein et partagé, jauges, places, têtes, mini-cartes des 4 circuits, compteurs, messages, alertes, lettres ; positions et couleurs recopiées de `Hud.cs` (à changer avec lui). Python avec numpy et Pillow : `uv run --no-project --with numpy --with pillow python outils/planche_hud.py` |
| `hud.ps1` | maquette d'écran de jeu (sur les vues de concept des niveaux ; le vrai HUD, c'est `hud.py`) |
| `plan_annote.ps1` | plan annoté du circuit (étiquettes, légende et titre lus dans `plan_etiquettes.json` s'il existe dans le dossier du niveau, sinon ceux du Récif Bonbon) |
| `profil.ps1` | profil d'altitude d'un circuit 3D |

Commandes, depuis `crea/` (PowerShell) :

```powershell
$blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
& $blender -b -P outils\generer.py -- poisson-globe persos     # un perso : .blend, rendu, vues
& $blender -b -P outils\generer.py -- groupe persos            # photo de groupe
& $blender -b -P outils\generer.py -- seabob tous persos       # chaque perso sur son seabob
& $blender -b -P outils\generer.py -- seabob-seul seabob       # le seabob seul
& $blender -b -P outils\niveau.py -- niveaux\recif-bonbon plan,aerienne,course,village
& $blender -b -P outils\niveau_lagon.py -- niveaux\volcan-plouf plan,aerienne,lagon,saut,faille
& $blender -b -P outils\niveau_egouts.py -- niveaux\tout-a-l-egout plan,aerienne,cuvette,chute,egout,tuyau   # 1 min 40
& $blender -b -P outils\niveau_parc.py -- niveaux\grand-plongeon     # les 9 vues du grand plongeon, 1 min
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
- **Blender en français** : sur ce PC, Blender traduit le nom des nouvelles données, donc un nœud créé par script s'appelle « BSDF Guidé… » et pas « Principled BSDF ». `atelier.py` ne le retrouve plus et toutes les couleurs sortent grises. `animer.py` coupe la traduction pendant qu'il tourne (`preferences.view.use_translate_new_dataname`). Les autres scripts appellent `nouvelle_scene()` (réglages d'usine), donc ils ne sont pas touchés.
- **Images par seconde** : les `.blend` de l'équipe sont à 24 images/s ; `animer.py` passe la scène à 30 avant de créer les animations (sinon elles durent 25 % de trop dans Unity).
- **Versions de Blender** : les `.blend` de l'équipe viennent de Blender 5.3, le PC a la 5.2 (« File written by newer Blender binary »). Ça s'ouvre et ça marche pour la pose et la couverture.
- **MCP Blender** : `read_factory_settings` (donc `A.nouvelle_scene()`) réinitialise aussi les préférences et peut couper l'extension MCP ; utiliser `bpy.ops.wm.read_homefile(use_empty=True)`. Chaque appel du MCP repart de zéro côté Python : refaire les `import` (`bpy` compris).
- **Tester le site en local** : `php -d extension=pdo_sqlite -S 127.0.0.1:8090 -t .` depuis `web/` (sans l'extension : « could not find driver »). La `api/config.php` de test doit être en **UTF-8 sans BOM** : `Set-Content` de PowerShell 5.1 en ajoute un, qui sort avant les en-têtes PHP. L'écrire avec `[IO.File]::WriteAllText(..., (New-Object Text.UTF8Encoding $false))`, et la supprimer après le test.
- **Lumières cuites de Unity** (2026-12-11, trouvé sur l'aquarium) : le projet compte l'intensité des lumières **en gamma** (`GraphicsSettings` : `m_LightsUseLinearIntensity: 0`), donc Unity l'élève à la puissance 2,2 (une lampe à 4,2 vaut 24) ; et le pipeline intégré cuit les lampes avec l'atténuation « legacy » 1 / (1 + 25 d² / portée²), très plate : une lampe qui porte loin éclaire presque autant à 30 m qu'à 10 m, et beaucoup de lampes s'additionnent. Les sondes de l'aquarium montaient à 10-20 (l'égout est vers 1). `niveau_aquarium.py` écrit donc `force^(1/2,2)` et des portées courtes. Ne pas changer le réglage du projet : les autres circuits sont réglés comme ça. Pour mesurer : `LightProbes.GetInterpolatedProbe` le long de la piste.
- **Batching statique en WebGL** (2026-12-17) : il casse les `MeshCollider` du décor (maillages fusionnés, illisibles). Laisser `Static Batching` coupé pour WebGL.
- **Lightmap périmée** (2026-12-18) : réexporter un niveau après la cuisson change ses UV de lightmap, et la lightmap ne correspond plus (bandes sombres sur la piste de l'aquarium). Toujours recuire après le dernier export.
- **Murs à une seule face et cuisson** (2026-12-18) : quand un texel voit trop de dos de faces, Unity le jette et le remplit avec ceux d'à côté (carrés de 32 texels, plus sombres). Un mur à une face qu'on voit des deux côtés doit prendre la lumière globale double face (`DecorDouble`).
- **GPU instancing** : le cocher sur le matériau ne suffit pas, Unity ne regroupe que les objets qui ont la même sonde de reflets et la même sonde de lumière (d'où `ReflectionProbeUsage.Off` sur les perles).
- **Collisions de la caméra du Volcan en WebGL** (vu le 2026-12-17, déjà là avant) : `CameraPoursuite.PreparerMurs` ajoute des `MeshCollider` au jeu sur les maillages de `volcan_plouf.fbx`, qui n'est pas en « Read/Write » : dans le build, la console affiche « CollisionMeshData couldn't be created… Rochers #N / Arche » et la caméra ne bute plus sur ces rochers. Ça marche dans l'éditeur (les maillages y sont toujours lisibles). Pas encore corrigé.
- **Git Bash** : il réécrit les arguments qui commencent par `/` en chemins Windows (`/jeu/` devient `C:/Program Files/Git/jeu/`). Mettre `MSYS_NO_PATHCONV=1` ou passer des URL complètes.

## Où on en est / la suite

1. **En attente de l'équipe** :
   - tester les capacités dans Unity et dire ce qu'il faut régler (portées, durées, recharges, force des coups) ;
   - confirmer que le « smack » du blobfish est bien un bisou ;
   - valider les poignées au bout des ailerons du seabob ;
   - valider le niveau Récif Bonbon et son nom ;
   - valider le niveau Volcan Plouf et son nom ;
   - valider le niveau Tout à l'égout et son nom ;
   - valider le niveau L'aquarium englouti (décor refait le 2026-12-04 d'après des photos de vrais aquariums, testé en Play mode le même jour ; refonte graphique le 2026-12-11 : tunnels, rocaille, baleine, matières, lumière cuite) et son nom ;
   - valider le niveau Le grand plongeon (parc aquatique, fait et testé en Play mode le 2026-12-04) et son nom.
2. Le **prototype Unity** de Volcan Plouf tourne et il est **en ligne** sur `gestion.sae501.lbalocchi.fr/jeu/` (voir « Mettre le jeu en ligne ») ; à faire tester par l'équipe. Il reste à :
   - jouer une course entière sur la version en ligne : à l'arrivée, les QR codes doivent s'afficher et la partie doit apparaître dans `/admin/` ;
   - envoyer un vrai avis depuis un téléphone (il doit arriver sur Discord) et se connecter à `/admin/` ;
   - copier `D:\Cours\MMI\S5\SAE501\builds\BloubBloubRacing\` sur la borne, dans `public/BloubBloubRacing/` (`thumbnail.png` et `info.json` y sont déjà, testé dans l'interface de la borne en local), puis vérifier que ça ne rame pas trop ;
   - **la borne tourne à 5 images/s sur l'égout** (2026-12-17) : vérifier dans `about:support` de Firefox que le WebGL passe par la puce Intel et pas par un rendu logiciel, puis refaire un build avec le mode borne (voir « Performances sur la borne ») ;
   - les réglages et la refonte de `/admin` sont **en ligne depuis le 2026-12-04** (commit `1ec29b0`, 6 fichiers envoyés : `api/lib.php`, `parties.php`, `reglages.php`, `.htaccess`, `admin/index.php`, `admin.css`). Sauvegardes sur le serveur : `~/gestion-avant-reglages-2026-12-04.tar.gz` (code d'avant, config comprise) et `~/retours-avant-reglages-2026-12-04.sqlite` (base d'avant), en `600`. le jeu en ligne (`/jeu/`) a le build 0.5.0 qui les lit depuis le 2026-12-04 ; la borne a encore l'ancien build ;
   - **corrigé le 2026-12-04** : le circuit des QR codes et des parties (`Menus.CircuitAvis`) était toujours `volcan-plouf`. Il vient maintenant du JSON de la piste (`volcan_plouf` → `volcan-plouf`, `tout-a-l-egout`, `aquarium-englouti`), et `CIRCUITS` (`web/api/lib.php`, copie dans `web/retours/retours.js`) connaît les 4 circuits. Site envoyé avant le build (sauvegarde `~/site-avant-circuits-2026-12-04.tar.gz`). Les parties et avis d'avant restent rangés sur Volcan Plouf. Pour un nouveau circuit : l'ajouter dans les deux `CIRCUITS` et le mettre en ligne **avant** le build (l'API refuse un circuit qu'elle ne connaît pas) ;
   - sur le serveur, supprimer quand tout marche les sauvegardes `~/config.php.avant-*` ; `index.html.old`, à la racine du site, est public.
3. Faire la **passe low-poly** des 6 persos et du seabob (2 000 à 3 000 triangles, un seul matériau) : ils font encore 8 000 à 11 700 triangles chacun avec leur seabob (faces cachées déjà retirées). Allégés par `Decimate`, ils deviennent inutilisables (essai du 2026-12-10) : il faudrait des modèles plus simples, ou des LOD dans Unity. Les niveaux (480 000 à 720 000 triangles) pèsent bien plus lourd. Le plus simple est de l'ajouter dans `animer.py`, avant la pose du squelette, pour garder les animations.
4. **À côté** : l'API PHP du TD VPS (séance 3) n'a jamais été mise sur le VPS (erreur 404 le 2026-11-06). C'est à relancer si le sujet revient. C'est l'utilisateur qui tape lui-même son mot de passe.
