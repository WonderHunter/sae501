<?php
// /admin : lire les avis, voir les stats, exporter en CSV. Protégé par le mot de passe de config.php.
declare(strict_types=1);
require __DIR__ . '/../api/lib.php';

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

// connexion / déconnexion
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

// export CSV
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
    fputcsv($sortie, ['partie', 'date', 'circuit', 'tours', 'joueurs', 'nom', 'nom_joueur', 'meilleur_score', 'version',
        'perso', 'joueur', 'place', 'temps', 'perles', 'score'], ';');
    $q = base()->query('SELECT p.id, p.cree_le, p.circuit, p.tours, p.joueurs, p.nom, p.nom_joueur, p.meilleur_score, p.version,
        r.perso, r.joueur, r.place, r.temps, r.perles, r.score FROM parties p JOIN resultats r ON r.partie_id = p.id ORDER BY p.id, r.place');
    foreach ($q as $ligne) {
        fputcsv($sortie, $ligne, ';');
    }
    exit;
}

$stats = $avis = $par_perso = $parties = $persos_course = $meilleurs = [];
if ($connecte) {
    $parties = base()->query('SELECT COUNT(*) AS total, SUM(joueurs = 2) AS duo, SUM(nom IS NOT NULL) AS avec_nom,
        ROUND(AVG(meilleur_score)) AS score_moyen FROM parties')->fetch();
    // par perso : combien de fois choisi par un joueur, victoires, place et temps moyens (joueurs et ordinateur)
    $persos_course = base()->query('SELECT perso, SUM(joueur IS NOT NULL) AS choisi, SUM(place = 1) AS victoires,
        ROUND(AVG(place), 2) AS place_moy, ROUND(AVG(temps), 1) AS temps_moy, COUNT(*) AS courses
        FROM resultats GROUP BY perso ORDER BY choisi DESC, victoires DESC')->fetchAll();
    $meilleurs = base()->query('SELECT nom, MAX(meilleur_score) AS score, COUNT(*) AS n FROM parties
        WHERE nom IS NOT NULL GROUP BY nom ORDER BY score DESC LIMIT 10')->fetchAll();
    $stats = base()->query('SELECT COUNT(*) AS total, ROUND(AVG(note), 2) AS moyenne,
        SUM(rejouer = \'oui\') AS oui, SUM(rejouer IS NOT NULL) AS repondu FROM retours')->fetch();
    $par_perso = base()->query('SELECT perso_prefere AS perso, COUNT(*) AS n FROM retours
        WHERE perso_prefere IS NOT NULL GROUP BY perso_prefere ORDER BY n DESC')->fetchAll();
    $avis = base()->query('SELECT * FROM retours ORDER BY id DESC LIMIT 200')->fetchAll();
}
?>
<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex, nofollow">
  <title>Tableau de bord · Bloub Bloub Racing</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=Nunito:wght@800;900&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="../retours/retours.css">
  <link rel="stylesheet" href="admin.css">
</head>
<body>
<main class="page page-large">
  <header class="entete">
    <h1 class="titre">Bloub Bloub Racing</h1>
    <p class="sous-titre">Parties jouées sur la borne et avis des joueurs</p>
  </header>

<?php if (!$connecte): ?>
  <form class="carte connexion" method="post">
    <input type="hidden" name="jeton" value="<?= h($jeton) ?>">
    <label class="question" for="mot_de_passe">Mot de passe</label>
    <input type="password" id="mot_de_passe" name="mot_de_passe" autocomplete="current-password" required autofocus>
    <?php if ($erreur): ?><p class="erreur" role="alert"><?= h($erreur) ?></p><?php endif; ?>
    <button class="bouton" type="submit">Entrer</button>
  </form>
<?php else: ?>
  <h2 class="titre titre-section titre-premier">Parties sur la borne</h2>
  <section class="chiffres" aria-label="Parties en chiffres">
    <div class="carte chiffre"><b><?= (int) $parties['total'] ?></b><span>parties</span></div>
    <div class="carte chiffre"><b><?= $parties['total'] ? round(100 * $parties['duo'] / $parties['total']) . '&nbsp;%' : '–' ?></b><span>à 2 joueurs</span></div>
    <div class="carte chiffre"><b><?= $parties['score_moyen'] !== null ? (int) $parties['score_moyen'] : '–' ?></b><span>meilleur score moyen</span></div>
  </section>

  <?php if ($persos_course): ?>
  <section class="carte">
    <h2 class="question">Les persos en course</h2>
    <div class="tableau-defile">
      <table class="tableau">
        <thead><tr><th scope="col">Perso</th><th scope="col">Choisi</th><th scope="col">Victoires</th><th scope="col">Place moy.</th><th scope="col">Temps moy.</th></tr></thead>
        <tbody>
        <?php foreach ($persos_course as $p): ?>
          <tr>
            <th scope="row"><img src="../assets/persos/<?= h($p['perso']) ?>.webp" alt="" width="32" height="32"> <?= h(PERSOS[$p['perso']] ?? $p['perso']) ?></th>
            <td><?= (int) $p['choisi'] ?></td>
            <td><?= (int) $p['victoires'] ?> / <?= (int) $p['courses'] ?></td>
            <td><?= h(str_replace('.', ',', (string) $p['place_moy'])) ?></td>
            <td><?= $p['temps_moy'] !== null ? h(str_replace('.', ',', (string) $p['temps_moy'])) . '&nbsp;s' : '–' ?></td>
          </tr>
        <?php endforeach; ?>
        </tbody>
      </table>
    </div>
    <p class="aide">« Choisi » : par un joueur. Victoires, place et temps comptent aussi les courses pilotées par l'ordinateur.</p>
  </section>
  <?php endif; ?>

  <?php if ($meilleurs): ?>
  <section class="carte">
    <h2 class="question">Meilleurs scores (noms saisis)</h2>
    <ol class="classement-noms">
      <?php foreach ($meilleurs as $m): ?><li><b><?= h($m['nom']) ?></b> <span><?= (int) $m['score'] ?> pts · <?= (int) $m['n'] ?> partie<?= $m['n'] > 1 ? 's' : '' ?></span></li><?php endforeach; ?>
    </ol>
  </section>
  <?php endif; ?>

  <h2 class="titre titre-section">Avis des joueurs</h2>
  <section class="chiffres" aria-label="Avis en chiffres">
    <div class="carte chiffre"><b><?= (int) $stats['total'] ?></b><span>avis</span></div>
    <div class="carte chiffre"><b><?= $stats['moyenne'] !== null ? h(str_replace('.', ',', (string) $stats['moyenne'])) : '–' ?></b><span>note moyenne / 5</span></div>
    <div class="carte chiffre"><b><?= $stats['repondu'] ? round(100 * $stats['oui'] / $stats['repondu']) . '&nbsp;%' : '–' ?></b><span>rejoueraient</span></div>
  </section>

  <?php if ($par_perso): ?>
  <section class="carte">
    <h2 class="question">Persos préférés</h2>
    <ul class="barres">
      <?php $max = max(array_column($par_perso, 'n')); foreach ($par_perso as $p): ?>
      <li>
        <img src="../assets/persos/<?= h($p['perso']) ?>.webp" alt="" width="40" height="40">
        <span class="barre-nom"><?= h(PERSOS[$p['perso']] ?? $p['perso']) ?></span>
        <span class="barre"><span style="width: <?= round(100 * $p['n'] / $max) ?>%"></span></span>
        <b><?= (int) $p['n'] ?></b>
      </li>
      <?php endforeach; ?>
    </ul>
  </section>
  <?php endif; ?>

  <div class="actions">
    <a class="bouton bouton-secondaire" href="?export=parties">Parties en CSV</a>
    <a class="bouton bouton-secondaire" href="?export=csv">Avis en CSV</a>
    <form method="post"><input type="hidden" name="jeton" value="<?= h($jeton) ?>"><button class="bouton bouton-discret" name="sortir" value="1">Se déconnecter</button></form>
  </div>

  <section class="liste" aria-label="Derniers avis">
    <?php if (!$avis): ?><p class="carte vide">Aucun avis pour l'instant. Le QR code de la borne attend ses premiers joueurs&nbsp;!</p><?php endif; ?>
    <?php foreach ($avis as $a): ?>
    <article class="carte avis note-<?= (int) $a['note'] ?>">
      <header>
        <span class="pastille-note"><?= (int) $a['note'] ?>/5 · <?= h(NOTES[(int) $a['note']]) ?></span>
        <span class="avis-qui"><?= $a['pseudo'] ? h($a['pseudo']) : 'Anonyme' ?> · <time datetime="<?= h($a['cree_le']) ?>"><?= h(date('d/m H:i', strtotime($a['cree_le']))) ?></time></span>
      </header>
      <?php if ($a['rire']): ?><p><b>A ri&nbsp;:</b> <?= nl2br(h($a['rire'])) ?></p><?php endif; ?>
      <?php if ($a['enerve']): ?><p><b>Énervé par&nbsp;:</b> <?= nl2br(h($a['enerve'])) ?></p><?php endif; ?>
      <p class="avis-meta">
        <?= $a['perso_prefere'] ? 'Préféré : ' . h(PERSOS[$a['perso_prefere']] ?? '') : '' ?>
        <?= $a['rejouer'] ? ' · Rejouerait : ' . h(REJOUER[$a['rejouer']] ?? '') : '' ?>
        <?= $a['perso_joue'] ? ' · A joué ' . h(PERSOS[$a['perso_joue']] ?? '') : '' ?>
        <?= $a['place'] ? ' · ' . ((int) $a['place'] === 1 ? '1er' : (int) $a['place'] . 'e') : '' ?>
        <?= $a['circuit'] ? ' · ' . h(CIRCUITS[$a['circuit']] ?? '') : '' ?>
      </p>
    </article>
    <?php endforeach; ?>
  </section>
<?php endif; ?>
</main>
</body>
</html>
