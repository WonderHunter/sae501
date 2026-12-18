using UnityEngine;
using UnityEngine.UI;

namespace Plouf
{
    /// <summary>
    /// L'écran d'un joueur pendant la course, en fausse 3D façon jouet (le style des onomatopées) :
    /// en haut à gauche les bulles des jauges (B5 compétence, B6 ulti) qui se remplissent comme de l'eau, en haut à droite
    /// le chrono, en bas à gauche le tour et les perles, en bas à droite la grosse place (1er en or, 2e en argent...),
    /// à droite la mini-carte avec la tête de chaque perso, et les messages au milieu.
    /// Les pièces et les lettres viennent de l'atlas Hud3D (crea/outils/hud.py). Construit par code dans la zone d'écran
    /// de sa caméra (plein écran, ou une moitié en écran partagé, à 60 %).
    /// </summary>
    public class Hud : MonoBehaviour
    {
        public Coureur Coureur { get; private set; }

        static readonly Color Violet = Ui.Hex("8E6BFF");
        static readonly Color Turquoise = Ui.Hex("2EE6E0");

        class Jauge
        {
            public RectTransform rt;
            public Image liquide;
            public Texte3D bouton, nom, compte;
            public Color couleur;
            public float pleineDepuis = -1f;
            public int etat = -1;
        }

        Canvas canevas;
        RectTransform zone;
        float echelle = 1f;
        Texte3D chrono, tour, perles, message, alerte;
        Image rang;
        int rangAffiche = -1;
        float rangDepuis;
        Jauge capa, ulti;
        Capacite capacite;
        int ultisAffiches = -1;
        RectTransform carte;
        Vector2 carteMin, carteMax;
        float tailleCarte;
        RectTransform[] tetes;
        Image halo;
        int moi = -1;
        string ordreTetes = "";
        float messageJusqua;
        // ce qui est affiché, pour ne réécrire le HUD que quand ça change (chaque changement le fait recalculer)
        int tourAffiche = -1, perlesAffichees = -1, centiemesAffiches = int.MinValue;
        bool rangPose;
        float echelleMessage = -1f;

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

        Image Piece(Transform parent, string nom, Vector2 ancre, Vector2 position, float hauteur, Vector2? pivot = null)
        {
            var sprite = Hud3D.Piece(nom);
            var taille = sprite != null ? sprite.rect.size * (hauteur / sprite.rect.height) : new Vector2(hauteur, hauteur);
            var image = Ui.Panneau(parent, ancre, position, taille, Color.white, sprite != null ? sprite : Ui.Rond);
            image.rectTransform.pivot = pivot ?? new Vector2(0.5f, 0.5f);
            image.rectTransform.anchoredPosition = position;
            return image;
        }

        void Construire(int joueur)
        {
            var milieu = new Vector2(0.5f, 0.5f);

            // en premier : derrière tout le reste du HUD
            if (Coureur != null) TraitsVitesse.Creer(zone, Coureur.Seabob);

            // les jauges, en haut à gauche (là où Mario a sa boîte à objets)
            capacite = Coureur != null ? Coureur.GetComponent<Capacite>() : null;
            ultisAffiches = -1;
            tourAffiche = perlesAffichees = -1;
            centiemesAffiches = int.MinValue;
            echelleMessage = -1f;
            capa = ulti = null;
            if (capacite != null)
            {
                capa = CreerJauge(V(108, -104), "bulle_capacite", "B5", capacite.NomCapacite, Ui.Jaune);
                ulti = CreerJauge(V(322, -104), "bulle_ulti", "B6", capacite.NomUlti, Ui.Rose);
                // la 2e bulle s'écarte s'il le faut pour que les deux noms ne se touchent pas (écran partagé, noms longs)
                float x = Mathf.Max(322f * echelle, 108f * echelle + (capa.nom.Largeur + ulti.nom.Largeur) / 2f + 18f * echelle);
                ulti.rt.anchoredPosition = new Vector2(x, -104f * echelle);
                ulti.compte = Texte3D.Creer(ulti.rt, milieu, V(50, -62), 30 * echelle, Ui.Rose);
            }

            // le chrono, en haut à droite
            chrono = Texte3D.Creer(zone, new Vector2(1, 1), V(-40, -78), 46 * echelle, Ui.CyanClair, Texte3D.Alignement.Droite);
            chrono.chiffresFixes = true;

            // le tour et les perles, en bas à gauche
            var mot = Texte3D.Creer(zone, Vector2.zero, V(44, 148), 30 * echelle, Ui.CyanClair);
            mot.Texte = "TOUR";
            tour = Texte3D.Creer(zone, Vector2.zero, V(44, 148) + new Vector2(mot.Largeur + 12 * echelle, 0f), 66 * echelle, Ui.Jaune);
            Piece(zone, "perle", Vector2.zero, V(40, 30), 86 * echelle, Vector2.zero);
            perles = Texte3D.Creer(zone, Vector2.zero, V(136, 50), 60 * echelle, Color.white);

            // la place, en bas à droite, et J1 / J2 au-dessus
            rang = Piece(zone, "rang_6", new Vector2(1, 0), V(-30, 22), 200 * echelle, new Vector2(1f, 0f));
            rangAffiche = -1;
            rangPose = false;
            var badge = Texte3D.Creer(zone, new Vector2(1, 0), V(-48, 240), 34 * echelle, joueur == 0 ? Ui.Jaune : Ui.Cyan, Texte3D.Alignement.Droite);
            badge.Texte = joueur == 0 ? "J1" : "J2";

            // la mini-carte, à droite, avec la tête de chaque perso
            tailleCarte = 330 * echelle;
            carte = Ui.Rect("Carte", zone, new Vector2(1f, 0.5f), V(-40, 70), new Vector2(tailleCarte, tailleCarte));
            var image = carte.gameObject.AddComponent<RawImage>();
            image.texture = DessinerCarte();
            image.raycastTarget = false;
            var course = Course.Instance;
            tetes = new RectTransform[course.coureurs.Length];
            moi = System.Array.IndexOf(course.coureurs, Coureur);
            ordreTetes = "";
            for (int i = 0; i < tetes.Length; i++)
            {
                var c = course.coureurs[i];
                var t = Ui.Rect("Tête", carte, Vector2.zero, Vector2.zero, Vector2.zero);
                float h = (i == moi ? 76 : 56) * echelle;
                var sprite = Hud3D.Piece("tete_" + Hud3D.Perso(c));
                if (i == moi)
                {
                    // un halo jaune qui bat derrière sa propre tête
                    halo = Piece(t, sprite != null ? "tete_" + Hud3D.Perso(c) : null, milieu, Vector2.zero, h * 1.25f);
                    halo.color = Ui.Jaune;
                }
                var tete = Piece(t, sprite != null ? "tete_" + Hud3D.Perso(c) : null, milieu, Vector2.zero, h);
                if (sprite == null) tete.color = c.couleur;
                tetes[i] = t;
            }

            // les messages (décompte, tour, chasse d'eau...) et les alertes
            message = Texte3D.Creer(zone, milieu, V(0, 110), 100 * echelle, Ui.Jaune, Texte3D.Alignement.Centre);
            message.entree = true;
            message.Alpha = 0f;
            alerte = Texte3D.Creer(zone, milieu, V(0, 0), 56 * echelle, Ui.Rose, Texte3D.Alignement.Centre);
            alerte.vague = 0.06f;
        }

        Jauge CreerJauge(Vector2 centre, string anneau, string bouton, string nom, Color couleur)
        {
            float d = 150 * echelle;
            var milieu = new Vector2(0.5f, 0.5f);
            var j = new Jauge { couleur = couleur };
            j.rt = Ui.Rect("Jauge", zone, new Vector2(0, 1), centre, new Vector2(d, d));
            j.rt.pivot = milieu;
            j.rt.anchoredPosition = centre;
            // l'intérieur de la bulle : vide en indigo, puis le liquide qui monte
            float dl = d * 0.63f;
            Ui.Panneau(j.rt, milieu, Vector2.zero, new Vector2(dl, dl), Ui.Alpha(Ui.Indigo, 0.6f), Ui.Rond);
            j.liquide = Ui.Panneau(j.rt, milieu, Vector2.zero, new Vector2(dl, dl), couleur, Ui.Rond);
            j.liquide.type = Image.Type.Filled;
            j.liquide.fillMethod = Image.FillMethod.Vertical;
            j.liquide.fillOrigin = (int)Image.OriginVertical.Bottom;
            Piece(j.rt, "reflet", milieu, Vector2.zero, d);
            Piece(j.rt, anneau, milieu, Vector2.zero, d);
            j.bouton = Texte3D.Creer(j.rt, milieu, new Vector2(0f, -16f * echelle), 42 * echelle, Color.white, Texte3D.Alignement.Centre);
            j.bouton.Texte = bouton;
            j.nom = Texte3D.Creer(j.rt, milieu, new Vector2(0f, -d * 0.5f - 30f * echelle), 22f * Mathf.Max(echelle, 0.75f), couleur, Texte3D.Alignement.Centre);
            j.nom.Texte = nom;
            return j;
        }

        static void MajJauge(Jauge j, float valeur, bool active)
        {
            var c = active ? j.couleur : Color.gray;
            bool pleine = active && valeur >= 1f;
            if (pleine && j.pleineDepuis < 0f) j.pleineDepuis = Time.time;
            else if (!pleine) j.pleineDepuis = -1f;
            j.liquide.fillAmount = Mathf.Clamp01(valeur);
            int etat = !active ? 0 : pleine ? 2 : 1;
            if (etat != j.etat)
            {
                j.etat = etat;
                j.bouton.vague = pleine ? 0.08f : 0f;
                j.bouton.Teinter(pleine ? Color.white : Ui.Alpha(Color.white, 0.7f));
                j.nom.Teinter(pleine ? c : Ui.Alpha(c, 0.6f));
            }
            float s = 1f;
            if (pleine)
            {
                // prête : elle gonfle d'un coup, tremblote, puis bat doucement ; le liquide brille
                float u = Time.time - j.pleineDepuis;
                s = 1f + 0.3f * Mathf.Exp(-u * 6f) * Mathf.Cos(u * 22f) + 0.04f * Mathf.Sin(Time.time * 7f);
                j.liquide.color = Color.Lerp(c, Color.white, Mathf.PingPong(Time.time * 2.5f, 0.45f));
            }
            else j.liquide.color = Ui.Alpha(c, 0.85f);
            j.rt.localScale = new Vector3(s, s, 1f);
        }

        /// <summary>La mini-carte, en fausse 3D : ombre, bord indigo, bord blanc, piste (violette sous l'eau, turquoise
        /// à la surface), reflet sur le dessus, et la ligne d'arrivée en damier.</summary>
        Texture2D DessinerCarte()
        {
            var piste = Piste.Instance;
            const int n = 512;
            carteMin = new Vector2(float.MaxValue, float.MaxValue);
            carteMax = new Vector2(float.MinValue, float.MinValue);
            foreach (var p in piste.Points)
            {
                carteMin = Vector2.Min(carteMin, new Vector2(p.x, p.z));
                carteMax = Vector2.Max(carteMax, new Vector2(p.x, p.z));
            }
            float cote = Mathf.Max(carteMax.x - carteMin.x, carteMax.y - carteMin.y) * 1.12f + 24f;
            var centre = (carteMin + carteMax) / 2f;
            carteMin = centre - Vector2.one * cote / 2f;
            carteMax = centre + Vector2.one * cote / 2f;

            var couleurs = new Color[n * n];
            var points = piste.Points;
            Vector2 Px(Vector3 p) => (new Vector2(p.x, p.z) - carteMin) / (carteMax - carteMin) * n;

            // une couche : des disques doux le long de la piste, posés par-dessus ce qui est déjà dessiné
            void Couche(float rayon, Vector2 decalage, System.Func<int, Color> couleur)
            {
                var alpha = new float[n * n];
                var teinte = new Color[n * n];
                for (int i = 0; i < points.Length; i += 2)
                {
                    var c = Px(points[i]) + decalage;
                    var col = couleur(i);
                    int x0 = Mathf.Max(0, Mathf.FloorToInt(c.x - rayon - 1)), x1 = Mathf.Min(n - 1, Mathf.CeilToInt(c.x + rayon + 1));
                    int y0 = Mathf.Max(0, Mathf.FloorToInt(c.y - rayon - 1)), y1 = Mathf.Min(n - 1, Mathf.CeilToInt(c.y + rayon + 1));
                    for (int y = y0; y <= y1; y++)
                        for (int x = x0; x <= x1; x++)
                        {
                            float a = Mathf.Clamp01(rayon - (new Vector2(x + 0.5f, y + 0.5f) - c).magnitude + 0.5f);
                            int k = y * n + x;
                            if (a > alpha[k]) { alpha[k] = a; teinte[k] = col; }
                        }
                }
                for (int k = 0; k < n * n; k++)
                {
                    float a = alpha[k] * teinte[k].a;
                    if (a <= 0f) continue;
                    var d = couleurs[k];
                    float sortie = a + d.a * (1f - a);
                    var rgb = (new Color(teinte[k].r, teinte[k].g, teinte[k].b) * a + new Color(d.r, d.g, d.b) * d.a * (1f - a)) / sortie;
                    couleurs[k] = new Color(rgb.r, rgb.g, rgb.b, sortie);
                }
            }

            var ombre = Ui.Alpha(Ui.Indigo, 0.5f);
            Couche(15f, new Vector2(6f, -9f), i => ombre);
            Couche(14f, Vector2.zero, i => Ui.Indigo);
            Couche(11.5f, Vector2.zero, i => Color.white);
            // violet sous l'eau (tuyaux pleins, faille, bassins), turquoise quand on nage à la surface
            Couche(8f, Vector2.zero, i => piste.Surface(i * piste.Pas) - points[i].y > 2f ? Violet : Turquoise);
            var reflet = Ui.Alpha(Color.white, 0.55f);
            Couche(2.4f, new Vector2(-2.5f, 3f), i => reflet);

            // la ligne d'arrivée : un damier en travers de la piste
            if (points.Length > 2)
            {
                var a = Px(points[0]);
                var dir = (Px(points[2]) - a).normalized;
                var nrm = new Vector2(-dir.y, dir.x);
                for (int cy = -2; cy < 2; cy++)
                    for (int cx = 0; cx < 2; cx++)
                    {
                        var col = (cx + cy) % 2 == 0 ? Color.white : Ui.Indigo;
                        var coin = a + nrm * (cy * 4f) + dir * (cx * 4f - 4f);
                        for (int v = 0; v < 4; v++)
                            for (int u = 0; u < 4; u++)
                            {
                                var p = coin + nrm * (v + 0.5f) + dir * (u + 0.5f);
                                int x = Mathf.RoundToInt(p.x), y = Mathf.RoundToInt(p.y);
                                if (x >= 0 && y >= 0 && x < n && y < n) couleurs[y * n + x] = col;
                            }
                    }
            }

            var tex = new Texture2D(n, n, TextureFormat.RGBA32, true) { wrapMode = TextureWrapMode.Clamp };
            tex.SetPixels(couleurs);
            tex.Apply();
            return tex;
        }

        public void Message(string texte, float duree = 1.4f)
        {
            if (message == null) return;
            message.Texte = "";
            message.Texte = texte;
            messageJusqua = Time.time + duree;
        }

        void Update()
        {
            if (Coureur == null || zone == null) return;
            var course = Course.Instance;
            int n = course.coureurs.Length;

            // la place : elle saute quand elle change
            int r = Mathf.Clamp(Coureur.Rang, 1, 6);
            if (r != rangAffiche)
            {
                rangAffiche = r;
                var sprite = Hud3D.Piece("rang_" + r);
                if (sprite != null)
                {
                    rang.sprite = sprite;
                    rang.rectTransform.sizeDelta = sprite.rect.size * (200f * echelle / sprite.rect.height);
                }
                rangDepuis = Time.time;
                rangPose = false;
            }
            float u = Time.time - rangDepuis;
            if (u < 1.5f)
            {
                float s = 1f + 0.4f * Mathf.Exp(-u * 7f) * Mathf.Cos(u * 20f);
                float g = 0.12f * Mathf.Exp(-u * 6f) * Mathf.Sin(u * 30f);
                rang.rectTransform.localScale = new Vector3(s * (1f + g), s * (1f - g), 1f);
            }
            else if (!rangPose)
            {
                rangPose = true;
                rang.rectTransform.localScale = Vector3.one;
            }

            int t = Mathf.Clamp(Coureur.Tour, 1, course.nbTours) * 100 + course.nbTours;
            if (t != tourAffiche)
            {
                tourAffiche = t;
                tour.Texte = $"{t / 100}/{course.nbTours}";
            }
            float temps = Coureur.Fini ? Coureur.TempsArrivee : course.Chrono;
            int centiemes = temps < 0f ? -1 : Mathf.FloorToInt(temps * 100f);
            if (centiemes != centiemesAffiches)
            {
                centiemesAffiches = centiemes;
                chrono.Texte = Ui.Chrono(temps);
            }
            if (Coureur.Perles != perlesAffichees)
            {
                perlesAffichees = Coureur.Perles;
                perles.Texte = "x" + perlesAffichees;
            }

            if (capacite != null)
            {
                MajJauge(capa, capacite.Recharge01, true);
                if (capacite.UltisRestants != ultisAffiches)
                {
                    ultisAffiches = capacite.UltisRestants;
                    ulti.compte.Texte = "x" + ultisAffiches;
                }
                MajJauge(ulti, ultisAffiches > 0 ? capacite.Ulti01 : 0f, ultisAffiches > 0);
            }

            // les têtes sur la carte (elles dodelinent) ; la mienne par-dessus, sinon le premier par-dessus les autres
            for (int i = 0; i < n; i++)
            {
                var p = course.coureurs[i].transform.position;
                var c = (new Vector2(p.x, p.z) - carteMin) / (carteMax - carteMin) * tailleCarte;
                tetes[i].anchoredPosition = c + new Vector2(0f, 2.5f * echelle * Mathf.Sin(Time.time * 5f + i * 1.3f));
            }
            var ordre = new System.Text.StringBuilder();
            for (int rg = n; rg >= 1; rg--)
                for (int i = 0; i < n; i++)
                    if (i != moi && course.coureurs[i].Rang == rg) ordre.Append((char)('a' + i));
            if (moi >= 0) ordre.Append((char)('a' + moi));
            var o = ordre.ToString();
            if (o != ordreTetes)
            {
                ordreTetes = o;
                for (int k = 0; k < o.Length; k++) tetes[o[k] - 'a'].SetSiblingIndex(k);
            }
            if (halo != null) halo.color = Ui.Alpha(Ui.Jaune, 0.55f + 0.45f * Mathf.Sin(Time.time * 6f));

            if (course.Etat == EtatCourse.Decompte)
            {
                var d = Mathf.CeilToInt(course.Decompte).ToString();
                if (message.Texte != d) Message(d, 0.5f);
                messageJusqua = Time.time + 0.5f;   // bien opaque tant que le décompte tourne
            }
            float reste = messageJusqua - Time.time;
            message.Alpha = Mathf.Clamp01(reste * 3f);
            float em = 1f + Mathf.Clamp01(reste - 1f) * 0.3f;
            if (em != echelleMessage)
            {
                echelleMessage = em;
                message.transform.localScale = Vector3.one * em;
            }

            alerte.Texte = Coureur.Fini ? "" : Coureur.EnRepechage ? "REPÊCHÉ !" : Coureur.MauvaisSens ? "MAUVAIS SENS !"
                         : Coureur.HorsPiste ? "HORS PISTE" : "";
        }
    }
}
