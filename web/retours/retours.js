// Formulaire de retours · Bloub Bloub Racing
// Le QR code de la borne peut ajouter la partie jouée dans l'adresse :
//   /retours/?perso=crabe&circuit=volcan-plouf&place=2&temps=74.3&joueurs=1
//   ou en court (ce qu'envoie le jeu) : /retours/?p=crabe&c=volcan-plouf&r=2&t=74.3&j=1
(function () {
  "use strict";

  const PERSOS = {
    "poisson-globe": "Poisson-globe", "poisson-clown": "Poisson-clown", "pieuvre": "Pieuvre",
    "blobfish": "Blobfish", "crabe": "Crabe", "huitre": "Huître",
  };
  const ARTICLES = { "poisson-globe": "le ", "poisson-clown": "le ", "pieuvre": "la ", "blobfish": "le ", "crabe": "le ", "huitre": "l'" };
  const CIRCUITS = { "volcan-plouf": "Volcan Plouf", "tout-a-l-egout": "Tout à l'égout", "aquarium-englouti": "L'aquarium englouti", "recif-bonbon": "Récif Bonbon", "grand-plongeon": "Le grand plongeon" };

  const form = document.getElementById("formulaire");
  const bouton = document.getElementById("envoyer");
  const erreurEnvoi = document.getElementById("erreur-envoi");
  const blocNote = document.getElementById("bloc-note");
  const erreurNote = document.getElementById("erreur-note");
  const merci = document.getElementById("merci");

  // ---- la partie jouée, lue dans l'adresse ----
  // noms longs ou courts (le QR code du jeu utilise les courts : p, c, r, t, j)
  const p = new URLSearchParams(location.search);
  const lire = (long, court) => p.get(long) || p.get(court) || "";
  const perso = PERSOS[lire("perso", "p")] ? lire("perso", "p") : "";
  const circuit = CIRCUITS[lire("circuit", "c")] ? lire("circuit", "c") : "";
  const place = /^[1-6]$/.test(lire("place", "r")) ? lire("place", "r") : "";
  const temps = /^\d{1,4}(\.\d{1,2})?$/.test(lire("temps", "t")) ? lire("temps", "t") : "";
  const joueurs = /^[12]$/.test(lire("joueurs", "j")) ? lire("joueurs", "j") : "";
  document.getElementById("perso_joue").value = perso;
  document.getElementById("circuit").value = circuit;
  document.getElementById("place").value = place;
  document.getElementById("temps").value = temps;
  document.getElementById("joueurs").value = joueurs;

  if (perso || circuit || place) {
    const morceaux = [];
    if (place) morceaux.push(`<b>${place === "1" ? "1er" : place + "e"}</b>`);
    if (perso) morceaux.push(`avec ${ARTICLES[perso]}${PERSOS[perso].toLowerCase()}`);
    if (circuit) morceaux.push(`sur ${CIRCUITS[circuit]}`);
    if (temps) {
      const s = parseFloat(temps);
      morceaux.push(`en ${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`);
    }
    document.getElementById("partie-texte").innerHTML = "Ta partie : " + morceaux.join(" ");
    if (perso) {
      const img = document.getElementById("partie-perso");
      img.src = `../assets/promo/${perso}.webp`;
      img.alt = PERSOS[perso];
    } else {
      document.getElementById("partie-perso").remove();
    }
    document.getElementById("partie").hidden = false;
    // on propose le perso joué comme perso préféré (on peut changer)
    const choix = perso && form.querySelector(`input[name="perso_prefere"][value="${perso}"]`);
    if (choix) choix.checked = true;
  }

  // retour d'un envoi sans JavaScript (formulaire classique redirigé par l'API)
  if (p.get("merci") === "1") {
    form.hidden = true;
    merci.hidden = false;
  } else if (p.get("erreur") === "1") {
    erreurEnvoi.textContent = "L'envoi n'a pas marché. Réessaie dans un instant.";
    erreurEnvoi.hidden = false;
  }

  // ---- compteurs de caractères ----
  for (const id of ["rire", "enerve"]) {
    const champ = document.getElementById(id);
    const compte = document.querySelector(`#compte-${id} span`);
    champ.addEventListener("input", () => { compte.textContent = champ.value.length; });
  }

  // ---- la note est obligatoire : erreur juste à côté, effacée dès qu'on choisit ----
  function noteChoisie() { return form.querySelector('input[name="note"]:checked') !== null; }
  function montrerErreurNote(oui) {
    erreurNote.hidden = !oui;
    blocNote.classList.toggle("a-corriger", oui);
    blocNote.setAttribute("aria-invalid", oui ? "true" : "false");
  }
  form.addEventListener("change", (e) => {
    if (e.target.name === "note") montrerErreurNote(false);
    if (navigator.vibrate && e.target.type === "radio") navigator.vibrate(8);
  });

  // ---- envoi ----
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    erreurEnvoi.hidden = true;
    if (!noteChoisie()) {
      montrerErreurNote(true);
      blocNote.scrollIntoView({ behavior: "smooth", block: "center" });
      form.querySelector('input[name="note"]').focus({ preventScroll: true });
      return;
    }
    bouton.disabled = true;
    bouton.classList.add("envoi");
    bouton.querySelector(".bouton-texte").textContent = "Envoi…";
    try {
      const reponse = await fetch(form.action, {
        method: "POST",
        headers: { "Accept": "application/json" },
        body: new FormData(form),
      });
      const donnees = await reponse.json().catch(() => ({}));
      if (!reponse.ok || !donnees.ok) {
        throw new Error(donnees.message || "L'envoi n'a pas marché. Réessaie dans un instant.");
      }
      form.hidden = true;
      document.getElementById("partie").hidden = true;
      merci.hidden = false;
      merci.focus();
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      erreurEnvoi.textContent = err.message === "Failed to fetch"
        ? "Pas de connexion. Vérifie ton réseau et réessaie."
        : err.message;
      erreurEnvoi.hidden = false;
      bouton.disabled = false;
      bouton.classList.remove("envoi");
      bouton.querySelector(".bouton-texte").textContent = "Envoyer mon avis";
    }
  });
})();
