using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Plouf
{
    /// <summary>
    /// Un texte écrit avec les lettres 3D de l'atlas du HUD (Hud3D) : chaque lettre est une image, un peu de travers,
    /// teinte au choix. Le point d'ancrage est sur la ligne de base (à gauche, au milieu ou à droite du texte).
    /// En option : les lettres ondulent (vague), ou arrivent une à une en rebondissant quand le texte change (entree).
    /// </summary>
    public class Texte3D : MonoBehaviour
    {
        public enum Alignement { Gauche, Centre, Droite }

        /// <summary>Hauteur des capitales, en unités du canevas.</summary>
        public float taille = 60f;
        public Color couleur = Color.white;
        public Alignement alignement;
        /// <summary>Chiffres à chasse fixe (le chrono ne tremble pas).</summary>
        public bool chiffresFixes;
        /// <summary>Les lettres ondulent (en fraction de la taille).</summary>
        public float vague;
        /// <summary>Les lettres arrivent une à une en rebondissant quand le texte change.</summary>
        public bool entree;

        string texte = "";
        readonly List<Image> images = new List<Image>();
        readonly List<Vector2> places = new List<Vector2>();
        readonly List<float> angles = new List<float>();
        int nombre;
        float change;
        CanvasGroup groupe;

        public float Largeur { get; private set; }

        public static Texte3D Creer(Transform parent, Vector2 ancre, Vector2 position, float taille, Color couleur,
                                    Alignement alignement = Alignement.Gauche)
        {
            var r = Ui.Rect("Texte 3D", parent, ancre, position, Vector2.zero);
            var t = r.gameObject.AddComponent<Texte3D>();
            t.taille = taille;
            t.couleur = couleur;
            t.alignement = alignement;
            return t;
        }

        public string Texte
        {
            get => texte;
            set
            {
                value ??= "";
                if (value == texte) return;
                texte = value;
                change = Time.time;
                Construire();
            }
        }

        public float Alpha
        {
            set
            {
                if (groupe == null) groupe = gameObject.AddComponent<CanvasGroup>();
                if (groupe.alpha != value) groupe.alpha = value;
            }
        }

        public void Teinter(Color c)
        {
            couleur = c;
            for (int i = 0; i < nombre; i++) images[i].color = c;
        }

        static string Lettre(char c) => c == 'x' || c == '×' ? "x" : char.ToUpperInvariant(c).ToString();

        void Construire()
        {
            float k = taille / Hud3D.Cap;
            float chasse = 0f;
            if (chiffresFixes)
                for (char d = '0'; d <= '9'; d++) chasse = Mathf.Max(chasse, Hud3D.Avance(d.ToString()));
            float x = 0f;
            nombre = 0;
            for (int i = 0; i < texte.Length; i++)
            {
                char c = texte[i];
                var nom = Lettre(c);
                var sprite = c == ' ' ? null : Hud3D.Piece(nom);
                if (sprite == null)
                {
                    x += Hud3D.Espace * k;
                    continue;
                }
                if (nombre == images.Count)
                {
                    var r = Ui.Rect("Lettre", transform, new Vector2(0.5f, 0.5f), Vector2.zero, Vector2.zero);
                    var image = r.gameObject.AddComponent<Image>();
                    image.raycastTarget = false;
                    images.Add(image);
                    places.Add(Vector2.zero);
                    angles.Add(0f);
                }
                var img = images[nombre];
                img.gameObject.SetActive(true);
                img.sprite = sprite;
                img.color = couleur;
                img.rectTransform.sizeDelta = sprite.rect.size * k;
                img.rectTransform.pivot = new Vector2(sprite.pivot.x / sprite.rect.width, sprite.pivot.y / sprite.rect.height);
                float av = Hud3D.Avance(nom) * k * 0.9f;
                float dx = 0f;
                if (chiffresFixes && char.IsDigit(c))
                {
                    dx = (chasse * k * 0.9f - av) / 2f;
                    av = chasse * k * 0.9f;
                }
                places[nombre] = new Vector2(x + dx, 0f);
                // un peu de travers, toujours pareil pour une lettre à une place donnée (pas de tremblote au changement)
                angles[nombre] = ((i * 7 + c * 13) % 7 - 3) * 1.4f;
                x += av + 0.03f * taille;
                nombre++;
            }
            for (int i = nombre; i < images.Count; i++) images[i].gameObject.SetActive(false);
            Largeur = x;
            float decalage = alignement == Alignement.Gauche ? 0f : alignement == Alignement.Centre ? -x / 2f : -x;
            for (int i = 0; i < nombre; i++) places[i] += new Vector2(decalage, 0f);
            Disposer();
        }

        float vagueAvant;

        void Update()
        {
            // (une dernière fois quand la vague s'arrête, pour reposer les lettres)
            if (vague > 0f || vagueAvant > 0f || (entree && Time.time - change < 1.5f)) Disposer();
            vagueAvant = vague;
        }

        void Disposer()
        {
            float t = Time.time;
            for (int i = 0; i < nombre; i++)
            {
                var r = images[i].rectTransform;
                var p = places[i];
                if (vague > 0f) p.y += Mathf.Sin(t * 7f - i * 0.7f) * vague * taille;
                float s = 1f;
                if (entree)
                {
                    // chaque lettre tombe un peu après la précédente, dépasse sa taille et se pose
                    float u = t - change - i * 0.045f;
                    s = u <= 0f ? 0f : u < 0.12f ? Mathf.SmoothStep(0f, 1.3f, u / 0.12f) : 1f + 0.3f * Mathf.Exp(-(u - 0.12f) * 9f) * Mathf.Cos((u - 0.12f) * 24f);
                    if (u > 0f && u < 0.3f) p.y += (1f - u / 0.3f) * 0.6f * taille;
                }
                r.anchoredPosition = p;
                r.localScale = new Vector3(s, s, 1f);
                r.localRotation = Quaternion.Euler(0f, 0f, angles[i]);
            }
        }
    }
}
