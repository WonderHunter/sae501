<?php
// POST /api/retours.php : reçoit un avis du formulaire /retours, l'enregistre et prévient Discord.
// Réponse JSON { ok, message } ; sans JavaScript (formulaire classique), redirige vers la page de remerciement.
declare(strict_types=1);
require __DIR__ . '/lib.php';

$veut_json = str_contains($_SERVER['HTTP_ACCEPT'] ?? '', 'application/json');

function finir(bool $ok, int $code, string $message): never
{
    global $veut_json;
    if (!$veut_json) {
        header('Location: ../retours/' . ($ok ? '?merci=1' : '?erreur=1'), true, 303);
        exit;
    }
    repondre($code, ['ok' => $ok, 'message' => $message]);
}

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    header('Allow: POST');
    repondre(405, ['ok' => false, 'message' => 'Méthode non autorisée.']);
}

try {
    // champ piège rempli : c'est un robot. On fait comme si tout allait bien, sans rien enregistrer.
    if (($_POST['site_web'] ?? '') !== '') {
        finir(true, 200, 'Merci !');
    }

    $note = filter_var($_POST['note'] ?? null, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1, 'max_range' => 5]]);
    if ($note === false || $note === null) {
        finir(false, 422, 'Choisis une tête pour nous dire si tu as aimé.');
    }

    if (trop_d_envois()) {
        finir(false, 429, 'Tu as déjà envoyé plusieurs avis. Réessaie un peu plus tard !');
    }

    $place = filter_var($_POST['place'] ?? null, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1, 'max_range' => 6]]);
    $temps = filter_var($_POST['temps'] ?? null, FILTER_VALIDATE_FLOAT);
    $joueurs = filter_var($_POST['joueurs'] ?? null, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1, 'max_range' => 2]]);
    $r = [
        'note' => $note,
        'perso_prefere' => choix($_POST['perso_prefere'] ?? null, PERSOS),
        'rire' => texte($_POST['rire'] ?? null, 500),
        'enerve' => texte($_POST['enerve'] ?? null, 500),
        'rejouer' => choix($_POST['rejouer'] ?? null, REJOUER),
        'pseudo' => texte($_POST['pseudo'] ?? null, 24),
        'perso_joue' => choix($_POST['perso_joue'] ?? null, PERSOS),
        'circuit' => choix($_POST['circuit'] ?? null, CIRCUITS),
        'place' => $place === false ? null : $place,
        'temps' => ($temps === false || $temps === null || $temps <= 0 || $temps > 3600) ? null : round($temps, 2),
        'joueurs' => $joueurs === false ? null : $joueurs,
    ];

    $q = base()->prepare('INSERT INTO retours
        (cree_le, note, perso_prefere, rire, enerve, rejouer, pseudo, perso_joue, circuit, place, temps, joueurs)
        VALUES (:cree_le, :note, :perso_prefere, :rire, :enerve, :rejouer, :pseudo, :perso_joue, :circuit, :place, :temps, :joueurs)');
    $q->execute(['cree_le' => gmdate('c')] + $r);
    $id = (int) base()->lastInsertId();

    prevenir_discord($r, $id);
    finir(true, 201, 'Merci ! Ton avis est bien arrivé.');
} catch (Throwable $e) {
    error_log('retours.php : ' . $e->getMessage());
    finir(false, 500, 'Oups, un souci de notre côté. Réessaie dans un instant.');
}
