using System.Collections.Generic;
using TMPro;
using UnityEngine;

namespace Plouf
{
    /// <summary>Écran titre et écran des résultats (le choix des persos est dans SelectionPersos).</summary>
    public class Menus : MonoBehaviour
    {
        Canvas canevas;
        GameObject titre;
        GameObject resultats;
        TMP_Text grosTitre, invite;
        TMP_Text[] lignes;
        TMP_Text scores, rejouer;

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
            Ui.Panneau(t, new Vector2(0.5f, 1f), new Vector2(0, -20), new Vector2(1700, 300), Ui.Alpha(Ui.Indigo, 0.6f));
            grosTitre = Ui.Texte(t, "VOLCAN PLOUF", 170, Ui.Jaune, new Vector2(0.5f, 1f), new Vector2(0, -40), new Vector2(1600, 200), contour: 0.3f);
            Ui.Texte(t, "La course de seabobs sous l'eau... et dessus !", 46, Color.white, new Vector2(0.5f, 1f), new Vector2(0, -230), new Vector2(1600, 70));

            Ui.Panneau(t, new Vector2(0.5f, 0f), new Vector2(0, 40), new Vector2(1500, 250), Ui.Alpha(Ui.Indigo, 0.75f));
            invite = Ui.Texte(t, "Appuie sur START pour choisir ton perso !", 64, Color.white, new Vector2(0.5f, 0f), new Vector2(0, 150), new Vector2(1400, 90), contour: 0.3f);
            Ui.Texte(t, "Stick : diriger, monter et plonger   ·   B1 : accélérer   ·   B2 : freiner   ·   B4 : se replacer   ·   B5 : capacité   ·   B6 : ulti",
                24, Ui.CyanClair, new Vector2(0.5f, 0f), new Vector2(0, 82), new Vector2(1800, 50), contour: 0f);
            Ui.Texte(t, "START J2 : jouer à deux (écran partagé)",
                28, Ui.Alpha(Color.white, 0.8f), new Vector2(0.5f, 0f), new Vector2(0, 46), new Vector2(1480, 44), contour: 0f);
        }

        void ConstruireResultats()
        {
            resultats = Ui.Rect("Resultats", canevas.transform, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1100, 860)).gameObject;
            var t = resultats.transform;
            Ui.Panneau(t, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1100, 860), Ui.Alpha(Ui.Indigo, 0.88f));
            Ui.Texte(t, "ARRIVÉE !", 110, Ui.Jaune, new Vector2(0.5f, 1f), new Vector2(0, -20), new Vector2(1000, 140), contour: 0.3f);
            lignes = new TMP_Text[6];
            for (int i = 0; i < lignes.Length; i++)
                lignes[i] = Ui.Texte(t, "", 46, Color.white, new Vector2(0.5f, 1f), new Vector2(0, -170 - i * 74), new Vector2(980, 70),
                    TextAlignmentOptions.Left, 0.2f);
            scores = Ui.Texte(t, "", 48, Ui.Jaune, new Vector2(0.5f, 0f), new Vector2(0, 110), new Vector2(1000, 70));
            rejouer = Ui.Texte(t, "START pour rejouer", 42, Color.white, new Vector2(0.5f, 0f), new Vector2(0, 36), new Vector2(1000, 60));
        }

        public void Cacher()
        {
            titre.SetActive(false);
            resultats.SetActive(false);
        }

        public void AfficherTitre()
        {
            titre.SetActive(true);
            resultats.SetActive(false);
        }

        public void AfficherResultats(List<Coureur> classement, string texteScores)
        {
            titre.SetActive(false);
            resultats.SetActive(true);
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
        }

        void Update()
        {
            if (titre.activeSelf)
            {
                invite.alpha = 0.55f + 0.45f * Mathf.Abs(Mathf.Sin(Time.time * 2.5f));
                grosTitre.transform.localScale = Vector3.one * (1f + 0.03f * Mathf.Sin(Time.time * 1.7f));
            }
            if (resultats.activeSelf)
                rejouer.alpha = 0.55f + 0.45f * Mathf.Abs(Mathf.Sin(Time.time * 2.5f));
        }
    }
}
