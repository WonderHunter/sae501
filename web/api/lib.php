<?php
// Outils communs de l'API des retours (inclus par retours.php et admin/index.php, jamais appelé directement).
declare(strict_types=1);

const PERSOS = [
    'poisson-globe' => 'Poisson-globe', 'poisson-clown' => 'Poisson-clown', 'pieuvre' => 'Pieuvre',
    'blobfish' => 'Blobfish', 'crabe' => 'Crabe', 'huitre' => 'Huître',
];
const CIRCUITS = ['volcan-plouf' => 'Volcan Plouf', 'recif-bonbon' => 'Récif Bonbon'];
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
    return $pdo;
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
