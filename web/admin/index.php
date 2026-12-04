<?php
// /admin : tableau de bord du jeu (parties, avis, réglages), exports CSV. Protégé par le mot de passe de config.php.
// Une vue par onglet de la barre latérale : ?vue=apercu (défaut), parties, avis, reglages.
declare(strict_types=1);
require __DIR__ . '/../api/lib.php';

date_default_timezone_set('Europe/Paris');
session_name('bloub_admin');
session_set_cookie_params(['lifetime' => 0, 'path' => '/admin/', 'secure' => !empty($_SERVER['HTTPS']),
    'httponly' => true, 'samesite' => 'Strict']);
session_start();
header('X-Frame-Options: DENY');
header('Referrer-Policy: no-referrer');
header('Cache-Control: no-store');

function h(?string $v): string { return htmlspecialchars((string) $v, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'); }
if (empty($_SESSION['jeton'])) { $_SESSION['jeton'] = bin2hex(random_bytes(16)); }
$jeton = $_SESSION['jeton'];
$erreur = '';

const VUES = [
    'apercu' => ['nom' => 'Vue d\'ensemble', 'icone' => 'apercu'],
    'parties' => ['nom' => 'Parties', 'icone' => 'drapeau'],
    'avis' => ['nom' => 'Avis', 'icone' => 'bulle'],
    'reglages' => ['nom' => 'Réglages du jeu', 'icone' => 'curseurs'],
];
$vue = array_key_exists($_GET['vue'] ?? '', VUES) ? $_GET['vue'] : 'apercu';

// connexion / déconnexion / réglages
if (($_SERVER['REQUEST_METHOD'] ?? '') === 'POST') {
    if (!hash_equals($jeton, (string) ($_POST['jeton'] ?? ''))) {
        http_response_code(400);
        exit('Requête invalide.');
    }
    if (isset($_POST['sortir'])) {
        $_SESSION = [];
        session_destroy();
        header('Location: ./', true, 303);
        exit;
    }
    // suppression définitive d'un avis (bouton corbeille de chaque avis, après confirmation dans le navigateur)
    if (!empty($_SESSION['admin']) && isset($_POST['supprimer_avis'])) {
        $id = filter_var($_POST['supprimer_avis'], FILTER_VALIDATE_INT, ['options' => ['min_range' => 1]]);
        $pdo = base();
        $avis_suppr = $id ? $pdo->prepare('SELECT cree_le, note, pseudo FROM retours WHERE id = ?') : null;
        if ($avis_suppr) { $avis_suppr->execute([$id]); $avis_suppr = $avis_suppr->fetch(); }
        if ($avis_suppr) {
            $pdo->prepare('DELETE FROM retours WHERE id = ?')->execute([$id]);
            $_SESSION['message_avis'] = 'Avis du ' . date('d/m/Y H:i', strtotime($avis_suppr['cree_le'])) . ' ('
                . ($avis_suppr['pseudo'] ?: 'anonyme') . ', ' . (int) $avis_suppr['note'] . '/5) supprimé définitivement.';
        } else {
            $_SESSION['message_avis'] = 'Cet avis n\'existe plus (déjà supprimé ?).';
        }
        $retour = in_array($_POST['retour'] ?? '', ['apercu', 'avis'], true) ? $_POST['retour'] : 'avis';
        header('Location: ./?vue=' . $retour, true, 303);
        exit;
    }
    // réglages du jeu : nouvelle version (le jeu la lit à son prochain démarrage)
    if (!empty($_SESSION['admin']) && (isset($_POST['reglages']) || isset($_POST['reglages_defaut']))) {
        $defaut = isset($_POST['reglages_defaut']);
        $valeurs = $defaut ? reglages_defaut() : reglages_nettoyer(is_array($_POST['r'] ?? null) ? $_POST['r'] : [], $corriges);
        $version = reglages_enregistrer($valeurs);
        $_SESSION['message_reglages'] = [
            'texte' => ($defaut ? 'Valeurs par défaut remises' : 'Réglages enregistrés') . " (version $version).",
            'corriges' => !empty($corriges) ? array_values(array_unique($corriges)) : [],
        ];
        header('Location: ./?vue=reglages', true, 303);
        exit;
    }
    usleep(400000);  // ralentit les essais de mot de passe
    $hash = config()['admin_hash'] ?? '';
    if ($hash !== '' && password_verify((string) ($_POST['mot_de_passe'] ?? ''), $hash)) {
        session_regenerate_id(true);
        $_SESSION['admin'] = true;
        header('Location: ./', true, 303);
        exit;
    }
    $erreur = 'Mot de passe incorrect.';
}
$connecte = !empty($_SESSION['admin']);

// export CSV des avis
if ($connecte && ($_GET['export'] ?? '') === 'csv') {
    header('Content-Type: text/csv; charset=utf-8');
    header('Content-Disposition: attachment; filename="avis-bloub-bloub-racing-' . gmdate('Y-m-d') . '.csv"');
    $sortie = fopen('php://output', 'w');
    fwrite($sortie, "\xEF\xBB\xBF");  // BOM : Excel lit bien les accents
    $colonnes = ['id', 'cree_le', 'note', 'perso_prefere', 'rire', 'enerve', 'rejouer', 'pseudo', 'perso_joue', 'circuit', 'place', 'temps', 'joueurs'];
    fputcsv($sortie, $colonnes, ';');
    foreach (base()->query('SELECT ' . implode(',', $colonnes) . ' FROM retours ORDER BY id') as $ligne) {
        // évite qu'un tableur exécute une formule écrite dans un champ libre
        $ligne = array_map(fn ($v) => is_string($v) && preg_match('/^[=+\-@]/', $v) ? "'" . $v : $v, $ligne);
        fputcsv($sortie, $ligne, ';');
    }
    exit;
}

// export CSV des parties : une ligne par coureur
if ($connecte && ($_GET['export'] ?? '') === 'parties') {
    header('Content-Type: text/csv; charset=utf-8');
    header('Content-Disposition: attachment; filename="parties-bloub-bloub-racing-' . gmdate('Y-m-d') . '.csv"');
    $sortie = fopen('php://output', 'w');
    fwrite($sortie, "\xEF\xBB\xBF");
    fputcsv($sortie, ['partie', 'date', 'circuit', 'tours', 'joueurs', 'nom', 'nom_joueur', 'meilleur_score', 'version', 'reglages',
        'perso', 'joueur', 'place', 'temps', 'perles', 'score'], ';');
    $q = base()->query('SELECT p.id, p.cree_le, p.circuit, p.tours, p.joueurs, p.nom, p.nom_joueur, p.meilleur_score, p.version, p.reglages,
        r.perso, r.joueur, r.place, r.temps, r.perles, r.score FROM parties p JOIN resultats r ON r.partie_id = p.id ORDER BY p.id, r.place');
    foreach ($q as $ligne) {
        fputcsv($sortie, $ligne, ';');
    }
    exit;
}

// données (seulement ce dont la vue a besoin)
$stats = $avis = $par_perso = $parties = $persos_course = $meilleurs = $dernieres = $reglages = [];
$message_reglages = $message_avis = null;
if ($connecte) {
    $pdo = base();
    if ($vue === 'apercu' || $vue === 'parties') {
        $parties = $pdo->query('SELECT COUNT(*) AS total, SUM(joueurs = 2) AS duo, SUM(nom IS NOT NULL) AS avec_nom,
            ROUND(AVG(meilleur_score)) AS score_moyen, MAX(cree_le) AS derniere FROM parties')->fetch();
        // par perso : combien de fois choisi par un joueur, victoires, place et temps moyens (joueurs et ordinateur)
        $persos_course = $pdo->query('SELECT perso, SUM(joueur IS NOT NULL) AS choisi, SUM(place = 1) AS victoires,
            ROUND(AVG(place), 2) AS place_moy, ROUND(AVG(temps), 1) AS temps_moy, COUNT(*) AS courses
            FROM resultats GROUP BY perso ORDER BY choisi DESC, victoires DESC')->fetchAll();
        $meilleurs = $pdo->query('SELECT nom, MAX(meilleur_score) AS score, COUNT(*) AS n FROM parties
            WHERE nom IS NOT NULL GROUP BY nom ORDER BY score DESC LIMIT 10')->fetchAll();
    }
    if ($vue === 'parties') {
        // les dernières parties, avec le perso du (ou des) joueur(s)
        $dernieres = $pdo->query('SELECT p.id, p.cree_le, p.circuit, p.tours, p.joueurs, p.nom, p.meilleur_score, p.reglages,
            (SELECT GROUP_CONCAT(r.perso || \':\' || r.place, \',\') FROM resultats r WHERE r.partie_id = p.id AND r.joueur IS NOT NULL) AS joueurs_persos
            FROM parties p ORDER BY p.id DESC LIMIT 30')->fetchAll();
    }
    if ($vue === 'apercu' || $vue === 'avis') {
        $stats = $pdo->query('SELECT COUNT(*) AS total, ROUND(AVG(note), 2) AS moyenne,
            SUM(rejouer = \'oui\') AS oui, SUM(rejouer IS NOT NULL) AS repondu FROM retours')->fetch();
        $avis = $pdo->query('SELECT * FROM retours ORDER BY id DESC LIMIT ' . ($vue === 'apercu' ? 3 : 200))->fetchAll();
    }
    if ($vue === 'avis') {
        $par_perso = $pdo->query('SELECT perso_prefere AS perso, COUNT(*) AS n FROM retours
            WHERE perso_prefere IS NOT NULL GROUP BY perso_prefere ORDER BY n DESC')->fetchAll();
    }
    if ($vue === 'reglages' || $vue === 'apercu') {
        $reglages = reglages_actuels();
    }
    $message_reglages = $_SESSION['message_reglages'] ?? null;
    unset($_SESSION['message_reglages']);
    if ($vue === 'apercu' || $vue === 'avis') {
        $message_avis = $_SESSION['message_avis'] ?? null;
        unset($_SESSION['message_avis']);
    }
}

/** Valeur d'un réglage pour un champ de formulaire (les champs number veulent un point décimal). */
function valeur_champ($v): string
{
    return is_float($v) ? rtrim(rtrim(number_format($v, 3, '.', ''), '0'), '.') : (string) $v;
}
/** Nombre à la française : 12 345, 4,25. */
function nombre($v, int $decimales = 0): string
{
    return $v === null ? '–' : number_format((float) $v, $decimales, ',', "\u{202F}");
}
function pourcent($part, $total): string
{
    return $total ? nombre(100 * $part / $total) . "\u{202F}%" : '–';
}
function date_courte(?string $iso): string
{
    return $iso ? date('d/m/Y H:i', strtotime($iso)) : '–';
}
function place(int $p): string
{
    return $p === 1 ? '1er' : $p . 'e';
}
/** Icônes en SVG (tracés Lucide, licence ISC), décoratives : le texte à côté dit ce qu'elles veulent dire. */
function icone(string $nom): string
{
    $traces = [
        'apercu' => '<rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/>',
        'drapeau' => '<path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><line x1="4" x2="4" y1="22" y2="15"/>',
        'bulle' => '<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>',
        'curseurs' => '<line x1="21" x2="14" y1="4" y2="4"/><line x1="10" x2="3" y1="4" y2="4"/><line x1="21" x2="12" y1="12" y2="12"/><line x1="8" x2="3" y1="12" y2="12"/><line x1="21" x2="16" y1="20" y2="20"/><line x1="12" x2="3" y1="20" y2="20"/><line x1="14" x2="14" y1="2" y2="6"/><line x1="8" x2="8" y1="10" y2="14"/><line x1="16" x2="16" y1="18" y2="22"/>',
        'telecharger' => '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/>',
        'sortir' => '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" x2="9" y1="12" y2="12"/>',
        'lien' => '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
        'ok' => '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>',
        'attention' => '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
        'annuler' => '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
        'fleche' => '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
        'corbeille' => '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/><line x1="10" x2="10" y1="11" y2="17"/><line x1="14" x2="14" y1="11" y2="17"/>',
    ];
    return '<svg class="icone" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" '
        . 'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' . ($traces[$nom] ?? '') . '</svg>';
}
function nom_perso(?string $code): string { return $code ? (PERSOS[$code] ?? $code) : ''; }
function nom_circuit(?string $code): string
{
    $noms = CIRCUITS + ['tout-a-l-egout' => 'Tout à l\'égout'];
    return $code ? ($noms[$code] ?? $code) : '–';
}
function avatar(?string $code, int $taille = 28): string
{
    return $code && isset(PERSOS[$code])
        ? '<img class="avatar" src="../assets/persos/' . h($code) . '.webp" alt="" width="' . $taille . '" height="' . $taille . '" loading="lazy">'
        : '';
}
/** Carte d'un avis (vue d'ensemble et vue Avis), avec son bouton de suppression (formulaire POST, jeton anti-CSRF). */
function carte_avis(array $a, string $jeton, string $retour): string
{
    $qui = $a['pseudo'] ? $a['pseudo'] : 'Anonyme';
    $resume = $qui . ', ' . (int) $a['note'] . '/5, ' . date_courte($a['cree_le']);
    $supprimer = '<form method="post" class="avis-suppr" data-confirmer-titre="Supprimer cet avis ?" data-confirmer-bouton="Supprimer l&#39;avis"'
        . ' data-confirmer-ton="danger" data-confirmer-icone="corbeille" data-confirmer-apercu'
        . ' data-confirmer="Il disparaît de la base, des chiffres et des exports. Impossible de revenir en arrière.'
        . ' Le message sur Discord, lui, reste : à effacer à la main.">'
        . '<input type="hidden" name="jeton" value="' . h($jeton) . '"><input type="hidden" name="retour" value="' . h($retour) . '">'
        . '<button class="btn-icone btn-danger" type="submit" name="supprimer_avis" value="' . (int) $a['id'] . '" '
        . 'title="Supprimer cet avis" aria-label="' . h('Supprimer l\'avis de ' . $resume) . '">' . icone('corbeille') . '</button></form>';
    $n = (int) $a['note'];
    $meta = array_filter([
        $a['perso_prefere'] ? 'Préféré : ' . nom_perso($a['perso_prefere']) : null,
        $a['rejouer'] ? 'Rejouerait : ' . (REJOUER[$a['rejouer']] ?? '') : null,
        $a['perso_joue'] ? 'A joué ' . nom_perso($a['perso_joue'])
            . ($a['place'] ? ' (' . place((int) $a['place']) . ')' : '')
            . ($a['circuit'] ? ' sur ' . nom_circuit($a['circuit']) : '') : null,
    ]);
    $html = '<article class="avis"><header class="avis-tete">'
        . '<span class="note note-' . $n . '">' . $n . '/5 · ' . h(NOTES[$n] ?? '') . '</span>'
        . '<span class="avis-qui">' . ($a['pseudo'] ? h($a['pseudo']) : 'Anonyme') . '</span>'
        . '<time class="avis-date" datetime="' . h($a['cree_le']) . '">' . h(date_courte($a['cree_le'])) . '</time>' . $supprimer . '</header>';
    if ($a['rire']) $html .= '<p><span class="avis-etiquette">A ri</span>' . nl2br(h($a['rire'])) . '</p>';
    if ($a['enerve']) $html .= '<p><span class="avis-etiquette">Énervé par</span>' . nl2br(h($a['enerve'])) . '</p>';
    if (!$a['rire'] && !$a['enerve']) $html .= '<p class="discret">Pas de commentaire.</p>';
    if ($meta) $html .= '<p class="avis-meta">' . h(implode(' · ', $meta)) . '</p>';
    return $html . '</article>';
}
?>
<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex, nofollow">
  <title><?= $connecte ? h(VUES[$vue]['nom']) . ' · ' : '' ?>Gestion · Bloub Bloub Racing</title>
  <link rel="icon" href="../assets/persos/poisson-globe.webp">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="admin.css">
</head>
<body>
<?php if (!$connecte): ?>
<main class="connexion">
  <form class="connexion-carte" method="post">
    <div class="marque marque-centre">
      <img class="marque-logo" src="../assets/persos/poisson-globe.webp" alt="" width="40" height="40">
      <div><strong>Bloub Bloub Racing</strong><span>Gestion</span></div>
    </div>
    <h1>Connexion</h1>
    <p class="discret">Tableau de bord des parties, des avis et des réglages du jeu.</p>
    <input type="hidden" name="jeton" value="<?= h($jeton) ?>">
    <div class="champ">
      <label for="mot_de_passe">Mot de passe</label>
      <input type="password" id="mot_de_passe" name="mot_de_passe" autocomplete="current-password" required autofocus
             <?= $erreur ? 'aria-invalid="true" aria-describedby="erreur-connexion"' : '' ?>>
      <?php if ($erreur): ?><p class="champ-erreur" id="erreur-connexion" role="alert"><?= h($erreur) ?></p><?php endif; ?>
    </div>
    <button class="btn btn-primaire btn-large" type="submit">Se connecter</button>
  </form>
</main>
<?php else: ?>
<div class="appli">
  <aside class="barre">
    <div class="marque">
      <img class="marque-logo" src="../assets/persos/poisson-globe.webp" alt="" width="36" height="36">
      <div><strong>Bloub Bloub Racing</strong><span>Gestion</span></div>
    </div>
    <nav class="nav" aria-label="Sections">
      <?php foreach (VUES as $cle => $v): ?>
        <a class="nav-lien" href="?vue=<?= h($cle) ?>"<?= $cle === $vue ? ' aria-current="page"' : '' ?>><?= icone($v['icone']) ?><span><?= h($v['nom']) ?></span></a>
      <?php endforeach; ?>
    </nav>
    <div class="barre-pied">
      <a class="nav-lien" href="../retours/" target="_blank" rel="noopener"><?= icone('lien') ?><span>Formulaire d'avis</span></a>
      <form method="post">
        <input type="hidden" name="jeton" value="<?= h($jeton) ?>">
        <button class="nav-lien" type="submit" name="sortir" value="1"><?= icone('sortir') ?><span>Se déconnecter</span></button>
      </form>
    </div>
  </aside>

  <main class="contenu" id="contenu">
<?php if ($vue === 'apercu'): ?>
    <header class="entete">
      <div>
        <h1>Vue d'ensemble</h1>
        <p class="discret">Les parties jouées sur la borne et ce qu'en pensent les joueurs.</p>
      </div>
    </header>

    <?php if ($message_avis): ?>
      <div class="alerte alerte-ok" role="status"><?= icone('ok') ?><div><strong><?= h($message_avis) ?></strong></div></div>
    <?php endif; ?>

    <section class="kpis" aria-label="Chiffres clés">
      <div class="kpi"><span class="kpi-nom">Parties jouées</span><strong><?= nombre($parties['total']) ?></strong><span class="kpi-detail">dernière : <?= h(date_courte($parties['derniere'])) ?></span></div>
      <div class="kpi"><span class="kpi-nom">À deux joueurs</span><strong><?= pourcent($parties['duo'], $parties['total']) ?></strong><span class="kpi-detail"><?= nombre($parties['duo']) ?> partie<?= $parties['duo'] > 1 ? 's' : '' ?></span></div>
      <div class="kpi"><span class="kpi-nom">Meilleur score moyen</span><strong><?= nombre($parties['score_moyen']) ?></strong><span class="kpi-detail">points par partie</span></div>
      <div class="kpi"><span class="kpi-nom">Avis reçus</span><strong><?= nombre($stats['total']) ?></strong><span class="kpi-detail">par le QR code de la borne</span></div>
      <div class="kpi"><span class="kpi-nom">Note moyenne</span><strong><?= $stats['moyenne'] !== null ? nombre($stats['moyenne'], 1) . '<small>/5</small>' : '–' ?></strong><span class="kpi-detail">sur <?= nombre($stats['total']) ?> avis</span></div>
      <div class="kpi"><span class="kpi-nom">Rejoueraient</span><strong><?= pourcent($stats['oui'], $stats['repondu']) ?></strong><span class="kpi-detail">parmi ceux qui ont répondu</span></div>
    </section>

    <div class="grille-2">
      <section class="carte">
        <header class="carte-tete"><h2>Persos les plus joués</h2><a class="lien-fleche" href="?vue=parties">Toutes les parties <?= icone('fleche') ?></a></header>
        <?php if ($persos_course): ?>
          <ul class="classement">
            <?php $max = max(1, max(array_column($persos_course, 'choisi'))); foreach (array_slice($persos_course, 0, 6) as $p): ?>
              <li>
                <?= avatar($p['perso']) ?>
                <span class="classement-nom"><?= h(nom_perso($p['perso'])) ?></span>
                <span class="jauge" aria-hidden="true"><span style="width: <?= round(100 * $p['choisi'] / $max) ?>%"></span></span>
                <span class="nombre"><?= nombre($p['choisi']) ?></span>
              </li>
            <?php endforeach; ?>
          </ul>
          <p class="carte-note">Nombre de fois où un joueur a choisi le perso.</p>
        <?php else: ?>
          <p class="vide">Aucune partie pour l'instant.</p>
        <?php endif; ?>
      </section>

      <section class="carte">
        <header class="carte-tete"><h2>Réglages du jeu</h2><a class="lien-fleche" href="?vue=reglages">Modifier <?= icone('fleche') ?></a></header>
        <?php $modifies = array_filter(REGLAGES, fn ($r, $cle) => $reglages['valeurs'][$cle] !== $r['defaut'], ARRAY_FILTER_USE_BOTH); ?>
        <p class="etat-reglages">
          <span class="pastille <?= $reglages['version'] > 0 ? 'pastille-active' : '' ?>"></span>
          <?= $reglages['version'] > 0 ? 'Version ' . (int) $reglages['version'] . ' du ' . h(date_courte($reglages['cree_le'])) : 'Valeurs du build (rien d\'enregistré)' ?>
        </p>
        <?php if ($modifies): ?>
          <dl class="liste-valeurs">
            <?php foreach ($modifies as $cle => $r): $v = $reglages['valeurs'][$cle]; ?>
              <div><dt><?= h($r['nom']) ?></dt><dd><?= h(is_bool($v) ? ($v ? 'Oui' : 'Non') : (is_float($v) ? str_replace('.', ',', valeur_champ($v)) : (string) $v)) ?><?= isset($r['unite']) && !is_bool($v) ? ' ' . h($r['unite']) : '' ?></dd></div>
            <?php endforeach; ?>
          </dl>
        <?php else: ?>
          <p class="vide">Tous les réglages sont à leur valeur par défaut.</p>
        <?php endif; ?>
      </section>
    </div>

    <section class="carte">
      <header class="carte-tete"><h2>Derniers avis</h2><a class="lien-fleche" href="?vue=avis">Tous les avis <?= icone('fleche') ?></a></header>
      <?php if ($avis): ?>
        <div class="liste-avis"><?php foreach ($avis as $a) echo carte_avis($a, $jeton, 'apercu'); ?></div>
      <?php else: ?>
        <p class="vide">Aucun avis pour l'instant. Le QR code de la borne attend ses premiers joueurs.</p>
      <?php endif; ?>
    </section>

<?php elseif ($vue === 'parties'): ?>
    <header class="entete">
      <div>
        <h1>Parties</h1>
        <p class="discret">Chaque partie est envoyée par le jeu à l'arrivée ; le nom s'ajoute quand le meilleur joueur le saisit.</p>
      </div>
      <a class="btn btn-secondaire" href="?export=parties"><?= icone('telecharger') ?>Exporter en CSV</a>
    </header>

    <section class="kpis kpis-4" aria-label="Parties en chiffres">
      <div class="kpi"><span class="kpi-nom">Parties</span><strong><?= nombre($parties['total']) ?></strong></div>
      <div class="kpi"><span class="kpi-nom">À deux joueurs</span><strong><?= pourcent($parties['duo'], $parties['total']) ?></strong></div>
      <div class="kpi"><span class="kpi-nom">Avec un nom saisi</span><strong><?= pourcent($parties['avec_nom'], $parties['total']) ?></strong></div>
      <div class="kpi"><span class="kpi-nom">Meilleur score moyen</span><strong><?= nombre($parties['score_moyen']) ?></strong></div>
    </section>

    <div class="grille-2 grille-large-etroite">
      <section class="carte carte-tableau">
        <header class="carte-tete"><h2>Les persos en course</h2></header>
        <?php if ($persos_course): ?>
          <div class="defile">
            <table class="tableau">
              <thead><tr><th scope="col">Perso</th><th scope="col" class="num">Choisi</th><th scope="col" class="num">Victoires</th><th scope="col" class="num">Place moy.</th><th scope="col" class="num">Temps moy.</th></tr></thead>
              <tbody>
              <?php foreach ($persos_course as $p): ?>
                <tr>
                  <th scope="row"><span class="cellule-perso"><?= avatar($p['perso']) ?><?= h(nom_perso($p['perso'])) ?></span></th>
                  <td class="num"><?= nombre($p['choisi']) ?></td>
                  <td class="num"><?= nombre($p['victoires']) ?> <span class="discret">/ <?= nombre($p['courses']) ?></span></td>
                  <td class="num"><?= nombre($p['place_moy'], 2) ?></td>
                  <td class="num"><?= $p['temps_moy'] !== null ? nombre($p['temps_moy'], 1) . "\u{202F}s" : '–' ?></td>
                </tr>
              <?php endforeach; ?>
              </tbody>
            </table>
          </div>
          <p class="carte-note">« Choisi » : par un joueur. Victoires, place et temps comptent aussi les courses pilotées par l'ordinateur.</p>
        <?php else: ?>
          <p class="vide">Aucune partie pour l'instant.</p>
        <?php endif; ?>
      </section>

      <section class="carte">
        <header class="carte-tete"><h2>Meilleurs scores</h2></header>
        <?php if ($meilleurs): ?>
          <ol class="podium">
            <?php foreach ($meilleurs as $i => $m): ?>
              <li><span class="podium-rang rang-<?= $i + 1 ?>"><?= $i + 1 ?></span><strong><?= h($m['nom']) ?></strong><span class="nombre"><?= nombre($m['score']) ?> pts</span><span class="discret"><?= (int) $m['n'] ?> partie<?= $m['n'] > 1 ? 's' : '' ?></span></li>
            <?php endforeach; ?>
          </ol>
        <?php else: ?>
          <p class="vide">Aucun nom saisi pour l'instant.</p>
        <?php endif; ?>
      </section>
    </div>

    <section class="carte carte-tableau">
      <header class="carte-tete"><h2>Dernières parties</h2></header>
      <?php if ($dernieres): ?>
        <div class="defile">
          <table class="tableau">
            <thead><tr><th scope="col">Date</th><th scope="col">Circuit</th><th scope="col">Joueur(s)</th><th scope="col">Nom</th><th scope="col" class="num">Score</th><th scope="col" class="num">Tours</th><th scope="col" class="num">Réglages</th></tr></thead>
            <tbody>
            <?php foreach ($dernieres as $d): ?>
              <tr>
                <td class="discret"><?= h(date_courte($d['cree_le'])) ?></td>
                <td><?= h(nom_circuit($d['circuit'])) ?></td>
                <td><span class="cellule-persos">
                  <?php foreach (array_filter(explode(',', (string) $d['joueurs_persos'])) as $jp): [$code, $pl] = array_pad(explode(':', $jp), 2, '0'); ?>
                    <span class="cellule-perso" title="<?= h(nom_perso($code)) ?>"><?= avatar($code, 24) ?><span class="discret"><?= h(place((int) $pl)) ?></span></span>
                  <?php endforeach; ?>
                </span></td>
                <td><?= $d['nom'] ? '<strong class="nom-court">' . h($d['nom']) . '</strong>' : '<span class="discret">–</span>' ?></td>
                <td class="num"><?= nombre($d['meilleur_score']) ?></td>
                <td class="num"><?= $d['tours'] !== null ? (int) $d['tours'] : '–' ?></td>
                <td class="num"><?= $d['reglages'] ? 'v' . (int) $d['reglages'] : '<span class="discret">build</span>' ?></td>
              </tr>
            <?php endforeach; ?>
            </tbody>
          </table>
        </div>
      <?php else: ?>
        <p class="vide">Aucune partie pour l'instant.</p>
      <?php endif; ?>
    </section>

<?php elseif ($vue === 'avis'): ?>
    <header class="entete">
      <div>
        <h1>Avis</h1>
        <p class="discret">Envoyés depuis le téléphone, par le QR code de l'écran des résultats.</p>
      </div>
      <a class="btn btn-secondaire" href="?export=csv"><?= icone('telecharger') ?>Exporter en CSV</a>
    </header>

    <?php if ($message_avis): ?>
      <div class="alerte alerte-ok" role="status"><?= icone('ok') ?><div><strong><?= h($message_avis) ?></strong></div></div>
    <?php endif; ?>

    <section class="kpis kpis-3" aria-label="Avis en chiffres">
      <div class="kpi"><span class="kpi-nom">Avis</span><strong><?= nombre($stats['total']) ?></strong></div>
      <div class="kpi"><span class="kpi-nom">Note moyenne</span><strong><?= $stats['moyenne'] !== null ? nombre($stats['moyenne'], 1) . '<small>/5</small>' : '–' ?></strong></div>
      <div class="kpi"><span class="kpi-nom">Rejoueraient</span><strong><?= pourcent($stats['oui'], $stats['repondu']) ?></strong></div>
    </section>

    <div class="grille-2 grille-etroite-large">
      <section class="carte">
        <header class="carte-tete"><h2>Persos préférés</h2></header>
        <?php if ($par_perso): ?>
          <ul class="classement">
            <?php $max = max(array_column($par_perso, 'n')); foreach ($par_perso as $p): ?>
              <li>
                <?= avatar($p['perso']) ?>
                <span class="classement-nom"><?= h(nom_perso($p['perso'])) ?></span>
                <span class="jauge" aria-hidden="true"><span style="width: <?= round(100 * $p['n'] / $max) ?>%"></span></span>
                <span class="nombre"><?= nombre($p['n']) ?></span>
              </li>
            <?php endforeach; ?>
          </ul>
        <?php else: ?>
          <p class="vide">Personne n'a encore choisi de perso préféré.</p>
        <?php endif; ?>
      </section>

      <section class="carte">
        <header class="carte-tete"><h2>Tous les avis</h2><span class="discret"><?= count($avis) >= 200 ? '200 derniers' : nombre(count($avis)) ?></span></header>
        <?php if ($avis): ?>
          <div class="liste-avis"><?php foreach ($avis as $a) echo carte_avis($a, $jeton, 'avis'); ?></div>
        <?php else: ?>
          <p class="vide">Aucun avis pour l'instant. Le QR code de la borne attend ses premiers joueurs.</p>
        <?php endif; ?>
      </section>
    </div>

<?php else: /* réglages */ ?>
    <form method="post" class="form-reglages">
      <input type="hidden" name="jeton" value="<?= h($jeton) ?>">
      <header class="entete">
        <div>
          <h1>Réglages du jeu</h1>
          <p class="discret">
            <?= $reglages['version'] > 0
                ? 'Version ' . (int) $reglages['version'] . ', enregistrée le ' . h(date_courte($reglages['cree_le'])) . '.'
                : 'Rien d\'enregistré : le jeu garde les valeurs de son build.' ?>
            Le jeu les lit à chaque démarrage et les applique entre deux courses.
          </p>
        </div>
        <button class="btn btn-secondaire" type="submit" name="reglages_defaut" value="1" form="form-defaut"><?= icone('annuler') ?>Valeurs par défaut</button>
      </header>

      <?php if ($message_reglages): ?>
        <div class="alerte alerte-ok" role="status"><?= icone('ok') ?><div><strong><?= h($message_reglages['texte']) ?></strong>
          <?php if ($message_reglages['corriges']): ?><span>Ramené dans les limites : <?= h(implode(', ', $message_reglages['corriges'])) ?>.</span><?php endif; ?>
        </div></div>
      <?php endif; ?>

      <?php $groupe = null; foreach (REGLAGES as $cle => $r): $v = $reglages['valeurs'][$cle]; $id = 'r-' . $cle; $modifie = $v !== $r['defaut']; ?>
        <?php if ($r['groupe'] !== $groupe): ?>
          <?php if ($groupe !== null): ?></div></fieldset><?php endif; $groupe = $r['groupe']; ?>
          <fieldset class="carte groupe"><legend class="carte-tete"><h2><?= h($groupe) ?></h2></legend><div class="lignes">
        <?php endif; ?>
        <div class="ligne<?= $modifie ? ' ligne-modifiee' : '' ?>">
          <div class="ligne-texte">
            <label for="<?= h($id) ?>"><?= h($r['nom']) ?><?php if ($modifie): ?> <span class="badge">modifié</span><?php endif; ?></label>
            <p class="aide" id="<?= h($id) ?>-aide">
              <?php if ($r['type'] === 'int' || $r['type'] === 'float'): ?>De <?= h(str_replace('.', ',', valeur_champ($r['min']))) ?> à <?= h(str_replace('.', ',', valeur_champ($r['max']))) ?>, défaut <?= h(str_replace('.', ',', valeur_champ($r['defaut']))) ?>.<?php elseif ($r['type'] === 'bool'): ?>Défaut : <?= $r['defaut'] ? 'oui' : 'non' ?>.<?php endif; ?>
              <?= isset($r['aide']) ? h($r['aide']) : '' ?>
            </p>
          </div>
          <div class="ligne-champ<?= $r['type'] === 'texte' ? ' ligne-champ-large' : '' ?>">
            <?php if ($r['type'] === 'bool'): ?>
              <span class="interrupteur">
                <input type="checkbox" role="switch" id="<?= h($id) ?>" name="r[<?= h($cle) ?>]" value="1"<?= $v ? ' checked' : '' ?> aria-describedby="<?= h($id) ?>-aide">
                <span class="interrupteur-piste" aria-hidden="true"></span>
              </span>
            <?php elseif ($r['type'] === 'texte'): ?>
              <input type="text" id="<?= h($id) ?>" name="r[<?= h($cle) ?>]" value="<?= h($v) ?>" maxlength="<?= (int) $r['max'] ?>" aria-describedby="<?= h($id) ?>-aide" placeholder="Aucun message">
            <?php else: ?>
              <span class="champ-unite">
                <input type="number" id="<?= h($id) ?>" name="r[<?= h($cle) ?>]" value="<?= h(valeur_champ($v)) ?>" aria-describedby="<?= h($id) ?>-aide"
                       min="<?= h(valeur_champ($r['min'])) ?>" max="<?= h(valeur_champ($r['max'])) ?>" step="<?= h(valeur_champ($r['pas'] ?? 1)) ?>" inputmode="decimal" required>
                <?php if (isset($r['unite'])): ?><span class="unite"><?= h($r['unite']) ?></span><?php endif; ?>
              </span>
            <?php endif; ?>
          </div>
        </div>
      <?php endforeach; ?>
      </div></fieldset>

      <div class="barre-enregistrer">
        <p class="discret">Les changements sont pris en compte au prochain démarrage du jeu.</p>
        <button class="btn btn-primaire" type="submit" name="reglages" value="1">Enregistrer</button>
      </div>
    </form>
    <!-- « Valeurs par défaut » envoie ce formulaire à part : dans le grand, Entrée dans un champ le déclencherait (premier bouton) au lieu d'« Enregistrer » -->
    <form method="post" id="form-defaut" hidden data-confirmer-titre="Remettre les valeurs par défaut ?" data-confirmer-bouton="Remettre par défaut"
          data-confirmer-ton="accent" data-confirmer-icone="annuler"
          data-confirmer="Tous les réglages reprennent les valeurs du build, au prochain démarrage du jeu. Les réglages actuels restent dans l'historique."><input type="hidden" name="jeton" value="<?= h($jeton) ?>"></form>
<?php endif; ?>
  </main>
</div>
<dialog class="modale" id="modale-confirmer" aria-labelledby="modale-titre" aria-describedby="modale-texte">
  <form method="dialog" class="modale-corps">
    <span class="modale-icone" data-icone="corbeille"><?= icone('corbeille') ?></span>
    <span class="modale-icone" data-icone="annuler" hidden><?= icone('annuler') ?></span>
    <div class="modale-contenu">
      <h2 id="modale-titre"></h2>
      <div class="modale-apercu" hidden></div>
      <p id="modale-texte" class="modale-texte"></p>
    </div>
    <div class="modale-actions">
      <button class="btn btn-secondaire" value="non" autofocus>Annuler</button>
      <button class="btn btn-danger-plein" value="oui"></button>
    </div>
  </form>
</dialog>
<script>
  // Confirmation des actions sans retour (supprimer un avis, valeurs par défaut) dans une fenêtre au style du site.
  // Les textes viennent des attributs data-confirmer-* du formulaire. Sans <dialog> : confirm() du navigateur.
  const modale = document.getElementById('modale-confirmer');
  let enAttente = null;
  document.querySelectorAll('form[data-confirmer]').forEach(f => f.addEventListener('submit', e => {
    if (f.dataset.confirme) return;
    e.preventDefault();
    const d = f.dataset, envoyer = () => { f.dataset.confirme = '1'; f.requestSubmit(e.submitter); };
    if (typeof modale.showModal !== 'function') { if (confirm(d.confirmerTitre + '\n\n' + d.confirmer)) envoyer(); return; }
    modale.dataset.ton = d.confirmerTon || 'danger';
    modale.querySelector('#modale-titre').textContent = d.confirmerTitre;
    modale.querySelector('#modale-texte').textContent = d.confirmer;
    const ok = modale.querySelector('[value=oui]');
    ok.textContent = d.confirmerBouton;
    ok.className = 'btn ' + (modale.dataset.ton === 'danger' ? 'btn-danger-plein' : 'btn-primaire');
    modale.querySelectorAll('[data-icone]').forEach(i => i.hidden = i.dataset.icone !== d.confirmerIcone);
    // aperçu : une copie de l'avis concerné, sans son bouton
    const apercu = modale.querySelector('.modale-apercu'), carte = 'confirmerApercu' in d && f.closest('.avis');
    apercu.replaceChildren();
    if (carte) { const c = carte.cloneNode(true); c.querySelector('.avis-suppr')?.remove(); apercu.append(c); }
    apercu.hidden = !carte;
    enAttente = envoyer;
    modale.returnValue = '';
    modale.showModal();
  }));
  modale.addEventListener('close', () => { if (modale.returnValue === 'oui' && enAttente) enAttente(); enAttente = null; });
  modale.addEventListener('click', e => { if (e.target === modale) modale.close('non'); });  // clic à côté = annuler
  // sur mobile, les onglets défilent : on fait apparaître celui de la page
  document.querySelector('.nav [aria-current]')?.scrollIntoView({ block: 'nearest', inline: 'nearest' });
</script>
<?php endif; ?>
</body>
</html>
