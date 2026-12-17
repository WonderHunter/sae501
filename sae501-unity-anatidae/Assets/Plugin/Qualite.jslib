mergeInto(LibraryManager.library, {
  // Échelle de rendu du jeu (1 = un pixel par pixel de l'écran), réglée par Qualite.cs : Unity relit la taille
  // du canevas (taille affichée x devicePixelRatio) quand la fenêtre change de taille.
  PloufEchelle: function (echelle) {
    Module.devicePixelRatio = echelle;
    window.dispatchEvent(new Event("resize"));
  }
});
