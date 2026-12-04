<?php
// GET /api/reglages.php : les réglages du jeu modifiés depuis /admin, lus par le jeu au démarrage (Reglages.cs dans Unity).
//
// Réponse (200) : { "ok": true, "version": 3, "modifie_le": "2026-12-04T09:30:00+00:00", "valeurs": { "tours": 3, … } }
// version 0 : rien n'a encore été enregistré, le jeu garde les valeurs de son build.
// Lecture seule et publique (rien de secret dedans). Sur la borne, la requête passe par le proxy du serveur Anatidae ;
// ailleurs (version en ligne, éditeur Unity) elle arrive directement, d'où les en-têtes CORS.
declare(strict_types=1);
require __DIR__ . '/lib.php';

header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: GET, OPTIONS');
if (($_SERVER['REQUEST_METHOD'] ?? '') === 'OPTIONS') {
    http_response_code(204);
    exit;
}
if (!in_array($_SERVER['REQUEST_METHOD'] ?? '', ['GET', 'HEAD'], true)) {
    header('Allow: GET, OPTIONS');
    repondre(405, ['ok' => false, 'message' => 'Méthode non autorisée.']);
}

try {
    $r = reglages_actuels();
    http_response_code(200);
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-store');
    echo json_encode(['ok' => true, 'version' => $r['version'], 'modifie_le' => $r['cree_le'], 'valeurs' => $r['valeurs']],
        JSON_UNESCAPED_UNICODE | JSON_PRESERVE_ZERO_FRACTION);
} catch (Throwable $e) {
    error_log('reglages.php : ' . $e->getMessage());
    repondre(500, ['ok' => false, 'message' => 'Erreur serveur.']);
}
