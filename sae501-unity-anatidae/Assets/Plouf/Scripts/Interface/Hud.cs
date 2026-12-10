using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Plouf
{
    /// <summary>
    /// L'écran d'un joueur pendant la course : place, tour, chrono, perles, capacité et ulti, mini-carte et messages.
    /// Construit par code dans la zone d'écran de sa caméra (plein écran, ou une moitié en écran partagé).
    /// </summary>
    public class Hud : MonoBehaviour
    {
        public Coureur Coureur { get; private set; }

        Canvas canevas;
        RectTransform zone;
        TMP_Text rang, tour, chrono, perles, message, alerte;
        RectTransform carte;
        RectTransform[] points;
        Vector2 carteMin, carteMax;
        float tailleCarte;
        float messageJusqua;
        float echelle = 1f;
        Capacite capacite;
        Image capaJauge, ultiJauge;
        TMP_Text capaTexte, ultiTexte;
        int ultisAffiches = -1;

        void Awake()
        {
            canevas = Ui.Canevas("HUD", transform, 1);
            canevas.gameObject.SetActive(false);
        }

        public void Cacher()
        {
            Coureur = null;
            canevas.gameObject.SetActive(false);
        }

        /// <summary>Affiche le HUD de ce coureur dans la zone d'écran donnée (coordonnées de viewport).</summary>
        public void Afficher(Coureur coureur, Rect ecran, int joueur)
        {
            Coureur = coureur;
            canevas.gameObject.SetActive(true);
            foreach (Transform enfant in canevas.transform) Destroy(enfant.gameObject);
            echelle = ecran.height < 0.9f ? 0.6f : 1f;
            zone = Ui.Rect("Zone", canevas.transform, Vector2.zero, Vector2.zero, Vector2.zero);
            zone.anchorMin = ecran.min;
            zone.anchorMax = ecran.max;
            zone.sizeDelta = Vector2.zero;
            Construire(joueur);
        }

        Vector2 V(float x, float y) => new Vector2(x, y) * echelle;

        void Construire(int joueur)
        {
            var fond = Ui.Alpha(Ui.Indigo, 0.65f);
            // place (en haut à gauche)
            Ui.Panneau(zone, new Vector2(0, 1), V(30, -26), V(250, 150), fond);
            rang = Ui.Texte(zone, "6", 130 * echelle, Ui.Jaune, new Vector2(0, 1), V(50, -20), V(220, 160), TextAlignmentOptions.TopLeft, 0.25f);
            var badge = Ui.Panneau(zone, new Vector2(0, 1), V(30, -186), V(96, 48), joueur == 0 ? Ui.Jaune : Ui.Cyan);
            Ui.Texte(badge.transform, joueur == 0 ? "J1" : "J2", 30 * echelle, Ui.Indigo, new Vector2(0.5f, 0.5f), Vector2.zero, V(96, 48), contour: 0f);

            // tour et chrono (en haut à droite)
            Ui.Panneau(zone, new Vector2(1, 1), V(-30, -26), V(330, 150), fond);
            tour = Ui.Texte(zone, "TOUR 1/3", 54 * echelle, Color.white, new Vector2(1, 1), V(-50, -36), V(300, 64), TextAlignmentOptions.Right);
            chrono = Ui.Texte(zone, "00:00.00", 48 * echelle, Ui.CyanClair, new Vector2(1, 1), V(-50, -100), V(300, 60), TextAlignmentOptions.Right);

            // perles (en bas à gauche)
            Ui.Panneau(zone, new Vector2(0, 0), V(30, 26), V(250, 100), fond);
            var perle = Ui.Panneau(zone, new Vector2(0, 0), V(48, 40), V(72, 72), new Color(1f, 0.95f, 0.98f), Ui.Rond);
            perle.gameObject.AddComponent<Outline>().effectColor = Ui.Indigo;
            perles = Ui.Texte(zone, "x 0", 60 * echelle, Color.white, new Vector2(0, 0), V(134, 36), V(150, 80), TextAlignmentOptions.Left);

            // capacité (B5) et ulti (B6), en bas au milieu (il n'y a plus de turbo)
            capacite = Coureur != null ? Coureur.GetComponent<Capacite>() : null;
            ultisAffiches = -1;
            if (capacite != null)
            {
                capaJauge = PetiteJauge(-175, $"B5 · {capacite.NomCapacite}", Ui.Jaune, out capaTexte);
                ultiJauge = PetiteJauge(175, $"B6 · {capacite.NomUlti}", Ui.Rose, out ultiTexte);
            }

            // mini-carte (en bas à droite)
            tailleCarte = 280 * echelle;
            Ui.Panneau(zone, new Vector2(1, 0), V(-30, 26), V(320, 320), fond);
            carte = Ui.Rect("Carte", zone, new Vector2(1, 0), V(-50, 46), new Vector2(tailleCarte, tailleCarte));
            var image = carte.gameObject.AddComponent<RawImage>();
            image.texture = DessinerCarte();
            image.raycastTarget = false;
            var course = Course.Instance;
            points = new RectTransform[course.coureurs.Length];
            for (int i = 0; i < points.Length; i++)
            {
                var c = course.coureurs[i];
                bool moi = c == Coureur;
                var p = Ui.Panneau(carte, new Vector2(0, 0), Vector2.zero, V(moi ? 26 : 18, moi ? 26 : 18), c.couleur, Ui.Rond);
                var bord = p.gameObject.AddComponent<Outline>();
                bord.effectColor = moi ? Ui.Jaune : Ui.Indigo;
                bord.effectDistance = new Vector2(2, -2);
                p.rectTransform.pivot = new Vector2(0.5f, 0.5f);
                points[i] = p.rectTransform;
            }
            if (Coureur != null) points[System.Array.IndexOf(course.coureurs, Coureur)].SetAsLastSibling();

            // messages
            message = Ui.Texte(zone, "", 120 * echelle, Ui.Jaune, new Vector2(0.5f, 0.5f), V(0, 140), V(1400, 180), contour: 0.3f);
            alerte = Ui.Texte(zone, "", 64 * echelle, Ui.Rose, new Vector2(0.5f, 0.5f), V(0, 20), V(1200, 100), contour: 0.3f);
        }

        Image PetiteJauge(float x, string texte, Color couleur, out TMP_Text etiquette)
        {
            Ui.Panneau(zone, new Vector2(0.5f, 0), V(x, 26), V(320, 92), Ui.Alpha(Ui.Indigo, 0.65f));
            etiquette = Ui.Texte(zone, texte, 34 * echelle, couleur, new Vector2(0.5f, 0), V(x, 62), V(310, 48));
            Ui.Panneau(zone, new Vector2(0.5f, 0), V(x, 40), V(280, 18), Ui.Alpha(Color.white, 0.2f));
            var plein = Ui.Panneau(zone, new Vector2(0.5f, 0), V(x - 140, 40), V(280, 18), couleur);
            plein.rectTransform.pivot = new Vector2(0f, 0f);
            plein.rectTransform.anchoredPosition = V(x - 140, 40);
            return plein;
        }

        static void Remplir(Image jauge, TMP_Text etiquette, float valeur, Color couleur)
        {
            jauge.rectTransform.localScale = new Vector3(Mathf.Max(0.001f, valeur), 1f, 1f);
            bool prete = valeur >= 1f;
            var c = prete ? Color.Lerp(couleur, Color.white, Mathf.PingPong(Time.time * 3f, 0.6f)) : Ui.Alpha(couleur, 0.55f);
            jauge.color = c;
            etiquette.color = prete ? couleur : Ui.Alpha(couleur, 0.6f);
        }

        Texture2D DessinerCarte()
        {
            var piste = Piste.Instance;
            const int taille = 256;
            carteMin = new Vector2(float.MaxValue, float.MaxValue);
            carteMax = new Vector2(float.MinValue, float.MinValue);
            foreach (var p in piste.Points)
            {
                carteMin = Vector2.Min(carteMin, new Vector2(p.x, p.z));
                carteMax = Vector2.Max(carteMax, new Vector2(p.x, p.z));
            }
            float marge = 14f;
            float cote = Mathf.Max(carteMax.x - carteMin.x, carteMax.y - carteMin.y) + 2 * marge;
            var milieu = (carteMin + carteMax) / 2f;
            carteMin = milieu - Vector2.one * cote / 2f;
            carteMax = milieu + Vector2.one * cote / 2f;

            var tex = new Texture2D(taille, taille, TextureFormat.RGBA32, false);
            var pixels = new Color32[taille * taille];
            void Tampon(Vector2 c, float r, Color32 couleur)
            {
                int x0 = Mathf.FloorToInt(c.x - r), x1 = Mathf.CeilToInt(c.x + r);
                int y0 = Mathf.FloorToInt(c.y - r), y1 = Mathf.CeilToInt(c.y + r);
                for (int y = Mathf.Max(0, y0); y <= Mathf.Min(taille - 1, y1); y++)
                    for (int x = Mathf.Max(0, x0); x <= Mathf.Min(taille - 1, x1); x++)
                        if ((new Vector2(x, y) - c).sqrMagnitude <= r * r) pixels[y * taille + x] = couleur;
            }
            for (int passe = 0; passe < 2; passe++)
                for (int i = 0; i < piste.Points.Length; i += 2)
                {
                    var p = piste.Points[i];
                    var c = (new Vector2(p.x, p.z) - carteMin) / (carteMax - carteMin) * taille;
                    // sous l'eau en violet, à la surface en turquoise
                    var couleur = passe == 0 ? new Color32(255, 255, 255, 255) : (p.y > -1.5f ? new Color32(46, 230, 224, 255) : new Color32(123, 107, 224, 255));
                    Tampon(c, passe == 0 ? 8f : 5f, couleur);
                }
            tex.SetPixels32(pixels);
            tex.Apply();
            return tex;
        }

        public void Message(string texte, float duree = 1.4f)
        {
            if (message == null) return;
            message.text = texte;
            messageJusqua = Time.time + duree;
        }

        void Update()
        {
            if (Coureur == null || zone == null) return;
            var course = Course.Instance;
            int n = course.coureurs.Length;
            rang.text = $"{Coureur.Rang}<size=45%>{(Coureur.Rang == 1 ? "er" : "e")}  /{n}</size>";
            tour.text = $"TOUR {Mathf.Clamp(Coureur.Tour, 1, course.nbTours)}/{course.nbTours}";
            chrono.text = Ui.Chrono(Coureur.Fini ? Coureur.TempsArrivee : course.Chrono);
            perles.text = $"x {Coureur.Perles}";

            if (capacite != null)
            {
                Remplir(capaJauge, capaTexte, capacite.Recharge01, Ui.Jaune);
                // l'ulti se charge avec les perles ; entre parenthèses, combien il en reste pour la course
                if (capacite.UltisRestants != ultisAffiches)
                {
                    ultisAffiches = capacite.UltisRestants;
                    ultiTexte.text = $"B6 · {capacite.NomUlti} ({ultisAffiches})";
                }
                Remplir(ultiJauge, ultiTexte, ultisAffiches > 0 ? capacite.Ulti01 : 0f, ultisAffiches > 0 ? Ui.Rose : Color.gray);
            }

            for (int i = 0; i < n; i++)
            {
                var p = course.coureurs[i].transform.position;
                var c = (new Vector2(p.x, p.z) - carteMin) / (carteMax - carteMin) * tailleCarte;
                points[i].anchoredPosition = c;
            }

            if (course.Etat == EtatCourse.Decompte)
            {
                message.text = Mathf.CeilToInt(course.Decompte).ToString();
                messageJusqua = Time.time + 0.2f;
            }
            float reste = messageJusqua - Time.time;
            message.alpha = Mathf.Clamp01(reste * 3f);
            message.transform.localScale = Vector3.one * (1f + Mathf.Clamp01(reste - 1f) * 0.3f);

            alerte.text = Coureur.Fini ? "" : Coureur.EnRepechage ? "REPÊCHÉ !" : Coureur.MauvaisSens ? "MAUVAIS SENS !"
                        : Coureur.HorsPiste ? "HORS PISTE" : "";
        }
    }
}
