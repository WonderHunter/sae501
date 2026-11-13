using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Plouf
{
    /// <summary>Petite boîte à outils pour fabriquer l'interface par code, aux couleurs du jeu.</summary>
    public static class Ui
    {
        public static readonly Color Indigo = Hex("1A0B4C");
        public static readonly Color VioletFonce = Hex("48238A");
        public static readonly Color Violet = Hex("884AEB");
        public static readonly Color Jaune = Hex("FFE500");
        public static readonly Color Orange = Hex("FF9400");
        public static readonly Color Cyan = Hex("0FCFFE");
        public static readonly Color CyanClair = Hex("C5FAFE");
        public static readonly Color Rose = Hex("FF6F91");

        public static Color Hex(string hexa)
        {
            ColorUtility.TryParseHtmlString("#" + hexa, out var c);
            return c;
        }

        public static Color Alpha(Color c, float a) => new Color(c.r, c.g, c.b, a);

        static Sprite arrondi;
        static Sprite rond;

        /// <summary>Rectangle aux coins arrondis (étirable).</summary>
        public static Sprite Arrondi => arrondi != null ? arrondi : arrondi = Fabriquer(64, 22, true);

        /// <summary>Disque.</summary>
        public static Sprite Rond => rond != null ? rond : rond = Fabriquer(64, 32, false);

        static Sprite Fabriquer(int taille, int rayon, bool etirable)
        {
            var tex = new Texture2D(taille, taille, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp };
            var pixels = new Color32[taille * taille];
            for (int y = 0; y < taille; y++)
                for (int x = 0; x < taille; x++)
                {
                    float cx = Mathf.Clamp(x + 0.5f, rayon, taille - rayon);
                    float cy = Mathf.Clamp(y + 0.5f, rayon, taille - rayon);
                    float d = Vector2.Distance(new Vector2(x + 0.5f, y + 0.5f), new Vector2(cx, cy));
                    byte a = (byte)(255 * Mathf.Clamp01(rayon - d + 0.5f));
                    pixels[y * taille + x] = new Color32(255, 255, 255, a);
                }
            tex.SetPixels32(pixels);
            tex.Apply();
            var bord = etirable ? new Vector4(rayon, rayon, rayon, rayon) : Vector4.zero;
            return Sprite.Create(tex, new Rect(0, 0, taille, taille), new Vector2(0.5f, 0.5f), 100f, 0, SpriteMeshType.FullRect, bord);
        }

        public static Canvas Canevas(string nom, Transform parent, int ordre)
        {
            var go = new GameObject(nom, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            var canevas = go.AddComponent<Canvas>();
            canevas.renderMode = RenderMode.ScreenSpaceOverlay;
            canevas.sortingOrder = ordre;
            var echelle = go.AddComponent<CanvasScaler>();
            echelle.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            echelle.referenceResolution = new Vector2(1920, 1080);
            echelle.matchWidthOrHeight = 0.5f;
            return canevas;
        }

        public static RectTransform Rect(string nom, Transform parent, Vector2 ancre, Vector2 position, Vector2 taille)
        {
            var go = new GameObject(nom, typeof(RectTransform));
            var r = (RectTransform)go.transform;
            r.SetParent(parent, false);
            r.anchorMin = r.anchorMax = r.pivot = ancre;
            r.anchoredPosition = position;
            r.sizeDelta = taille;
            return r;
        }

        public static Image Panneau(Transform parent, Vector2 ancre, Vector2 position, Vector2 taille, Color couleur, Sprite sprite = null)
        {
            var image = Rect("Panneau", parent, ancre, position, taille).gameObject.AddComponent<Image>();
            image.sprite = sprite != null ? sprite : Arrondi;
            image.type = image.sprite == Arrondi ? Image.Type.Sliced : Image.Type.Simple;
            image.color = couleur;
            image.raycastTarget = false;
            return image;
        }

        /// <summary>Texte épais avec un contour indigo, façon Fall Guys.</summary>
        public static TMP_Text Texte(Transform parent, string texte, float taille, Color couleur, Vector2 ancre, Vector2 position,
                                     Vector2 boite, TextAlignmentOptions alignement = TextAlignmentOptions.Center, float contour = 0.22f)
        {
            var t = Rect("Texte", parent, ancre, position, boite).gameObject.AddComponent<TextMeshProUGUI>();
            t.text = texte;
            t.fontSize = taille;
            t.color = couleur;
            t.alignment = alignement;
            t.fontStyle = FontStyles.Bold;
            t.textWrappingMode = TextWrappingModes.NoWrap;
            t.raycastTarget = false;
            if (contour > 0f)
            {
                t.outlineWidth = contour;
                t.outlineColor = Indigo;
            }
            return t;
        }

        public static string Chrono(float secondes)
        {
            if (secondes < 0f) return "--:--.--";
            int m = (int)(secondes / 60f);
            float s = secondes - m * 60f;
            return $"{m:00}:{s:00.00}";
        }
    }
}
