<?php
// Outils communs de l'API des retours (inclus par retours.php et admin/index.php, jamais appelé directement).
declare(strict_types=1);

const PERSOS = [
    'poisson-globe' => 'Poisson-globe', 'poisson-clown' => 'Poisson-clown', 'pieuvre' => 'Pieuvre',
    'blobfish' => 'Blobfish', 'crabe' => 'Crabe', 'huitre' => 'Huître',
];
// codes envoyés par le jeu (nom du JSON de la piste avec des tirets, Menus.CircuitAvis dans Unity) ; copie dans retours/retours.js
const CIRCUITS = ['volcan-plouf' => 'Volcan Plouf', 'tout-a-l-egout' => "Tout à l'égout", 'aquarium-englouti' => "L'aquarium englouti", 'recif-bonbon' => 'Récif Bonbon', 'grand-plongeon' => 'Le grand plongeon'];
const REJOUER = ['oui' => 'Oui', 'peut-etre' => 'Peut-être', 'non' => 'Non'];
const NOTES = [1 => 'Bof', 2 => 'Moyen', 3 => 'Sympa', 4 => 'Trop bien', 5 => 'Génial'];

function config(): array
{
    static $c = null;
    if ($c === null) {
        $fichier = __DIR__ . '/config.php';
        if (!is_file($fichier)) {
            throw new RuntimeException('config.php manquant (copier config.exemple.php)');
        }
        $c = require $fichier;
    }
    return $c;
}

function base(): PDO
{
    static $pdo = null;
    if ($pdo !== null) {
        return $pdo;
    }
    $chemin = config()['base'];
    $dossier = dirname($chemin);
    if (!is_dir($dossier)) {
        mkdir($dossier, 0750, true);
    }
    $pdo = new PDO('sqlite:' . $chemin, null, null, [
        PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
    ]);
    $pdo->exec('PRAGMA journal_mode = WAL');
    $pdo->exec('CREATE TABLE IF NOT EXISTS retours (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cree_le TEXT NOT NULL,
        note INTEGER NOT NULL CHECK (note BETWEEN 1 AND 5),
        perso_prefere TEXT, rire TEXT, enerve TEXT, rejouer TEXT, pseudo TEXT,
        perso_joue TEXT, circuit TEXT, place INTEGER, temps REAL, joueurs INTEGER
    )');
    $pdo->exec('CREATE TABLE IF NOT EXISTS limites (empreinte TEXT NOT NULL, t INTEGER NOT NULL)');
    $pdo->exec('CREATE INDEX IF NOT EXISTS limites_empreinte ON limites (empreinte, t)');
    // une ligne par partie jouée sur la borne, et le résultat de chacun des 6 coureurs
    $pdo->exec('CREATE TABLE IF NOT EXISTS parties (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cree_le TEXT NOT NULL,
        circuit TEXT NOT NULL, tours INTEGER, joueurs INTEGER NOT NULL CHECK (joueurs IN (1, 2)),
        nom TEXT, nom_joueur INTEGER, meilleur_score INTEGER, version TEXT
    )');
    $pdo->exec('CREATE TABLE IF NOT EXISTS resultats (
        partie_id INTEGER NOT NULL REFERENCES parties (id) ON DELETE CASCADE,
        perso TEXT NOT NULL, joueur INTEGER, place INTEGER NOT NULL, temps REAL, perles INTEGER, score INTEGER
    )');
    $pdo->exec('CREATE INDEX IF NOT EXISTS resultats_partie ON resultats (partie_id)');
    // version des réglages du jeu (table reglages) avec laquelle la partie a été jouée ; 0 = valeurs du build
    $colonnes = array_column($pdo->query('PRAGMA table_info(parties)')->fetchAll(), 'name');
    if (!in_array('reglages', $colonnes, true)) {
        $pdo->exec('ALTER TABLE parties ADD COLUMN reglages INTEGER');
    }
    // réglages du jeu modifiés depuis /admin : une ligne par enregistrement (la dernière est la bonne), pour garder l'historique
    $pdo->exec('CREATE TABLE IF NOT EXISTS reglages (
        version INTEGER PRIMARY KEY AUTOINCREMENT,
        cree_le TEXT NOT NULL,
        valeurs TEXT NOT NULL
    )');
    return $pdo;
}

// ---------------------------------------------------------------------------------------------------------------------
// Réglages du jeu, modifiables depuis /admin et lus par le jeu au démarrage (api/reglages.php -> Reglages.cs dans Unity).
// Les valeurs par défaut sont celles du build : les garder identiques à la classe Reglages.Valeurs côté Unity.
// Les bornes min / max protègent le jeu d'une faute de frappe ; Unity les applique aussi de son côté.
// ---------------------------------------------------------------------------------------------------------------------
const REGLAGES = [
    'tours' => ['groupe' => 'Course', 'nom' => 'Nombre de tours', 'type' => 'int', 'defaut' => 3, 'min' => 1, 'max' => 5],
    'niveau_bots' => ['groupe' => 'Course', 'nom' => 'Niveau des adversaires', 'type' => 'float', 'defaut' => 1.0, 'min' => 0.85, 'max' => 1.1, 'pas' => 0.01,
        'aide' => 'Multiplie le talent de chaque adversaire : 0,9 = plus facile, 1,05 = plus dur.'],

    'vitesse_max' => ['groupe' => 'Pilotage', 'nom' => 'Vitesse max', 'unite' => 'm/s', 'type' => 'float', 'defaut' => 22.0, 'min' => 12, 'max' => 40, 'pas' => 0.5],
    'vitesse_turbo' => ['groupe' => 'Pilotage', 'nom' => 'Vitesse en turbo', 'unite' => 'm/s', 'type' => 'float', 'defaut' => 34.0, 'min' => 18, 'max' => 60, 'pas' => 0.5,
        'aide' => 'Jamais en dessous de la vitesse max.'],
    'acceleration' => ['groupe' => 'Pilotage', 'nom' => 'Accélération', 'unite' => 'm/s²', 'type' => 'float', 'defaut' => 20.0, 'min' => 5, 'max' => 60, 'pas' => 0.5],
    'virage' => ['groupe' => 'Pilotage', 'nom' => 'Vitesse de virage', 'unite' => '°/s', 'type' => 'float', 'defaut' => 125.0, 'min' => 60, 'max' => 250, 'pas' => 1],
    'adherence' => ['groupe' => 'Pilotage', 'nom' => 'Adhérence', 'type' => 'float', 'defaut' => 7.0, 'min' => 2, 'max' => 20, 'pas' => 0.5,
        'aide' => 'Plus bas = ça glisse dans les virages.'],

    'duree_turbo_anneau' => ['groupe' => 'Bonus', 'nom' => 'Durée du turbo des anneaux', 'unite' => 's', 'type' => 'float', 'defaut' => 1.4, 'min' => 0.5, 'max' => 4, 'pas' => 0.1],
    'retour_perles' => ['groupe' => 'Bonus', 'nom' => 'Réapparition des perles', 'unite' => 's', 'type' => 'float', 'defaut' => 8.0, 'min' => 2, 'max' => 30, 'pas' => 0.5],
    'poussee_geyser' => ['groupe' => 'Bonus', 'nom' => 'Poussée du geyser', 'type' => 'float', 'defaut' => 30.0, 'min' => 10, 'max' => 60, 'pas' => 1,
        'aide' => 'Volcan Plouf.'],

    'recharge_capacite' => ['groupe' => 'Capacités', 'nom' => 'Recharge de la capacité', 'unite' => 's', 'type' => 'float', 'defaut' => 15.0, 'min' => 5, 'max' => 40, 'pas' => 0.5,
        'aide' => 'Aussi le temps d\'attente après le départ.'],
    'perles_par_ulti' => ['groupe' => 'Capacités', 'nom' => 'Perles pour une ulti', 'type' => 'int', 'defaut' => 8, 'min' => 2, 'max' => 30],
    'ultis_max' => ['groupe' => 'Capacités', 'nom' => 'Ultis par course', 'type' => 'int', 'defaut' => 4, 'min' => 0, 'max' => 10,
        'aide' => '0 = pas d\'ulti.'],

    'message_titre' => ['groupe' => 'Écrans', 'nom' => 'Message sur l\'écran titre', 'type' => 'texte', 'defaut' => '', 'max' => 80,
        'aide' => 'Par exemple « Tournoi vendredi à 14 h ! ». Vide = pas de message.'],
    'qr_avis' => ['groupe' => 'Écrans', 'nom' => 'QR code des avis à l\'arrivée', 'type' => 'bool', 'defaut' => true],

    'distance_ombres' => ['groupe' => 'Performance', 'nom' => 'Distance des ombres', 'unite' => 'm', 'type' => 'float', 'defaut' => 35.0, 'min' => 0, 'max' => 80, 'pas' => 1,
        'aide' => '0 = pas d\'ombres (plus fluide si la borne rame).'],
];

/** Valeurs par défaut (celles du build). */
function reglages_defaut(): array
{
    return array_map(fn ($r) => $r['defaut'], REGLAGES);
}

/**
 * Nettoie des valeurs reçues : type, bornes, longueur. Une clé absente ou illisible prend la valeur par défaut.
 * $corriges reçoit le nom des réglages ramenés dans leurs limites.
 */
function reglages_nettoyer(array $brut, ?array &$corriges = null): array
{
    $corriges = [];
    $v = [];
    foreach (REGLAGES as $cle => $r) {
        $x = $brut[$cle] ?? null;
        switch ($r['type']) {
            case 'bool':
                $v[$cle] = is_bool($x) ? $x : in_array($x, [1, '1', 'on', 'true'], true);
                break;
            case 'texte':
                $t = texte(is_string($x) ? str_replace(["\r", "\n"], ' ', $x) : null, $r['max']) ?? '';
                $v[$cle] = $t;
                break;
            default:
                if (is_string($x)) {
                    $x = str_replace(',', '.', trim($x));
                }
                if (!is_numeric($x)) {
                    $v[$cle] = $r['defaut'];
                    if ($x !== null && $x !== '') {
                        $corriges[] = $r['nom'];
                    }
                    break;
                }
                $n = $r['type'] === 'int' ? (int) round((float) $x) : round((float) $x, 3);
                $borne = max($r['min'], min($r['max'], $n));
                if ($borne != $n) {
                    $corriges[] = $r['nom'];
                }
                $v[$cle] = $r['type'] === 'int' ? (int) $borne : (float) $borne;
        }
    }
    if ($v['vitesse_turbo'] < $v['vitesse_max']) {
        $v['vitesse_turbo'] = $v['vitesse_max'];
        $corriges[] = REGLAGES['vitesse_turbo']['nom'];
    }
    return $v;
}

/** Les réglages en vigueur : ['version' => 0 si jamais enregistrés, 'cree_le' => …, 'valeurs' => […]]. */
function reglages_actuels(): array
{
    $ligne = base()->query('SELECT version, cree_le, valeurs FROM reglages ORDER BY version DESC LIMIT 1')->fetch();
    if (!$ligne) {
        return ['version' => 0, 'cree_le' => null, 'valeurs' => reglages_defaut()];
    }
    $valeurs = json_decode($ligne['valeurs'], true);
    return [
        'version' => (int) $ligne['version'],
        'cree_le' => $ligne['cree_le'],
        // repasse par le nettoyage : un réglage ajouté depuis prend sa valeur par défaut
        'valeurs' => reglages_nettoyer(is_array($valeurs) ? $valeurs : []),
    ];
}

/** Enregistre une nouvelle version des réglages ; renvoie son numéro. */
function reglages_enregistrer(array $valeurs): int
{
    $pdo = base();
    $pdo->prepare('INSERT INTO reglages (cree_le, valeurs) VALUES (?, ?)')
        ->execute([gmdate('c'), json_encode($valeurs, JSON_UNESCAPED_UNICODE | JSON_PRESERVE_ZERO_FRACTION)]);
    return (int) $pdo->lastInsertId();
}

/** Empreinte anonyme de l'appareil pour un type d'envoi (on ne stocke jamais l'adresse IP elle-même). */
function empreinte(string $type = 'avis'): string
{
    $ip = $_SERVER['REMOTE_ADDR'] ?? '0.0.0.0';
    return hash('sha256', config()['sel'] . '|' . $type . '|' . $ip);
}

/** true si l'appareil a déjà fait trop d'envois de ce type sur la fenêtre (en s) ; sinon note cet envoi. */
function trop_d_envois(string $type = 'avis', ?int $max = null, ?int $fenetre = null): bool
{
    $c = config();
    $max ??= $c['limite_avis'];
    $fenetre ??= $c['limite_fenetre'];
    $maintenant = time();
    $pdo = base();
    $e = empreinte($type);
    $pdo->prepare('DELETE FROM limites WHERE empreinte = ? AND t < ?')->execute([$e, $maintenant - $fenetre]);
    $q = $pdo->prepare('SELECT COUNT(*) FROM limites WHERE empreinte = ?');
    $q->execute([$e]);
    if ((int) $q->fetchColumn() >= $max) {
        return true;
    }
    $pdo->prepare('INSERT INTO limites (empreinte, t) VALUES (?, ?)')->execute([$e, $maintenant]);
    return false;
}

/** Texte libre : sans caractères de contrôle, espaces resserrés, longueur bornée. */
function texte(?string $v, int $max): ?string
{
    if ($v === null) {
        return null;
    }
    if (!mb_check_encoding($v, 'UTF-8')) {
        $v = mb_convert_encoding($v, 'UTF-8', 'UTF-8');  // remplace les octets invalides au lieu de tout perdre
    }
    $v = preg_replace('/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/u', '', $v) ?? '';
    $v = trim(preg_replace('/[ \t]+/u', ' ', $v) ?? '');
    if ($v === '') {
        return null;
    }
    return mb_substr($v, 0, $max);
}

function choix(?string $v, array $permis): ?string
{
    return ($v !== null && array_key_exists($v, $permis)) ? $v : null;
}

/** Prévient le salon Discord (best effort : un échec n'empêche pas d'enregistrer l'avis). */
function prevenir_discord(array $r, int $id): void
{
    $url = config()['webhook_discord'] ?? '';
    // discord.com, ou les liens copiés depuis Discord PTB / Canary (ptb.discord.com, canary.discord.com)
    if (!preg_match('#^https://(?:(?:ptb|canary)\.)?discord(?:app)?\.com/api/webhooks/\d+/[\w-]+$#', $url)) {
        return;
    }
    $couleurs = [1 => 0xC5FAFE, 2 => 0x0FCFFE, 3 => 0xFF9400, 4 => 0xFF6F91, 5 => 0xFFE500];
    $champs = [];
    $ajoute = function (string $nom, ?string $valeur, bool $court = true) use (&$champs) {
        if ($valeur !== null && $valeur !== '') {
            $champs[] = ['name' => $nom, 'value' => mb_substr($valeur, 0, 1000), 'inline' => $court];
        }
    };
    $ajoute('Note', str_repeat('★', $r['note']) . str_repeat('☆', 5 - $r['note']) . ' · ' . NOTES[$r['note']]);
    $ajoute('Perso préféré', $r['perso_prefere'] ? PERSOS[$r['perso_prefere']] : null);
    $ajoute('Rejouerait', $r['rejouer'] ? REJOUER[$r['rejouer']] : null);
    $partie = array_filter([
        $r['place'] ? ($r['place'] === 1 ? '1er' : $r['place'] . 'e') : null,
        $r['perso_joue'] ? 'avec ' . PERSOS[$r['perso_joue']] : null,
        $r['circuit'] ? 'sur ' . CIRCUITS[$r['circuit']] : null,
        $r['temps'] ? sprintf('en %d:%02d', intdiv((int) $r['temps'], 60), (int) $r['temps'] % 60) : null,
        $r['joueurs'] ? ($r['joueurs'] === 2 ? 'à 2' : 'en solo') : null,
    ]);
    $ajoute('Partie jouée', $partie ? implode(' ', $partie) : null, false);
    $ajoute('Ce qui l\'a fait rire', $r['rire'], false);
    $ajoute('Ce qui l\'a énervé', $r['enerve'], false);

    $message = [
        'username' => 'Bloub Bloub Racing',
        'allowed_mentions' => ['parse' => []],  // aucun @everyone / @rôle possible depuis le formulaire
        'embeds' => [[
            'title' => 'Nouvel avis #' . $id . ($r['pseudo'] ? ' de ' . $r['pseudo'] : ''),
            'url' => rtrim(config()['site'], '/') . '/admin/',
            'color' => $couleurs[$r['note']],
            'fields' => $champs,
            'timestamp' => gmdate('c'),
        ]],
    ];
    $ch = curl_init($url);
    curl_setopt_array($ch, [
        CURLOPT_POST => true,
        CURLOPT_HTTPHEADER => ['Content-Type: application/json'],
        CURLOPT_POSTFIELDS => json_encode($message, JSON_UNESCAPED_UNICODE),
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT => 4,
    ]);
    curl_exec($ch);
    curl_close($ch);
}

function repondre(int $code, array $donnees): never
{
    http_response_code($code);
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-store');
    echo json_encode($donnees, JSON_UNESCAPED_UNICODE);
    exit;
}
