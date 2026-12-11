<?php
// GET /api/classement.php : les 5 meilleurs scores (noms saisis sur la borne), pour la page d'accueil.
//
// Réponse (200) : { "ok": true, "scores": [ { "nom": "LOR", "score": 12345 }, … ] } (liste vide s'il n'y a encore aucun nom).
// Même requête que « Meilleurs scores » dans /admin. Lecture seule et publique : rien d'autre que le nom de 3 lettres et le score.
declare(strict_types=1);
require __DIR__ . '/lib.php';

if (!in_array($_SERVER['REQUEST_METHOD'] ?? '', ['GET', 'HEAD'], true)) {
    header('Allow: GET');
    repondre(405, ['ok' => false, 'message' => 'Méthode non autorisée.']);
}

try {
    $scores = base()->query('SELECT nom, MAX(meilleur_score) AS score FROM parties
        WHERE nom IS NOT NULL AND meilleur_score IS NOT NULL GROUP BY nom ORDER BY score DESC LIMIT 5')->fetchAll();
    http_response_code(200);
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: public, max-age=60');
    echo json_encode(['ok' => true, 'scores' => array_map(fn ($s) => ['nom' => (string) $s['nom'], 'score' => (int) $s['score']], $scores)],
        JSON_UNESCAPED_UNICODE);
} catch (Throwable $e) {
    error_log('classement.php : ' . $e->getMessage());
    repondre(500, ['ok' => false, 'message' => 'Erreur serveur.']);
}
