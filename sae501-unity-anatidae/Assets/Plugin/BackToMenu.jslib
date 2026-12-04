mergeInto(LibraryManager.library, {
  // Retour au menu de la borne Anatidae (bouton blanc, ou 60 s sans toucher aux commandes).
  // Seulement sur la borne (servie en local) : une version hébergée en ligne reste sur le jeu.
  BackToMenu: function() {
    var h = window.location.hostname;
    if (h === "localhost" || h === "127.0.0.1") window.location.href = "http://localhost:3000";
  }
});
