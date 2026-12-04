using System.Collections.Generic;
using System.Globalization;
using System.Text;
using TMPro;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace Plouf
{
    /// <summary>Écran titre et écran des résultats (le choix des persos est dans SelectionPersos).</summary>
    public class Menus : MonoBehaviour
    {
        /// <summary>Formulaire d'avis des joueurs (site de gestion) ; le QR code des résultats y mène avec la partie jouée.</summary>
        public const string AdresseAvis = "https://gestion.sae501.lbalocchi.fr/retours/";
        /// <summary>Code du circuit joué, pour le QR code des avis et l'API des parties : le nom du JSON de la piste
        /// avec des tirets (volcan_plouf → volcan-plouf, tout_a_l_egout, aquarium_englouti). Le site doit le connaître
        /// (CIRCUITS dans web/api/lib.php et web/retours/retours.js), sinon il refuse la partie.</summary>
        public static string CircuitAvis
        {
            get
            {
                var piste = Piste.Instance;
                return piste != null && piste.fichier != null ? piste.fichier.name.Replace('_', '-') : "volcan-plouf";
            }
        }

        Canvas canevas;
        GameObject titre;
        GameObject resultats;
        TMP_Text grosTitre, invite, circuit;
        RectTransform bandeauMessage;   // message de l'admin (Reglages.message_titre), au milieu de l'écran titre
        TMP_Text texteMessage;
        TMP_Text[] lignes;
        TMP_Text scores, rejouer;

        // une carte « Ton avis ? » avec un QR code par joueur
        class CarteAvis
        {
            public RectTransform boite;
            public bool visible;
            public Image fond;
            public RawImage qr;
            public TMP_Text joueur, legende;
        }
        readonly CarteAvis[] cartesAvis = new CarteAvis[2];
        readonly Texture2D[] texturesAvis = new Texture2D[2];

        // bandeau « entre ton nom » pendant la saisie Anatidae (qui est au-dessus de ce canevas)
        GameObject bandeauNom;
        TMP_Text texteNom;
        GameObject classement, fondSaisie;

        void Awake()
        {
            // sous l'interface Anatidae (saisie du pseudo), au-dessus des HUD
            canevas = Ui.Canevas("Menus", transform, 5);
            ConstruireTitre();
            ConstruireResultats();
            Cacher();
        }

        void ConstruireTitre()
        {
            titre = Ui.Rect("Titre", canevas.transform, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1920, 1080)).gameObject;
            var t = titre.transform;
            Ui.Panneau(t, new Vector2(0.5f, 1f), new Vector2(0, -20), new Vector2(1700, 380), Ui.Alpha(Ui.Indigo, 0.6f));
            grosTitre = Ui.Texte(t, "BLOUB BLOUB RACING", 128, Ui.Jaune, new Vector2(0.5f, 1f), new Vector2(0, -40), new Vector2(1600, 200), contour: 0.3f);
            Ui.Texte(t, "La course en scooter sous-marin, sous l'eau... et dessus !", 46, Color.white, new Vector2(0.5f, 1f), new Vector2(0, -230), new Vector2(1600, 70));
            // le circuit de cette scène ; stick gauche / droite pour passer à un autre (Course charge sa scène)
            circuit = Ui.Texte(t, "", 50, Ui.CyanClair, new Vector2(0.5f, 1f), new Vector2(0, -305), new Vector2(1600, 80), contour: 0.25f);

            // message écrit dans l'admin (« Tournoi vendredi à 14 h ! ») : bandeau jaune sous le titre, caché s'il est vide
            bandeauMessage = Ui.Rect("Message", t, new Vector2(0.5f, 1f), new Vector2(0, -470), new Vector2(1400, 96));
            Ui.Panneau(bandeauMessage, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1400, 96), Ui.Jaune);
            texteMessage = Ui.Texte(bandeauMessage, "", 50, Ui.Indigo, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1340, 86), contour: 0f);
            texteMessage.richText = false;   // texte tapé dans l'admin : pas de balises
            texteMessage.enableAutoSizing = true;
            texteMessage.fontSizeMin = 28;
            texteMessage.fontSizeMax = 50;
            bandeauMessage.gameObject.SetActive(false);

            Ui.Panneau(t, new Vector2(0.5f, 0f), new Vector2(0, 40), new Vector2(1500, 250), Ui.Alpha(Ui.Indigo, 0.75f));
            invite = Ui.Texte(t, "Appuie sur START pour choisir ton perso !", 64, Color.white, new Vector2(0.5f, 0f), new Vector2(0, 150), new Vector2(1400, 90), contour: 0.3f);
            Ui.Texte(t, "Stick : diriger, monter et plonger   ·   B1 : accélérer   ·   B2 : freiner   ·   B4 : se replacer   ·   B5 : capacité   ·   B6 : ulti",
                24, Ui.CyanClair, new Vector2(0.5f, 0f), new Vector2(0, 82), new Vector2(1800, 50), contour: 0f);
            Ui.Texte(t, "START J2 : jouer à deux (écran partagé)",
                28, Ui.Alpha(Color.white, 0.8f), new Vector2(0.5f, 0f), new Vector2(0, 46), new Vector2(1480, 44), contour: 0f);
        }

        void ConstruireResultats()
        {
            resultats = Ui.Rect("Resultats", canevas.transform, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1920, 1080)).gameObject;
            // le classement, décalé à gauche pour laisser la place aux QR codes à droite
            var t = Ui.Rect("Classement", resultats.transform, new Vector2(0.5f, 0.5f), new Vector2(-180, 0), new Vector2(1100, 860));
            classement = t.gameObject;
            Ui.Panneau(t, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1100, 860), Ui.Alpha(Ui.Indigo, 0.88f));
            Ui.Texte(t, "ARRIVÉE !", 110, Ui.Jaune, new Vector2(0.5f, 1f), new Vector2(0, -20), new Vector2(1000, 140), contour: 0.3f);
            lignes = new TMP_Text[6];
            for (int i = 0; i < lignes.Length; i++)
                lignes[i] = Ui.Texte(t, "", 46, Color.white, new Vector2(0.5f, 1f), new Vector2(0, -170 - i * 74), new Vector2(980, 70),
                    TextAlignmentOptions.Left, 0.2f);
            scores = Ui.Texte(t, "", 48, Ui.Jaune, new Vector2(0.5f, 0f), new Vector2(0, 110), new Vector2(1000, 70));
            rejouer = Ui.Texte(t, "START pour rejouer", 42, Color.white, new Vector2(0.5f, 0f), new Vector2(0, 36), new Vector2(1000, 60));

            for (int j = 0; j < cartesAvis.Length; j++)
                cartesAvis[j] = ConstruireCarteAvis(resultats.transform, j);

            // fond sombre derrière la saisie Anatidae (son texte blanc se lit mal sur le décor)
            var fond = Ui.Rect("Fond saisie", resultats.transform, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1920, 1080)).gameObject.AddComponent<Image>();
            fond.color = Ui.Alpha(Ui.Indigo, 0.9f);
            fond.raycastTarget = false;
            fondSaisie = fond.gameObject;
            fondSaisie.SetActive(false);

            // en bas de l'écran, sous la saisie Anatidae (elle occupe le milieu, de 260 à 820 px du haut)
            var bandeau = Ui.Rect("Bandeau nom", resultats.transform, new Vector2(0.5f, 0f), new Vector2(0, 60), new Vector2(1100, 78));
            Ui.Panneau(bandeau, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1100, 78), Ui.Jaune);
            texteNom = Ui.Texte(bandeau, "", 40, Ui.Indigo, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1060, 70), contour: 0f);
            bandeauNom = bandeau.gameObject;
            bandeauNom.SetActive(false);
        }

        /// <summary>Pendant la saisie du nom (highscore Anatidae) : qui doit l'entrer. joueur = -1 en solo.</summary>
        public void MontrerSaisieNom(int joueur, string nomPerso)
        {
            texteNom.text = joueur < 0
                ? "Entre ton nom pour le classement de la borne !"
                : $"Meilleur score : J{joueur + 1} ({nomPerso}), entre ton nom !";
            bandeauNom.SetActive(true);
        }

        CarteAvis ConstruireCarteAvis(Transform parent, int j)
        {
            var carte = new CarteAvis();
            // la carte est ancrée en haut : en solo on la raccourcit (pas de pastille « J1 · … »)
            carte.boite = Ui.Rect("Avis J" + (j + 1), parent, new Vector2(0.5f, 0.5f), new Vector2(755, 0), new Vector2(340, 480));
            var b = carte.boite.transform;
            carte.fond = Ui.Panneau(b, new Vector2(0.5f, 1f), Vector2.zero, new Vector2(340, 480), Ui.Alpha(Ui.Indigo, 0.92f));
            Ui.Texte(b, "TON AVIS ?", 50, Ui.Jaune, new Vector2(0.5f, 1f), new Vector2(0, -12), new Vector2(320, 64), contour: 0.3f);
            // fond blanc arrondi (la marge blanche fait partie du QR code)
            Ui.Panneau(b, new Vector2(0.5f, 1f), new Vector2(0, -80), new Vector2(292, 292), Color.white);
            carte.qr = Ui.Rect("QR", b, new Vector2(0.5f, 1f), new Vector2(0, -88), new Vector2(276, 276)).gameObject.AddComponent<RawImage>();
            carte.qr.raycastTarget = false;
            carte.legende = Ui.Texte(b, "Scanne avec ton téléphone", 21, Color.white, new Vector2(0.5f, 1f), new Vector2(0, -382),
                new Vector2(320, 32), contour: 0f);
            carte.joueur = Ui.Texte(b, "J" + (j + 1), 26, Ui.Jaune, new Vector2(0.5f, 1f), new Vector2(0, -422), new Vector2(320, 38), contour: 0.25f);
            carte.boite.gameObject.SetActive(false);
            return carte;
        }

        /// <summary>Adresse du formulaire d'avis avec la partie du joueur (lue par web/retours/retours.js).</summary>
        public static string LienAvis(Coureur c, int place, int joueurs)
        {
            var lien = new StringBuilder(AdresseAvis);
            lien.Append("?p=").Append(Code(c.nom));
            lien.Append("&c=").Append(CircuitAvis);
            lien.Append("&r=").Append(place);
            if (c.Fini) lien.Append("&t=").Append(c.TempsArrivee.ToString("0.0", CultureInfo.InvariantCulture));
            lien.Append("&j=").Append(joueurs);
            return lien.ToString();
        }

        /// <summary>« Huître » -> « huitre » : le nom du perso tel que le site l'attend.</summary>
        public static string Code(string nom)
        {
            var sb = new StringBuilder();
            foreach (char ch in nom.ToLowerInvariant().Normalize(NormalizationForm.FormD))
                if (CharUnicodeInfo.GetUnicodeCategory(ch) != UnicodeCategory.NonSpacingMark) sb.Append(ch == ' ' ? '-' : ch);
            return sb.ToString();
        }

        static Texture2D TextureQr(string texte, Texture2D existante)
        {
            bool[,] m = QrCode.Encoder(texte);
            int n = m.GetLength(0), marge = 2, taille = n + 2 * marge;
            var tex = existante != null && existante.width == taille ? existante
                : new Texture2D(taille, taille, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
            var pixels = new Color32[taille * taille];
            var noir = new Color32(26, 11, 76, 255);       // indigo du jeu : bien assez sombre pour les lecteurs
            var blanc = new Color32(255, 255, 255, 255);
            for (int y = 0; y < taille; y++)
                for (int x = 0; x < taille; x++)
                {
                    int mx = x - marge, my = (taille - 1 - y) - marge;   // une texture se remplit par le bas
                    bool estNoir = mx >= 0 && my >= 0 && mx < n && my < n && m[my, mx];
                    pixels[y * taille + x] = estNoir ? noir : blanc;
                }
            tex.SetPixels32(pixels);
            tex.Apply();
            return tex;
        }

        void AfficherAvis(List<Coureur> classement)
        {
            var joueurs = new List<Coureur>();
            foreach (var c in classement) if (c.EstJoueur) joueurs.Add(c);
            joueurs.Sort((a, b) => a.Joueur.CompareTo(b.Joueur));
            for (int j = 0; j < cartesAvis.Length; j++)
            {
                var carte = cartesAvis[j];
                bool visible = j < joueurs.Count && Reglages.V.qr_avis;   // le QR code peut être coupé depuis l'admin
                carte.visible = visible;
                carte.boite.gameObject.SetActive(visible);
                if (!visible) continue;
                var c = joueurs[j];
                string lien = LienAvis(c, classement.IndexOf(c) + 1, joueurs.Count);
                texturesAvis[j] = TextureQr(lien, texturesAvis[j]);
                carte.qr.texture = texturesAvis[j];
                // seul : la carte au milieu à droite, sans pastille ; à deux : J1 en haut, J2 en bas
                bool duo = joueurs.Count > 1;
                float hauteur = duo ? 480 : 430;
                carte.fond.rectTransform.sizeDelta = new Vector2(340, hauteur);
                carte.boite.sizeDelta = new Vector2(340, hauteur);
                carte.boite.anchoredPosition = new Vector2(755, duo ? (j == 0 ? 250 : -250) : 0);
                carte.joueur.gameObject.SetActive(duo);
                carte.joueur.text = $"J{c.Joueur + 1} · {c.nom}";
                carte.joueur.color = c.Joueur == 0 ? Ui.Jaune : Ui.Cyan;   // mêmes couleurs que J1 / J2 dans le classement
            }
        }

        public void Cacher()
        {
            titre.SetActive(false);
            resultats.SetActive(false);
            if (bandeauNom != null) bandeauNom.SetActive(false);
            if (fondSaisie != null) fondSaisie.SetActive(false);
        }

        public void AfficherTitre()
        {
            titre.SetActive(true);
            resultats.SetActive(false);
            var piste = Piste.Instance;
            string nom = piste != null && piste.Donnees != null ? piste.Donnees.nom : "";
            circuit.text = SceneManager.sceneCountInBuildSettings > 1
                ? $"«  CIRCUIT : {nom}  »   <size=60%><color=#FFFFFFAA>stick gauche / droite : changer</color></size>"
                : $"CIRCUIT : {nom}";
            string message = Reglages.V.message_titre;
            texteMessage.text = message ?? "";
            bandeauMessage.gameObject.SetActive(!string.IsNullOrWhiteSpace(message));
        }

        public void AfficherResultats(List<Coureur> classement, string texteScores)
        {
            titre.SetActive(false);
            resultats.SetActive(true);
            this.classement.SetActive(true);   // le panneau (le paramètre du même nom est la liste des coureurs)
            // décalé à gauche pour les QR codes ; centré quand l'admin les a coupés
            ((RectTransform)this.classement.transform).anchoredPosition = new Vector2(Reglages.V.qr_avis ? -180 : 0, 0);
            for (int i = 0; i < lignes.Length; i++)
            {
                if (i >= classement.Count) { lignes[i].text = ""; continue; }
                var c = classement[i];
                string temps = c.Fini ? Ui.Chrono(c.TempsArrivee) : "en course";
                string qui = c.EstJoueur ? $"  <color=#{ColorUtility.ToHtmlStringRGB(c.Joueur == 0 ? Ui.Jaune : Ui.Cyan)}>J{c.Joueur + 1}</color>" : "";
                lignes[i].text = $"<color=#FFE500>{i + 1}</color>   {c.nom}{qui}<pos=52%>{temps}<pos=78%>{c.Perles} perles";
                lignes[i].color = c.EstJoueur ? Color.white : Ui.Alpha(Color.white, 0.75f);
            }
            scores.text = texteScores;
            AfficherAvis(classement);
        }

        void Update()
        {
            if (titre.activeSelf)
            {
                invite.alpha = 0.55f + 0.45f * Mathf.Abs(Mathf.Sin(Time.time * 2.5f));
                grosTitre.transform.localScale = Vector3.one * (1f + 0.03f * Mathf.Sin(Time.time * 1.7f));
                if (bandeauMessage.gameObject.activeSelf)
                    bandeauMessage.localRotation = Quaternion.Euler(0f, 0f, 1.5f * Mathf.Sin(Time.time * 2.1f));
            }
            if (resultats.activeSelf)
            {
                bool saisie = Anatidae.HighscoreManager.IsHighscoreInputScreenShown;
                if (bandeauNom.activeSelf && !saisie) bandeauNom.SetActive(false);
                // pendant la saisie du nom, l'écran est à elle ; le classement et les QR codes reviennent après
                if (classement.activeSelf == saisie)
                {
                    classement.SetActive(!saisie);
                    fondSaisie.SetActive(saisie);
                    foreach (var carte in cartesAvis) carte.boite.gameObject.SetActive(!saisie && carte.qr.texture != null && carte.visible);
                }
                // tant que le nom n'est pas entré, START / B1 servent à la saisie, pas à rejouer
                rejouer.alpha = saisie ? 0f : 0.55f + 0.45f * Mathf.Abs(Mathf.Sin(Time.time * 2.5f));
            }
        }
    }
}
