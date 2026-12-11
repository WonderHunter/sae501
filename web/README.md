# Site de gestion · Bloub Bloub Racing

Servi sur `https://gestion.sae501.lbalocchi.fr` (serveur Apache, Debian, 45.155.170.66).

| Chemin | Rôle |
|---|---|
| `index.html` | le site de promo du jeu (une page, depuis le 2026-12-11 ; remplace la page d'attente, pas encore en ligne) : persos, circuits, commandes, classement en direct, où jouer. Contrastes WCAG AA vérifiés, HTML et CSS validés par le W3C |
| `retours/` | formulaire d'avis des joueurs (on y arrive par le QR code de la borne, donc surtout sur téléphone). Même DA que la page d'accueil depuis le 2026-12-11 (fond indigo, Fredoka et Nunito, portraits de `assets/promo/`), contrastes WCAG AA vérifiés |
| `api/retours.php` | reçoit un avis, l'enregistre (SQLite) et prévient Discord |
| `api/parties.php` | reçoit le résultat de chaque partie jouée sur la borne (envoyé par le jeu) |
| `api/classement.php` | les 5 meilleurs scores (nom de 3 lettres et score), lus par la page d'accueil (lecture seule, publique, cache 60 s) |
| `api/reglages.php` | donne au jeu les réglages modifiés dans `/admin` (lecture seule, publique) |
| `api/lib.php` | outils communs (pas appelable depuis le web, voir `api/.htaccess`) |
| `api/config.exemple.php` | modèle de config ; la vraie `config.php` reste sur le serveur, jamais dans Git |
| `admin/` | tableau de bord (mot de passe), style petit SaaS : barre latérale avec 4 vues (`?vue=apercu`, `parties`, `avis`, `reglages`), exports CSV. `admin.css` ne dépend plus de `retours.css` (le formulaire des joueurs garde le style du jeu) |
| `assets/` | couverture et portraits des persos (WebP) ; `assets/promo/` : images de la page d'accueil (rendus Blender des persos actuels, captures Unity du 2026-12-11) |

## Le QR code de la borne

Adresse de base : `https://gestion.sae501.lbalocchi.fr/retours/`

Le jeu peut y ajouter la partie jouée ; le formulaire l'affiche et présélectionne le perso :

```
/retours/?perso=crabe&circuit=volcan-plouf&place=2&temps=74.3&joueurs=1
```

| Paramètre | Valeurs |
|---|---|
| `perso` | `poisson-globe`, `poisson-clown`, `pieuvre`, `blobfish`, `crabe`, `huitre` |
| `circuit` | `volcan-plouf`, `recif-bonbon`, `tout-a-l-egout`, `aquarium-englouti`, `grand-plongeon` |
| `place` | 1 à 6 |
| `temps` | secondes (ex. `74.3`) |
| `joueurs` | 1 ou 2 |

Le jeu (écran des résultats, `Menus.LienAvis` dans Unity) utilise les noms courts pour garder un petit QR code : `p` (perso), `c` (circuit), `r` (place), `t` (temps), `j` (joueurs). Les deux formes marchent.

Toute autre valeur est ignorée (dans la page et dans l'API).

## Ce que fait l'API

- `POST /api/retours.php` (formulaire classique ou `fetch`) ; réponse JSON `{ ok, message }` si `Accept: application/json`, sinon redirection vers `/retours/?merci=1`.
- Codes : `201` enregistré, `422` note manquante, `429` trop d'avis (3 par appareil en 10 min par défaut), `405` mauvaise méthode, `500` erreur serveur.
- Anti-spam : champ piège invisible (un robot qui le remplit reçoit « merci » sans rien enregistrer) et limite par appareil. L'adresse IP n'est jamais stockée : seulement une empreinte salée.
- Discord : un message par avis (note, perso, rejouerait, partie jouée, textes), sans mention possible (`@everyone` désactivé). Si Discord ne répond pas, l'avis est quand même enregistré.
- Données gardées : note, perso préféré, les 2 textes, « rejouerait », pseudo facultatif, la partie jouée, la date. Pas d'e-mail, pas de compte.

## Les parties envoyées par le jeu (`api/parties.php`)

À chaque arrivée, le jeu (`Statistiques.cs` dans Unity) envoie la partie **dès la fin de la course** : circuit, nombre de tours, 1 ou 2 joueurs, version du jeu, et pour chacun des 6 coureurs le perso, qui le pilotait (J1, J2 ou l'ordinateur), la place, le temps, les perles et le score. Si le meilleur joueur entre ensuite son nom (saisie Anatidae), un second envoi l'ajoute à la partie. On envoie tout de suite parce que la borne revient au menu au bout de 60 s si personne ne touche à rien.

- JSON en `POST` (format détaillé en tête de `parties.php`) ; clé partagée `cle_jeu` (même valeur que `Statistiques.Cle` dans Unity), qui écarte les envois au hasard mais reste lisible dans le build.
- Sur la borne, la requête passe par le proxy du serveur Anatidae (`http://localhost:3000/proxy`), ailleurs elle arrive directement (en-têtes CORS).
- Au plus 1 partie toutes les 15 s par appareil ; un nom ne peut être ajouté qu'une fois, dans les 10 minutes.
- Tables `parties` et `resultats` dans la même base SQLite ; export « Parties en CSV » (une ligne par coureur) dans `/admin`.
- Ça ne remplace pas le highscore Anatidae : celui-ci reste sur la borne (`public/BloubBloubRacing/data.json`, meilleur score par nom), pour le classement affiché sur la borne.

## Le tableau de bord (`/admin`)

Refait le 2026-12-04 en style petit SaaS : fond neutre, police Plus Jakarta Sans, une seule couleur d'accent (le violet du jeu, foncé à `#7A3FE0` pour rester lisible sur blanc), icônes SVG en ligne (tracés Lucide).

- **Vue d'ensemble** : 6 chiffres clés (parties, à deux, meilleur score moyen, avis, note moyenne, rejoueraient), persos les plus joués, état des réglages (ceux qui s'écartent du défaut), 3 derniers avis.
- **Parties** : chiffres, tableau des persos en course, meilleurs scores (noms saisis), 30 dernières parties (persos des joueurs et leur place, nom, score, version des réglages), export CSV.
- **Avis** : chiffres, persos préférés, les 200 derniers avis, export CSV. Chaque avis a une **corbeille** (aussi dans la vue d'ensemble) qui le supprime **définitivement** de la base, après confirmation (ajouté le 2026-12-04, pour les avis insultants ou de test). Le message déjà envoyé sur Discord, lui, reste : le supprimer à la main dans le salon.
- **Réglages du jeu** : un réglage par ligne (le libellé et ses limites à gauche, le champ à droite), « modifié » quand il s'écarte du défaut, interrupteur pour le QR code, barre « Enregistrer » collée en bas.
- Sur mobile (moins de 820 px), la barre latérale passe en haut et les onglets défilent.

## Les réglages du jeu (`api/reglages.php`)

Dans `/admin`, la section « Réglages du jeu » change des valeurs du jeu sans refaire de build : nombre de tours, niveau des adversaires, vitesses et maniabilité, bonus, capacités, message sur l'écran titre, QR code des avis, distance des ombres (performance).

- Chaque enregistrement crée une **nouvelle version** (table `reglages`, la dernière ligne est la bonne ; les anciennes restent pour l'historique). « Valeurs par défaut » enregistre une version avec les valeurs du build.
- Les valeurs sont ramenées dans leurs limites (`REGLAGES` dans `api/lib.php`) ; l'admin dit lesquelles ont été corrigées. La vitesse en turbo ne descend jamais sous la vitesse max.
- `GET /api/reglages.php` → `{ ok, version, modifie_le, valeurs: { tours: 3, … } }`. Version 0 : rien n'a été enregistré, le jeu garde ses propres valeurs.
- Le jeu (`Reglages.cs`) les lit **au démarrage** (sur la borne : à chaque lancement depuis le menu) et les applique entre deux courses. Sans réponse en 4 s, il joue avec les valeurs de son build.
- Chaque partie envoyée garde la version des réglages (colonne `reglages`, aussi dans l'export CSV des parties).
- Les valeurs par défaut existent aussi dans Unity (`Reglages.Valeurs`) : les changer des deux côtés.

## Déployer (c'est toi qui te connectes au serveur)

1. **PHP sur le serveur** (une seule fois) :
   ```bash
   sudo apt install php libapache2-mod-php php-sqlite3 php-mbstring php-curl
   sudo systemctl reload apache2
   ```
   Le site doit autoriser les `.htaccess` (`AllowOverride All` dans son vhost), sinon recopier la règle de `api/.htaccess` dans le vhost.

2. **Dossier des données**, hors du dossier public :
   ```bash
   sudo mkdir -p /var/www/bloub-donnees
   sudo chown www-data:www-data /var/www/bloub-donnees
   sudo chmod 750 /var/www/bloub-donnees
   ```

3. **Envoyer les fichiers** (remplacer `<dossier-du-site>` par le dossier servi pour `gestion.sae501.lbalocchi.fr`) :
   ```bash
   scp -r index.html retours api admin assets <utilisateur>@45.155.170.66:<dossier-du-site>/
   ```

4. **La config**, sur le serveur :
   ```bash
   cd <dossier-du-site>/api
   cp config.exemple.php config.php
   php -r "echo password_hash('MOT-DE-PASSE-ADMIN', PASSWORD_DEFAULT), PHP_EOL;"   # -> admin_hash
   php -r "echo bin2hex(random_bytes(24)), PHP_EOL;"                                # -> sel
   nano config.php
   sudo chown root:www-data config.php && sudo chmod 640 config.php
   ```
   Le webhook Discord : dans Discord, Paramètres du salon > Intégrations > Webhooks > Nouveau webhook > Copier l'URL, puis la coller dans `webhook_discord`.

5. **Tester** : ouvrir `/retours/`, envoyer un avis, vérifier le message Discord et la page `/admin/`.

## Le serveur actuel (installé le 2026-11-26)

- `mmi24b02.mmi-troyes.fr`, site dans `/var/www/gestion-sae501`, servi par Apache avec **PHP 8.3 en FPM** (`php8.3-fpm`, utilisateur `www-data`).
- Extension SQLite : `php8.3-sqlite3` (sans elle : « could not find driver »).
- Base : `/var/www/bloub-donnees/retours.sqlite`, dossier à `www-data:www-data` en `750` (sans lui : « mkdir(): Permission denied »).
- `api/config.php` en `640`, groupe `www-data` : lisible par PHP, pas par les autres comptes du serveur.
- `.user.ini` (dans ce dossier, à déployer avec le reste) coupe l'affichage des erreurs PHP au public. PHP-FPM le relit au bout de 5 minutes au plus.
- Journal d'erreurs : `/var/log/apache2/gestion-sae501_error.log`.
- `config.php` remplie le 2026-11-27 (webhook, empreinte admin, sel généré sur le serveur). Les webhooks copiés depuis Discord PTB ou Canary (`ptb.discord.com`, `canary.discord.com`) sont acceptés.
- Le jeu en WebGL est dans `/jeu/` (voir « Mettre le jeu en ligne » dans `crea/CLAUDE.md`).
- **2026-12-04** : réglages du jeu et nouvel `/admin` déployés (`api/lib.php`, `parties.php`, `reglages.php`, `.htaccess`, `admin/`). Avant d'envoyer, comparer les fichiers du serveur avec Git (`sha1sum`) pour ne pas écraser une retouche faite sur place. Sauvegardes : `~/gestion-avant-reglages-2026-12-04.tar.gz` et `~/retours-avant-reglages-2026-12-04.sqlite`.
- **2026-12-11** : site de promo (page d'accueil), `api/classement.php`, `grand-plongeon` dans `CIRCUITS` et nouveau formulaire d'avis déployés (commit `e63de54`, envoyé par `git archive HEAD:web`, sans `README.md`). Aucune retouche sur place trouvée avant l'envoi. Sauvegardes : `~/gestion-avant-promo-2026-12-11.tar.gz` et `~/retours-avant-promo-2026-12-11.sqlite` (en `600`).
- Le PHP en ligne de commande du serveur n'a **pas** le pilote SQLite (seul PHP-FPM l'a) : pour lire la base à la main, passer par une page PHP ou installer `sqlite3`.
- **Changer le mot de passe de `/admin`** : sur le serveur, `read -rs MDP && printf '%s' "$MDP" | php -r 'echo password_hash(stream_get_contents(STDIN), PASSWORD_DEFAULT), PHP_EOL;'; unset MDP`, puis coller l'empreinte dans `admin_hash` de `api/config.php` (`sudo nano`, entre apostrophes simples à cause des `$`), après une copie de sauvegarde. Actif tout de suite.

## Tester en local

```bash
cd web
cp api/config.exemple.php api/config.php   # mettre 'base' dans un dossier local, un admin_hash et un sel
php -d extension=pdo_sqlite -S 127.0.0.1:8090 -t .
```
Puis `http://127.0.0.1:8090/retours/`. (Le serveur intégré de PHP ignore les `.htaccess`.)

Sous Windows : écrire `config.php` en UTF-8 **sans BOM** (`Set-Content` de PowerShell 5.1 en met un, qui part avant les en-têtes et casse les réponses JSON), et ne pas oublier `-d extension=pdo_sqlite`. Supprimer la `config.php` de test ensuite.
