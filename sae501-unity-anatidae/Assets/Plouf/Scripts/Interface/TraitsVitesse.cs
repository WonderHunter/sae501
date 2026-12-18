using UnityEngine;
using UnityEngine.UI;

namespace Plouf
{
    /// <summary>
    /// Les traits de vitesse sur les bords de l'écran d'un joueur, quand son seabob accélère fort ou qu'il est en turbo.
    /// Ils filent du milieu vers les bords ; un seul maillage de triangles, qui ne sort jamais de sa zone (écran partagé).
    /// </summary>
    [RequireComponent(typeof(CanvasRenderer))]
    public class TraitsVitesse : MaskableGraphic
    {
        const int Nombre = 60;
        const float Opacite = 0.6f;
        const float Seuil = 0.03f;   // en dessous, rien n'est dessiné

        Seabob seabob;
        float force;
        bool dessine;

        public static void Creer(RectTransform zone, Seabob seabob)
        {
            var rt = Ui.Rect("Traits de vitesse", zone, Vector2.zero, Vector2.zero, Vector2.zero);
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = rt.anchoredPosition = Vector2.zero;
            rt.gameObject.AddComponent<Canvas>();   // son propre canevas : il bouge à chaque image, le reste du HUD non
            var traits = rt.gameObject.AddComponent<TraitsVitesse>();
            traits.seabob = seabob;
            traits.raycastTarget = false;
        }

        void Update()
        {
            if (seabob == null) return;
            float vise = seabob.EnTurbo ? 1f : 0.85f * Mathf.InverseLerp(0.3f, 1.2f, seabob.Elan);
            force = Mathf.Lerp(force, vise, 1f - Mathf.Exp(-(vise > force ? 14f : 4f) * Time.deltaTime));
            bool visible = force > Seuil;
            if (visible || dessine) SetVerticesDirty();
            dessine = visible;
        }

        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();
            if (force <= Seuil) return;
            var zone = rectTransform.rect;
            var transparent = new Color(1f, 1f, 1f, 0f);
            for (int i = 0; i < Nombre; i++)
            {
                // chaque trait repart ailleurs à chaque passage (nombre d'or : bien répartis sans hasard)
                float alea = Mathf.Repeat(i * 0.618f, 1f);
                float u = Time.time * (1.8f + alea) + alea * 7f;
                float t = Mathf.Repeat(u, 1f);
                float angle = 2f * Mathf.PI * Mathf.Repeat((float)i / Nombre + Mathf.Floor(u) * 0.618f, 1f);
                float dedans = Mathf.Lerp(Mathf.Lerp(0.8f, 0.55f, force), 1f, t);
                float dehors = Mathf.Min(1f, dedans + 0.35f);
                float large = Mathf.Lerp(0.004f, 0.012f, alea);
                var blanc = new Color(1f, 1f, 1f, Opacite * force * Mathf.Sin(Mathf.PI * t));
                vh.AddVert(Bord(zone, angle) * dedans + zone.center, transparent, Vector2.zero);
                vh.AddVert(Bord(zone, angle - large) * dehors + zone.center, blanc, Vector2.zero);
                vh.AddVert(Bord(zone, angle + large) * dehors + zone.center, blanc, Vector2.zero);
                vh.AddTriangle(i * 3, i * 3 + 1, i * 3 + 2);
            }
        }

        /// <summary>Le point du bord de la zone dans cette direction (depuis son milieu).</summary>
        static Vector2 Bord(Rect zone, float angle)
        {
            float c = Mathf.Cos(angle), s = Mathf.Sin(angle);
            return new Vector2(c * zone.width, s * zone.height) / (2f * Mathf.Max(Mathf.Abs(c), Mathf.Abs(s)));
        }
    }
}
