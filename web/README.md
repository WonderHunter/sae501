# Site de gestion · Bloub Bloub Racing

Servi sur `https://gestion.sae501.lbalocchi.fr` (serveur Apache, Debian, 45.155.170.66).

| Chemin | Rôle |
|---|---|
| `index.html` | la page d'attente actuelle (copie de ce qui est en ligne) |
| `retours/` | formulaire d'avis des joueurs (on y arrive par le QR code de la borne) |
| `api/retours.php` | reçoit un avis, l'enregistre (SQLite) et prévient Discord |
| `api/parties.php` | reçoit le résultat de chaque partie jouée sur la borne (envoyé par le jeu) |
| `api/lib.php` | outils communs (pas appelable depuis le web, voir `api/.htaccess`) |
| `api/config.exemple.php` | modèle de config ; la vraie `config.php` reste sur le serveur, jamais dans Git |
| `admin/` | tableau de bord : parties (persos choisis, victoires, temps, meilleurs scores) et avis, exports CSV (mot de passe) |
| `assets/` | couverture et portraits des persos (WebP) |

## Le QR code de la borne

Adresse de base : `https://gestion.sae501.lbalocchi.fr/retours/`

Le jeu peut y ajouter la partie jouée ; le formulaire l'affiche et présélectionne le perso :

```
/retours/?perso=crabe&circuit=volcan-plouf&place=2&temps=74.3&joueurs=1
```

| Paramètre | Valeurs |
|---|---|
| `perso` | `poisson-globe`, `poisson-clown`, `pieuvre`, `blobfish`, `crabe`, `huitre` |
| `circuit` | `volcan-plouf`, `recif-bonbon` |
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
   scp -r retours api admin assets <utilisateur>@45.155.170.66:<dossier-du-site>/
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

## Tester en local

```bash
cd web
cp api/config.exemple.php api/config.php   # mettre 'base' dans un dossier local, un admin_hash et un sel
php -d extension=pdo_sqlite -S 127.0.0.1:8090 -t .
```
Puis `http://127.0.0.1:8090/retours/`. (Le serveur intégré de PHP ignore les `.htaccess`.)
