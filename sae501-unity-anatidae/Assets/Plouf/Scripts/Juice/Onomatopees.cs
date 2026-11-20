using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Plouf
{
    /// <summary>
    /// Onomatopées façon BD : un mot (PAF !, CLAC !, SPLASH !...) dans une bulle en étoile qui jaillit avec un rebond
    /// à l'endroit du coup, tremble, puis s'efface. Dessinées par-dessus l'image de chaque caméra (une par joueur en écran partagé).
    /// Chaque joueur ne voit que les siennes : ses actions, ses coups et ceux qu'il reçoit (pas les bagarres entre adversaires).
    /// La bulle est fabriquée par code (pas d'image à importer).
    /// </summary>
    public class Onomatopees : MonoBehaviour
    {
        public static readonly Color Rouge = Ui.Hex("FF3B30");

        static Onomatopees instance;
        static Sprite[] etoiles;
        RectTransform racine;
        readonly List<Bulle> bulles = new List<Bulle>();

        class Bulle
        {
            public RectTransform rt;
            public CanvasGroup groupe;
            public Camera camera;
            public Vector3 point, decalage;
            public Transform suit;
            public float age, duree, angle, taille;
        }

        /// <summary>
        /// Fait jaillir une onomatopée. suit : la bulle accompagne ce coureur pendant qu'elle est affichée.
        /// concerne / autre : les coureurs concernés (celui qui agit, celui qui prend) ; seules les caméras qui suivent l'un d'eux l'affichent.
        /// </summary>
        public static void Afficher(Vector3 position, string texte, Color fond, Color couleurTexte, float taille = 1f, Transform suit = null,
                                    Coureur concerne = null, Coureur autre = null)
        {
            if (instance == null) instance = new GameObject("Onomatopées").AddComponent<Onomatopees>();
            instance.Creer(position, texte, fond, couleurTexte, taille, suit, concerne, autre);
        }

        void Awake()
        {
            racine = (RectTransform)Ui.Canevas("Bulles BD", transform, 2).transform;
        }

        /// <summary>Les caméras actives et le coureur que chacune suit.</summary>
        static IEnumerable<(Camera, Coureur)> Cameras()
        {
            var course = Course.Instance;
            if (course != null)
            {
                foreach (var c in course.cameras)
                    if (c != null && c.isActiveAndEnabled && c.Camera != null)
                        yield return (c.Camera, c.cible != null ? c.cible.GetComponent<Coureur>() : null);
            }
            else if (Camera.main != null) yield return (Camera.main, null);
        }

        void Creer(Vector3 position, string texte, Color fond, Color couleurTexte, float taille, Transform suit, Coureur concerne, Coureur autre)
        {
            if (bulles.Count > 24) Retirer(0);
            foreach (var (cam, suivi) in Cameras())
            {
                // chacun ne voit que les siennes
                if ((concerne != null || autre != null) && suivi != concerne && suivi != autre) continue;
                var vp = cam.WorldToViewportPoint(position);
                if (vp.z < 0.5f || vp.z > 70f || vp.x < -0.1f || vp.x > 1.1f || vp.y < -0.1f || vp.y > 1.1f) continue;
                // plus gros quand c'est près ; plus petit en écran partagé
                float k = taille * Mathf.Clamp(16f / vp.z, 0.5f, 1.35f) * (cam.rect.height < 0.9f ? 0.7f : 1f);

                var rt = Ui.Rect("Bulle", racine, Vector2.zero, Vector2.zero, new Vector2(330f, 240f) * k);
                rt.pivot = new Vector2(0.5f, 0.5f);
                var groupe = rt.gameObject.AddComponent<CanvasGroup>();
                var image = rt.gameObject.AddComponent<Image>();
                image.sprite = Etoile(Random.Range(0, 4));
                image.color = fond;
                image.raycastTarget = false;
                var mot = Ui.Texte(rt, texte, 78f * k, couleurTexte, new Vector2(0.5f, 0.5f), new Vector2(0f, 4f * k), new Vector2(320f, 120f) * k, contour: 0.3f);
                mot.fontStyle = FontStyles.Bold | FontStyles.Italic;
                mot.enableAutoSizing = true;
                mot.fontSizeMin = 20f * k;
                mot.fontSizeMax = 78f * k;
                mot.rectTransform.localRotation = Quaternion.Euler(0f, 0f, Random.Range(-6f, 6f));

                bulles.Add(new Bulle
                {
                    rt = rt, groupe = groupe, camera = cam, point = position, suit = suit,
                    decalage = suit != null ? position - suit.position : Vector3.zero,
                    duree = 0.95f, angle = Random.Range(-14f, 14f), taille = 1f
                });
            }
        }

        void Update()
        {
            var taille = racine.rect.size;
            for (int i = bulles.Count - 1; i >= 0; i--)
            {
                var b = bulles[i];
                b.age += Time.deltaTime;
                if (b.age > b.duree || b.camera == null || b.rt == null)
                {
                    Retirer(i);
                    continue;
                }
                var p = (b.suit != null ? b.suit.position + b.decalage : b.point) + Vector3.up * (0.7f * b.age);
                var vp = b.camera.WorldToViewportPoint(p);
                bool visible = vp.z > 0.3f && vp.x > -0.05f && vp.x < 1.05f && vp.y > -0.05f && vp.y < 1.05f;
                b.rt.gameObject.SetActive(visible);
                if (!visible) continue;
                var r = b.camera.rect;
                var tremble = b.age < 0.18f ? Random.insideUnitCircle * 9f * (1f - b.age / 0.18f) : Vector2.zero;
                b.rt.anchoredPosition = new Vector2((r.x + vp.x * r.width) * taille.x, (r.y + vp.y * r.height) * taille.y) + tremble;

                // jaillit (dépasse sa taille), vibre, puis rapetisse et s'efface
                float t = b.age;
                float s = t < 0.11f ? Mathf.Lerp(0.2f, 1.3f, t / 0.11f) : 1f + 0.3f * Mathf.Exp(-(t - 0.11f) * 8f) * Mathf.Cos((t - 0.11f) * 30f);
                float fin = Mathf.Clamp01((b.duree - t) / 0.2f);
                b.rt.localScale = Vector3.one * s * Mathf.Lerp(0.6f, 1f, fin);
                b.rt.localRotation = Quaternion.Euler(0f, 0f, b.angle + 5f * Mathf.Sin(t * 22f) * Mathf.Exp(-t * 4f));
                b.groupe.alpha = fin;
            }
        }

        void Retirer(int i)
        {
            if (bulles[i].rt != null) Destroy(bulles[i].rt.gameObject);
            bulles.RemoveAt(i);
        }

        // -----------------------------------------------------------------
        // La bulle en étoile : un polygone à pointes irrégulières, rempli de blanc (teinté par la couleur de la bulle)
        // et bordé d'indigo, avec un bord adouci.
        // -----------------------------------------------------------------
        static Sprite Etoile(int i)
        {
            if (etoiles == null) etoiles = new Sprite[4];
            if (etoiles[i] != null) return etoiles[i];
            const int n = 256;
            var hasard = new System.Random(17 + i * 31);
            int pointes = 12 + hasard.Next(5);
            int m = pointes * 2;
            var angles = new float[m];
            var rayons = new float[m];
            for (int k = 0; k < m; k++)
            {
                angles[k] = (k + (float)hasard.NextDouble() * 0.5f - 0.25f) / m * Mathf.PI * 2f;
                rayons[k] = k % 2 == 0 ? 0.47f - (float)hasard.NextDouble() * 0.07f : 0.31f + (float)hasard.NextDouble() * 0.06f;
            }
            var tex = new Texture2D(n, n, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp };
            var pixels = new Color32[n * n];
            var bord = new Color32(26, 11, 76, 255);
            const float epaisseur = 0.035f;
            float aa = 1.5f / n;
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    float dx = (x + 0.5f) / n - 0.5f, dy = (y + 0.5f) / n - 0.5f;
                    float d = Mathf.Sqrt(dx * dx + dy * dy);
                    float a = Mathf.Atan2(dy, dx);
                    if (a < angles[0]) a += Mathf.PI * 2f;
                    int k = 0;
                    while (k < m - 1 && a >= angles[k + 1]) k++;
                    float a1 = angles[k], r1 = rayons[k];
                    float a2 = k + 1 < m ? angles[k + 1] : angles[0] + Mathf.PI * 2f, r2 = rayons[(k + 1) % m];
                    // rayon du bord droit entre les deux sommets, à cet angle
                    float r = r1 * r2 * Mathf.Sin(a2 - a1) / (r1 * Mathf.Sin(a - a1) + r2 * Mathf.Sin(a2 - a));
                    float dedans = Mathf.Clamp01((r - d) / aa);
                    float plein = Mathf.Clamp01((r - epaisseur - d) / aa);
                    var c = Color32.Lerp(bord, new Color32(255, 255, 255, 255), plein);
                    c.a = (byte)(255 * dedans);
                    pixels[y * n + x] = c;
                }
            tex.SetPixels32(pixels);
            tex.Apply();
            etoiles[i] = Sprite.Create(tex, new Rect(0, 0, n, n), new Vector2(0.5f, 0.5f), 100f);
            return etoiles[i];
        }
    }
}
