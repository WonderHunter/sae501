using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Plouf
{
    /// <summary>
    /// Onomatopées : un mot en 3D gonflé (POUF !, ZING !...) sur un nuage (compétence) ou un pétard (ulti).
    /// Une seule, au moment où le coureur lance sa compétence ou son ulti : rien quand elle se termine, rien quand
    /// quelqu'un est touché. Elle jaillit à côté du coureur, au-dessus (jamais sur lui), le suit, tremblote comme
    /// de la gelée, puis rapetisse et s'efface. Seul le joueur qui la lance la voit (dans sa moitié d'écran).
    /// Les images sont rendues dans Blender (crea/outils/onomatopees.py) : Resources/Onomatopees/&lt;perso&gt;_capacite|_ulti.
    /// </summary>
    public class Onomatopees : MonoBehaviour
    {
        const float Duree = 1.15f;
        /// <summary>Taille à l'écran, en fraction de l'image rendue (plein écran 1920x1080 ; 75 % de ça en écran partagé).</summary>
        public static float Echelle = 0.5f;
        static readonly Color Ombre = new Color(0.1f, 0.04f, 0.3f, 0.38f);

        static Onomatopees instance;
        static readonly Dictionary<string, Sprite> images = new Dictionary<string, Sprite>();
        RectTransform racine;
        readonly List<Bulle> bulles = new List<Bulle>();

        class Bulle
        {
            public RectTransform rt;
            public CanvasGroup groupe;
            public Camera camera;
            public Transform suit;
            public Vector2 taille;
            public float age, angle, cote;
        }

        /// <summary>Fait jaillir l'onomatopée 'image' (ex. "globe_ulti") à côté de ce coureur, pour la caméra qui le suit.</summary>
        public static void Afficher(Coureur coureur, string image)
        {
            if (coureur == null) return;
            var sprite = Charger(image);
            if (sprite == null) return;
            if (instance == null) instance = new GameObject("Onomatopées").AddComponent<Onomatopees>();
            instance.Creer(coureur, sprite);
        }

        static Sprite Charger(string nom)
        {
            if (!images.TryGetValue(nom, out var s))
            {
                s = Resources.Load<Sprite>("Onomatopees/" + nom);
                if (s == null) Debug.LogWarning("Plouf : pas d'onomatopée « " + nom + " » dans Resources/Onomatopees");
                images[nom] = s;
            }
            return s;
        }

        void Awake()
        {
            racine = (RectTransform)Ui.Canevas("Onomatopées", transform, 2).transform;
        }

        /// <summary>Les caméras actives et le coureur que chacune suit.</summary>
        static IEnumerable<(Camera, Coureur)> Cameras()
        {
            var course = Course.Instance;
            if (course == null) yield break;
            foreach (var c in course.cameras)
                if (c != null && c.isActiveAndEnabled && c.Camera != null)
                    yield return (c.Camera, c.cible != null ? c.cible.GetComponent<Coureur>() : null);
        }

        void Creer(Coureur coureur, Sprite sprite)
        {
            // la nouvelle remplace celle d'avant du même coureur (compétence puis ulti tout de suite)
            for (int i = bulles.Count - 1; i >= 0; i--)
                if (bulles[i].suit == coureur.transform) Retirer(i);
            foreach (var (cam, suivi) in Cameras())
            {
                if (suivi != coureur) continue;
                var taille = sprite.rect.size * Echelle * (cam.rect.height < 0.9f ? 0.75f : 1f);
                var rt = Ui.Rect("Onomatopée", racine, Vector2.zero, Vector2.zero, taille);
                rt.pivot = new Vector2(0.5f, 0.5f);
                rt.localScale = Vector3.zero;   // placée et grossie au prochain Update
                var groupe = rt.gameObject.AddComponent<CanvasGroup>();
                groupe.blocksRaycasts = false;
                groupe.interactable = false;
                // ombre portée : la même image en indigo, décalée vers le bas à droite
                Calque(rt, sprite, Ombre, new Vector2(0.018f, -0.03f) * taille.y, taille);
                Calque(rt, sprite, Color.white, Vector2.zero, taille);
                // du côté où il y a le plus de place (à droite, sauf si le coureur est déjà à droite de l'écran)
                float x = cam.WorldToViewportPoint(coureur.transform.position).x;
                bulles.Add(new Bulle
                {
                    rt = rt, groupe = groupe, camera = cam, suit = coureur.transform, taille = taille,
                    cote = x > 0.6f ? -1f : 1f, angle = Random.Range(-7f, 7f)
                });
            }
        }

        static void Calque(RectTransform parent, Sprite sprite, Color couleur, Vector2 decalage, Vector2 taille)
        {
            var image = Ui.Rect("Image", parent, new Vector2(0.5f, 0.5f), decalage, taille).gameObject.AddComponent<Image>();
            image.sprite = sprite;
            image.color = couleur;
            image.raycastTarget = false;
        }

        void Update()
        {
            var ecran = racine.rect.size;
            for (int i = bulles.Count - 1; i >= 0; i--)
            {
                var b = bulles[i];
                if (b.age > Duree || b.camera == null || b.rt == null || b.suit == null)
                {
                    Retirer(i);
                    continue;
                }
                var vp = b.camera.WorldToViewportPoint(b.suit.position + Vector3.up * 1.2f);
                bool visible = vp.z > 0.3f;
                b.rt.gameObject.SetActive(visible);
                float t = b.age;
                b.age += Time.deltaTime;
                if (!visible) continue;

                // la vue de la caméra, en unités du canevas
                var r = b.camera.rect;
                float vx = r.x * ecran.x, vy = r.y * ecran.y, vw = r.width * ecran.x, vh = r.height * ecran.y;
                var coureur = new Vector2(vx + vp.x * vw, vy + vp.y * vh);
                // à côté du coureur et au-dessus de lui, jamais dessus ; elle monte un peu ; elle reste dans la vue
                var centre = coureur + new Vector2(b.cote * (0.08f * vh + 0.5f * b.taille.x), 0.1f * vh + 0.22f * b.taille.y + 0.05f * vh * t);
                centre.x = Mathf.Clamp(centre.x, vx + 0.5f * b.taille.x + 12f, vx + vw - 0.5f * b.taille.x - 12f);
                centre.y = Mathf.Clamp(centre.y, vy + 0.5f * b.taille.y + 12f, vy + vh - 0.5f * b.taille.y - 12f);
                b.rt.anchoredPosition = centre;

                // jaillit en dépassant sa taille, tremblote comme de la gelée (écrasée puis étirée), puis rapetisse et s'efface
                float s = t < 0.12f
                    ? Mathf.SmoothStep(0.15f, 1.2f, t / 0.12f)
                    : 1f + 0.2f * Mathf.Exp(-(t - 0.12f) * 7f) * Mathf.Cos((t - 0.12f) * 26f);
                float gelee = 0.13f * Mathf.Exp(-t * 4.5f) * Mathf.Sin(t * 31f);
                float fin = Mathf.Clamp01((Duree - t) / 0.22f);
                s *= Mathf.Lerp(0.5f, 1f, fin);
                b.rt.localScale = new Vector3(s * (1f + gelee), s * (1f - gelee), 1f);
                b.rt.localRotation = Quaternion.Euler(0f, 0f, b.angle + 8f * Mathf.Sin(t * 19f) * Mathf.Exp(-t * 3.5f));
                b.groupe.alpha = fin;
            }
        }

        void Retirer(int i)
        {
            if (bulles[i].rt != null) Destroy(bulles[i].rt.gameObject);
            bulles.RemoveAt(i);
        }
    }
}
