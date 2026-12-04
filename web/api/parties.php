<?php
// POST /api/parties.php : le jeu envoie le résultat de chaque partie jouée sur la borne (JSON).
//
// Corps : {
//   "cle": "…",                 clé partagée avec le jeu (config 'cle_jeu'), pour écarter les envois au hasard
//   "version": "2026-11-26",    version du jeu (facultatif)
//   "reglages": 3,              version des réglages de /admin avec laquelle la partie a été jouée (0 = ceux du build)
//   "circuit": "volcan-plouf", "tours": 3, "joueurs": 1 | 2,
//   "nom": "LRS" | null,        nom saisi pour le highscore Anatidae (3 caractères), par le meilleur joueur
//   "nom_joueur": 0 | 1 | null, qui l'a saisi (0 = J1, 1 = J2)
//   "meilleur_score": 9617,
//   "coureurs": [ { "perso": "crabe", "joueur": 0 | 1 | -1, "place": 1..6, "temps": 28.3 | null, "perles": 9, "score": 9617 | null }, … ]
// }
// Réponse : { ok, id } (201), ou { ok: false, message } (400, 403, 405, 429, 500).
// Second envoi, quand le nom est saisi après l'arrivée : { "cle": "…", "id": 12, "nom": "LRS", "nom_joueur": 0 } (200).
// (Le jeu envoie la partie dès l'arrivée : si personne ne tape de nom, la borne revient au menu au bout de 60 s.)
// Sur la borne, la requête passe par le proxy du serveur Anatidae (http://localhost:3000/proxy) ; ailleurs elle arrive
// directement, d'où les en-têtes CORS.
declare(strict_types=1);
require __DIR__ . '/lib.php';

header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: POST, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type');
if (($_SERVER['REQUEST_METHOD'] ?? '') === 'OPTIONS') {
    http_response_code(204);
    exit;
}
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    header('Allow: POST, OPTIONS');
    repondre(405, ['ok' => false, 'message' => 'Méthode non autorisée.']);
}

try {
    $brut = file_get_contents('php://input', false, null, 0, 20000);
    $d = json_decode((string) $brut, true);
    if (!is_array($d)) {
        repondre(400, ['ok' => false, 'message' => 'JSON invalide.']);
    }
    $cle = (string) (config()['cle_jeu'] ?? '');
    if ($cle !== '' && !hash_equals($cle, (string) ($d['cle'] ?? ''))) {
        repondre(403, ['ok' => false, 'message' => 'Clé invalide.']);
    }

    // second envoi : le nom saisi après l'arrivée, pour une partie envoyée il y a moins de 10 minutes et encore sans nom
    if (isset($d['id']) && !isset($d['coureurs'])) {
        if (trop_d_envois('nom', 4, 60)) {
            repondre(429, ['ok' => false, 'message' => 'Trop d\'envois.']);
        }
        $nom = is_string($d['nom'] ?? null) ? mb_strtoupper(trim($d['nom'])) : '';
        if (!preg_match('/^[A-Z0-9♥_ ]{1,3}$/u', $nom) || !is_int($d['id'])) {
            repondre(400, ['ok' => false, 'message' => 'Nom invalide.']);
        }
        $nom_joueur = isset($d['nom_joueur']) && in_array($d['nom_joueur'], [0, 1], true) ? $d['nom_joueur'] : null;
        $q = base()->prepare('UPDATE parties SET nom = ?, nom_joueur = ? WHERE id = ? AND nom IS NULL AND cree_le >= ?');
        $q->execute([$nom, $nom_joueur, $d['id'], gmdate('c', time() - 600)]);
        repondre($q->rowCount() ? 200 : 404, ['ok' => $q->rowCount() > 0, 'id' => $d['id']]);
    }
    // une course dure au moins une trentaine de secondes : 1 partie toutes les 15 s par appareil, c'est large
    if (trop_d_envois('partie', 1, 15)) {
        repondre(429, ['ok' => false, 'message' => 'Trop de parties envoyées.']);
    }

    $entier = fn ($v, int $min, int $max) => (is_int($v) || (is_string($v) && ctype_digit($v))) && (int) $v >= $min && (int) $v <= $max ? (int) $v : null;
    $reel = fn ($v, float $min, float $max) => is_numeric($v) && (float) $v > $min && (float) $v <= $max ? round((float) $v, 2) : null;

    $circuit = choix(is_string($d['circuit'] ?? null) ? $d['circuit'] : null, CIRCUITS);
    $joueurs = $entier($d['joueurs'] ?? null, 1, 2);
    $coureurs = is_array($d['coureurs'] ?? null) ? array_slice($d['coureurs'], 0, 6) : [];
    if ($circuit === null || $joueurs === null || count($coureurs) < 2) {
        repondre(400, ['ok' => false, 'message' => 'Partie incomplète (circuit, joueurs, coureurs).']);
    }

    $lignes = [];
    $places = [];
    foreach ($coureurs as $c) {
        if (!is_array($c)) {
            continue;
        }
        $perso = choix(is_string($c['perso'] ?? null) ? $c['perso'] : null, PERSOS);
        $place = $entier($c['place'] ?? null, 1, 6);
        if ($perso === null || $place === null || isset($places[$place])) {
            repondre(400, ['ok' => false, 'message' => 'Coureur invalide.']);
        }
        $places[$place] = true;
        $joueur = isset($c['joueur']) && in_array($c['joueur'], [0, 1], true) ? $c['joueur'] : null;
        $lignes[] = [
            'perso' => $perso, 'joueur' => $joueur, 'place' => $place,
            'temps' => $reel($c['temps'] ?? null, 0, 3600),
            'perles' => $entier($c['perles'] ?? null, 0, 999),
            'score' => $entier($c['score'] ?? null, 0, 1000000),
        ];
    }

    // le nom du highscore Anatidae : 3 caractères (lettres, chiffres, ♥ ou _)
    $nom = is_string($d['nom'] ?? null) ? mb_strtoupper(trim($d['nom'])) : null;
    if ($nom !== null && !preg_match('/^[A-Z0-9♥_ ]{1,3}$/u', $nom)) {
        $nom = null;
    }
    $nom_joueur = $nom !== null && isset($d['nom_joueur']) && in_array($d['nom_joueur'], [0, 1], true) ? $d['nom_joueur'] : null;

    $pdo = base();
    $pdo->beginTransaction();
    $pdo->prepare('INSERT INTO parties (cree_le, circuit, tours, joueurs, nom, nom_joueur, meilleur_score, version, reglages)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)')
        ->execute([gmdate('c'), $circuit, $entier($d['tours'] ?? null, 1, 20), $joueurs, $nom, $nom_joueur,
                   $entier($d['meilleur_score'] ?? null, 0, 1000000), texte(is_string($d['version'] ?? null) ? $d['version'] : null, 32),
                   $entier($d['reglages'] ?? null, 0, 1000000)]);
    $id = (int) $pdo->lastInsertId();
    $q = $pdo->prepare('INSERT INTO resultats (partie_id, perso, joueur, place, temps, perles, score) VALUES (?, ?, ?, ?, ?, ?, ?)');
    foreach ($lignes as $l) {
        $q->execute([$id, $l['perso'], $l['joueur'], $l['place'], $l['temps'], $l['perles'], $l['score']]);
    }
    $pdo->commit();
    repondre(201, ['ok' => true, 'id' => $id]);
} catch (Throwable $e) {
    if (isset($pdo) && $pdo->inTransaction()) {
        $pdo->rollBack();
    }
    error_log('parties.php : ' . $e->getMessage());
    repondre(500, ['ok' => false, 'message' => 'Erreur serveur.']);
}
