using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Plouf
{
    public enum EtatCourse { Titre, Selection, Decompte, Course, Arrivee }

    /// <summary>
    /// Chef d'orchestre : écran titre (les adversaires font la course en fond), écran de sélection des persos (SelectionPersos),
    /// décompte, tours, classement, arrivée, score et highscore Anatidae.
    /// </summary>
    public class Course : MonoBehaviour
    {
        public const string NomJeu = "BloubBloubRacing";   // = nom du dossier du build sur la borne (public/BloubBloubRacing/)

        public static Course Instance { get; private set; }

        public int nbTours = 3;
        public Coureur[] coureurs;
        public CameraPoursuite[] cameras = new CameraPoursuite[2];
        public Hud[] huds = new Hud[2];
        public Menus menus;
        public Material materiauParticules;

        public EtatCourse Etat { get; private set; }
        public float Chrono { get; private set; }
        public float Decompte { get; private set; }
        public int NbJoueurs { get; private set; }
        public bool AvecJoueurs => NbJoueurs > 0 && Etat != EtatCourse.Titre;
        public List<Coureur> Classement { get; } = new List<Coureur>();

        readonly int[] choix = { 0, 1 };
        bool j2Present;
        SelectionPersos selection;
        float minuteur;
        float changeCamera;
        int suiviTitre;

        void Awake()
        {
            Instance = this;
            Effets.Materiau = materiauParticules;
            Anatidae.HighscoreManager.GameName = NomJeu;
        }

        void Start()
        {
            foreach (var c in coureurs)
            {
                var coureur = c;
                coureur.Seabob.Plouf += force =>
                {
                    Effets.Gerbe(coureur.transform.position, force);
                    Sons.Joueur(coureur, "plouf", Mathf.Lerp(0.6f, 1f, force / 8f));   // jamais trop bas pour s'entendre
                };
            }
            if (Anatidae.HighscoreManager.Instance != null)
            {
                StartCoroutine(Anatidae.HighscoreManager.FetchHighscores());
                // l'interface Anatidae (saisie du nom, highscores) doit passer au-dessus de nos menus (ordre 5)
                var canevasAnatidae = Anatidae.HighscoreManager.Instance.GetComponentInParent<Canvas>(true);
                if (canevasAnatidae == null) canevasAnatidae = Anatidae.HighscoreManager.Instance.GetComponentInChildren<Canvas>(true);
                if (canevasAnatidae != null)
                {
                    var racine = canevasAnatidae.rootCanvas;
                    racine.sortingOrder = 20;
                    // le panneau du toolkit est fait en pixels pour du 1920x1080 (la borne) : même rendu dans l'éditeur
                    if (racine.GetComponent<UnityEngine.UI.CanvasScaler>() == null)
                    {
                        var echelle = racine.gameObject.AddComponent<UnityEngine.UI.CanvasScaler>();
                        echelle.uiScaleMode = UnityEngine.UI.CanvasScaler.ScaleMode.ScaleWithScreenSize;
                        echelle.referenceResolution = new Vector2(1920, 1080);
                        echelle.matchWidthOrHeight = 0.5f;
                    }
                }
            }
            selection = SelectionPersos.Creer(this);
            Reglages.Changes += ReglagesRecus;
            AllerAuTitre();
        }

        void OnDestroy() => Reglages.Changes -= ReglagesRecus;

        /// <summary>Les réglages de l'admin arrivent pendant qu'on est sur le titre ou la sélection : on les prend tout de suite.</summary>
        void ReglagesRecus()
        {
            if (Etat != EtatCourse.Titre && Etat != EtatCourse.Selection) return;   // en course : ils serviront à la prochaine
            Reglages.Appliquer(this);
            if (Etat == EtatCourse.Titre) menus.AfficherTitre();
        }

        // -----------------------------------------------------------------
        // Écran titre
        // -----------------------------------------------------------------
        public void AllerAuTitre()
        {
            Etat = EtatCourse.Titre;
            NbJoueurs = 0;
            Musique.Jouer(Musique.MorceauMenu);   // le titre et la sélection : même morceau, qui continue d'un circuit à l'autre
            // réglages de l'admin : ceux qu'on a déjà, et on redemande s'ils datent de plus d'une minute
            Reglages.Appliquer(this);
            Reglages.Charger(60f);
            foreach (var c in coureurs)
            {
                c.Joueur = -1;
                c.GetComponent<PiloteJoueur>().enabled = false;
                c.GetComponent<PiloteIA>().enabled = true;
            }
            Grille();
            foreach (var c in coureurs) c.Seabob.Bloque = false;
            Perle.ToutesRemettre();
            foreach (var h in huds) h.Cacher();
            Ecrans(1);
            suiviTitre = Random.Range(0, coureurs.Length);
            cameras[0].Suivre(coureurs[suiviTitre].transform);
            changeCamera = 10f;
            if (selection != null) selection.Fermer();
            menus.AfficherTitre();
            titreDepuis = Time.time;
        }

        float titreDepuis;

        /// <summary>Écran de sélection des persos (les adversaires continuent la course en fond).</summary>
        void OuvrirSelection(bool avecJ2)
        {
            Etat = EtatCourse.Selection;
            menus.Cacher();
            foreach (var h in huds) h.Cacher();
            Ecrans(1);
            if (avecJ2 && choix[1] == choix[0]) choix[1] = (choix[0] + 1) % coureurs.Length;
            selection.Ouvrir(choix[0], avecJ2 ? choix[1] : -1);
        }

        /// <summary>Appelé par l'écran de sélection : J1 (et J2 si j2 >= 0) ont choisi, la course commence.</summary>
        public void Demarrer(int j1, int j2)
        {
            choix[0] = j1;
            j2Present = j2 >= 0;
            if (j2Present) choix[1] = j2;
            Lancer();
        }

        // -----------------------------------------------------------------
        // Course
        // -----------------------------------------------------------------
        /// <summary>Place tout le monde derrière la ligne, deux par deux, les joueurs à l'arrière.</summary>
        void Grille()
        {
            var piste = Piste.Instance;
            var ordre = new List<Coureur>();
            foreach (var c in coureurs) if (!c.EstJoueur) ordre.Add(c);
            foreach (var c in coureurs) if (c.EstJoueur) ordre.Add(c);
            for (int i = 0; i < ordre.Count; i++)
                ordre[i].Preparer(piste.Longueur - 8f - (i / 2) * 7f, i % 2 == 0 ? -3.5f : 3.5f);
            // capacités rechargées, jauges d'ulti vides, plus personne d'étourdi ni d'invisible
            foreach (var c in coureurs)
            {
                var statut = c.GetComponent<Statut>();
                if (statut != null) statut.Reinitialiser();
                var capacite = c.GetComponent<Capacite>();
                if (capacite != null) capacite.Reinitialiser();
            }
        }

        void Lancer()
        {
            NbJoueurs = j2Present ? 2 : 1;
            Reglages.Appliquer(this);   // les derniers reçus, figés pour toute la course
            for (int i = 0; i < coureurs.Length; i++)
            {
                var c = coureurs[i];
                c.Joueur = i == choix[0] ? 0 : (j2Present && i == choix[1]) ? 1 : -1;
                c.GetComponent<PiloteIA>().enabled = !c.EstJoueur;
                var pilote = c.GetComponent<PiloteJoueur>();
                pilote.joueur = Mathf.Max(0, c.Joueur);
                pilote.enabled = c.EstJoueur;
                c.FacteurPilote = 1f;
            }
            Grille();
            foreach (var c in coureurs) c.Seabob.Bloque = true;
            Perle.ToutesRemettre();
            Chrono = 0f;
            Decompte = 3f;   // 3, 2, 1, PLOUF ! (3,99 affichait un « 4 » pendant la première seconde)
            Sons.Jouer("decompte", 1f, 0f);   // le « 3 »
            Musique.Jouer(Musique.MorceauCourse);   // fondu croisé pendant le décompte : la musique de course est là au « PLOUF ! »
            Etat = EtatCourse.Decompte;
            menus.Cacher();
            Ecrans(NbJoueurs);
            for (int j = 0; j < NbJoueurs; j++)
            {
                var joueur = coureurs[choix[j]];
                cameras[j].Suivre(joueur.transform);
                huds[j].Afficher(joueur, cameras[j].Camera.rect, j);
            }
        }

        /// <summary>Plein écran pour un joueur, écran partagé (haut / bas) pour deux.</summary>
        void Ecrans(int nombre)
        {
            cameras[1].gameObject.SetActive(nombre == 2);
            cameras[0].Camera.rect = nombre == 2 ? new Rect(0f, 0.5f, 1f, 0.5f) : new Rect(0f, 0f, 1f, 1f);
            cameras[1].Camera.rect = new Rect(0f, 0f, 1f, 0.5f);
        }

        void Update()
        {
            bool saisie = Anatidae.HighscoreManager.IsHighscoreInputScreenShown;
            switch (Etat)
            {
                case EtatCourse.Titre:
                    CameraDeFond();
                    if (saisie || Time.time - titreDepuis < 0.5f) break;
                    if (Input.GetButtonDown("P1_Start") || Input.GetButtonDown("P1_B1")) OuvrirSelection(false);
                    else if (Input.GetButtonDown("P2_Start")) OuvrirSelection(true);
                    else ChoixCircuit();
                    break;

                case EtatCourse.Selection:
                    CameraDeFond();   // l'écran de sélection gère ses commandes lui-même
                    break;

                case EtatCourse.Decompte:
                    int avant = Mathf.CeilToInt(Decompte);
                    Decompte -= Time.deltaTime;
                    if (Decompte > 0f && Mathf.CeilToInt(Decompte) != avant) Sons.Jouer("decompte", 1f, 0f);   // « 2 », « 1 »
                    if (Decompte <= 0f)
                    {
                        Sons.Jouer("depart", 1f, 0f);
                        foreach (var c in coureurs)
                        {
                            c.Seabob.Bloque = false;
                            // pas de capacité pendant les 15 premières secondes (sinon tout le monde s'en sert sur la ligne de départ)
                            var capacite = c.GetComponent<Capacite>();
                            if (capacite != null) capacite.ChargerAuDepart();
                        }
                        Etat = EtatCourse.Course;
                        for (int j = 0; j < NbJoueurs; j++) huds[j].Message("PLOUF !", 1.2f);
                    }
                    break;

                case EtatCourse.Course:
                    Chrono += Time.deltaTime;
                    MajClassement();
                    bool tousArrives = true;
                    foreach (var c in coureurs) if (c.EstJoueur && !c.Fini) tousArrives = false;
                    if (tousArrives)
                    {
                        minuteur += Time.deltaTime;
                        if (minuteur > 2.5f) Arrivee();
                    }
                    else minuteur = 0f;
                    break;

                case EtatCourse.Arrivee:
                    minuteur += Time.deltaTime;
                    MajClassement();
                    // on rejoue : retour direct au choix des persos (pratique pour les essayer tous)
                    if (!saisie && minuteur > 1.5f && (Input.GetButtonDown("P1_Start") || Input.GetButtonDown("P1_B1")))
                    {
                        AllerAuTitre();
                        OuvrirSelection(j2Present);
                    }
                    break;
            }
        }

        bool axeTenu = true;   // il faut relâcher le stick avant de changer (sinon on enchaîne les circuits en le tenant)

        /// <summary>Écran titre : stick gauche / droite pour passer au circuit d'avant ou d'après (une scène par circuit).</summary>
        void ChoixCircuit()
        {
            int n = SceneManager.sceneCountInBuildSettings;
            if (n < 2) return;
            float h = Input.GetAxisRaw("P1_Horizontal");
            if (Mathf.Abs(h) < 0.3f) axeTenu = false;
            else if (Mathf.Abs(h) > 0.6f && !axeTenu)
            {
                axeTenu = true;
                int i = SceneManager.GetActiveScene().buildIndex;
                SceneManager.LoadScene(((i + (h > 0f ? 1 : -1)) % n + n) % n);
            }
        }

        /// <summary>Sur le titre et la sélection, la caméra passe d'un adversaire à l'autre toutes les 10 s.</summary>
        void CameraDeFond()
        {
            changeCamera -= Time.deltaTime;
            if (changeCamera > 0f) return;
            suiviTitre = (suiviTitre + 1) % coureurs.Length;
            cameras[0].Suivre(coureurs[suiviTitre].transform);
            changeCamera = 10f;
        }

        public void LigneFranchie(Coureur c)
        {
            if (Etat != EtatCourse.Course || c.Fini) return;
            if (c.Tour > nbTours)
            {
                c.Arriver(Chrono);
                if (c.EstJoueur)
                {
                    Sons.Jouer("arrivee", 1f, 0f);
                    MajClassement();
                    huds[c.Joueur].Message(c.Rang == 1 ? "VICTOIRE !" : "ARRIVÉE !", 3f);
                    c.GetComponent<PiloteJoueur>().enabled = false;
                    c.GetComponent<PiloteIA>().enabled = true;  // il finit son tour tout seul
                }
            }
            else if (c.EstJoueur && c.Tour > 1)
                huds[c.Joueur].Message(c.Tour == nbTours ? "DERNIER TOUR !" : $"TOUR {c.Tour}", 1.6f);
        }

        public void Annoncer(Coureur c, string texte)
        {
            if (c.EstJoueur && Etat == EtatCourse.Course) huds[c.Joueur].Message(texte, 1f);
        }

        void MajClassement()
        {
            Classement.Clear();
            Classement.AddRange(coureurs);
            Classement.Sort((a, b) =>
            {
                if (a.Fini && b.Fini) return a.TempsArrivee.CompareTo(b.TempsArrivee);
                if (a.Fini != b.Fini) return a.Fini ? -1 : 1;
                return b.Distance.CompareTo(a.Distance);
            });
            for (int i = 0; i < Classement.Count; i++) Classement[i].Rang = i + 1;
        }

        public float DistanceMeilleurJoueur()
        {
            float meilleur = float.MinValue;
            foreach (var c in coureurs) if (c.EstJoueur) meilleur = Mathf.Max(meilleur, c.Distance);
            return meilleur;
        }

        void Arrivee()
        {
            Etat = EtatCourse.Arrivee;
            minuteur = 0f;
            MajClassement();
            var texte = new System.Text.StringBuilder();
            int meilleurScore = -1, meilleurJoueur = 0;
            for (int j = 0; j < NbJoueurs; j++)
            {
                var c = coureurs[choix[j]];
                int score = CalculerScore(c);
                if (score > meilleurScore) { meilleurScore = score; meilleurJoueur = j; }
                texte.Append(j > 0 ? "     " : "").Append($"J{j + 1} : {score} pts");
            }
            foreach (var h in huds) h.Cacher();
            menus.AfficherResultats(Classement, texte.ToString());
            EnvoyerScore(meilleurScore, meilleurJoueur);
            StartCoroutine(Statistiques.Envoyer(this, meilleurScore, meilleurJoueur));   // la partie, vers l'API du site de gestion
        }

        /// <summary>
        /// Highscore Anatidae : à chaque arrivée, le meilleur des joueurs (J1 ou J2) entre son nom (3 lettres, au stick
        /// et avec B1, J1 ou J2) et son score part au serveur de la borne. On le demande à chaque partie, même hors du
        /// top 10 et même si un nom a déjà été saisi : ce sont des données qu'on récupère (un autre joueur a pu prendre
        /// la place). Hors de la borne, l'envoi échoue sans gêner le jeu (erreur dans la console).
        /// </summary>
        void EnvoyerScore(int score, int joueur)
        {
            if (Anatidae.HighscoreManager.Instance == null) return;
            Anatidae.HighscoreManager.ShowHighscoreInput(score);
            menus.MontrerSaisieNom(NbJoueurs > 1 ? joueur : -1, coureurs[choix[joueur]].nom);
        }

        /// <summary>Points de place (1er : 6000 … 6e : 1000) + 100 par perle + bonus de temps.</summary>
        public static int CalculerScore(Coureur c)
        {
            int place = (7 - c.Rang) * 1000;
            int temps = c.Fini ? Mathf.Max(0, 3000 - Mathf.RoundToInt(c.TempsArrivee * 10f)) : 0;
            return place + c.Perles * 100 + temps;
        }
    }
}
