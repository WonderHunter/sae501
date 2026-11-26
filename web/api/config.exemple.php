<?php
// Copier ce fichier en config.php (sur le serveur seulement : config.php n'est jamais commité) et le remplir.
return [
    // Base SQLite : hors du dossier public du site (le dossier doit être accessible en écriture par Apache).
    'base' => '/var/www/bloub-donnees/retours.sqlite',

    // Webhook Discord du salon qui reçoit les nouveaux avis (Paramètres du salon > Intégrations > Webhooks).
    // Laisser vide pour ne rien envoyer.
    'webhook_discord' => '',

    // Mot de passe de la page /admin, sous forme de hash. Pour le fabriquer :
    //   php -r "echo password_hash('ton-mot-de-passe', PASSWORD_DEFAULT), PHP_EOL;"
    'admin_hash' => '',

    // Sel pour anonymiser les adresses IP de l'anti-spam (une longue chaîne au hasard) :
    //   php -r "echo bin2hex(random_bytes(24)), PHP_EOL;"
    'sel' => '',

    // Clé partagée avec le jeu pour /api/parties.php (même valeur que Statistiques.Cle dans Unity).
    // Elle est lisible dans le build WebGL : elle écarte les envois au hasard, pas un tricheur décidé.
    'cle_jeu' => 'bloub-bloub-borne',

    // Anti-spam : au plus N avis par appareil sur la fenêtre donnée (en secondes).
    'limite_avis' => 3,
    'limite_fenetre' => 600,

    // Adresse publique du site (pour le lien dans Discord).
    'site' => 'https://gestion.sae501.lbalocchi.fr',
];
