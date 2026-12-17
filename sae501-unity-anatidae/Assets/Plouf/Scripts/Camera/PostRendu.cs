using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Finition de l'image d'une caméra (un joueur) : halo autour de ce qui brille (lampes, néons, reflets du soleil),
    /// tons de cinéma (ACES), saturation et contraste, vignette, antialiasing léger, tramage.
    /// L'image est calculée en HDR (R11G11B10) ; le halo commence à mi-résolution et descend sur 5 paliers :
    /// moins de 1 ms sur la borne (pas de carte graphique).
    /// </summary>
    [RequireComponent(typeof(Camera))]
    public class PostRendu : MonoBehaviour
    {
        public Shader shader;
        /// <summary>Mode borne (réglé par Qualite) : ni halo ni antialiasing, il reste l'exposition et les tons.</summary>
        public static bool Leger;
        [Range(0f, 4f)] public float exposition = 1f;
        [Tooltip("Force du halo")] [Range(0f, 2f)] public float halo = 0.35f;
        [Tooltip("Luminosité (après exposition) à partir de laquelle ça brille")] public float seuil = 1.8f;
        [Range(0.01f, 1f)] public float genou = 0.6f;
        [Range(0f, 2f)] public float saturation = 0.92f;
        [Range(0.5f, 1.5f)] public float contraste = 0.93f;
        public Color teinte = Color.white;
        [Range(0f, 1f)] public float vignette = 0.32f;
        public bool antialiasing = true;
        [Header("Exposition automatique")]
        public bool autoExposition = true;
        [Tooltip("Luminosité visée (gris moyen)")] public float cle = 0.18f;
        [Tooltip("Bornes : les égouts restent sombres, la salle de bain ne devient pas grise")] public float expoMin = 0.25f, expoMax = 1.7f;
        [Tooltip("Vitesse d'adaptation de l'œil (1/s)")] public float adaptation = 1.6f;

        const int Paliers = 5;
        readonly RenderTexture[] paliers = new RenderTexture[Paliers];
        Material materiau;

        static readonly int idSeuil = Shader.PropertyToID("_Seuil");
        static readonly int idPlus = Shader.PropertyToID("_Plus");
        static readonly int idHalo = Shader.PropertyToID("_Halo");
        static readonly int idForceHalo = Shader.PropertyToID("_ForceHalo");
        static readonly int idExposition = Shader.PropertyToID("_Exposition");
        static readonly int idSaturation = Shader.PropertyToID("_Saturation");
        static readonly int idContraste = Shader.PropertyToID("_Contraste");
        static readonly int idVignette = Shader.PropertyToID("_Vignette");
        static readonly int idAntialiasing = Shader.PropertyToID("_Antialiasing");
        static readonly int idTeinte = Shader.PropertyToID("_Teinte");
        static readonly int idExpo = Shader.PropertyToID("_Expo");
        static readonly int idPrecedent = Shader.PropertyToID("_Precedent");
        static readonly int idAdaptation = Shader.PropertyToID("_Adaptation");
        static readonly int idCle = Shader.PropertyToID("_Cle");
        static readonly int idExpoMin = Shader.PropertyToID("_ExpoMin");
        static readonly int idExpoMax = Shader.PropertyToID("_ExpoMax");
        static readonly int idAutoExpo = Shader.PropertyToID("_AutoExpo");

        // luminosité moyenne : deux textures 1 x 1 qui s'échangent d'une image à l'autre
        RenderTexture[] moyennes;
        int moyenneCourante;
        bool premiere = true;

        void Awake()
        {
            var cam = GetComponent<Camera>();
            cam.allowHDR = true;
            cam.allowMSAA = false;
        }

        void OnDestroy()
        {
            if (materiau != null) Destroy(materiau);
            if (moyennes != null)
                foreach (var t in moyennes)
                    if (t != null) t.Release();
        }

        void Moyenne(RenderTexture source, Material m)
        {
            if (moyennes == null)
            {
                var format = SystemInfo.SupportsRenderTextureFormat(RenderTextureFormat.RHalf) ? RenderTextureFormat.RHalf : RenderTextureFormat.ARGBHalf;
                moyennes = new RenderTexture[2];
                for (int i = 0; i < 2; i++)
                {
                    moyennes[i] = new RenderTexture(1, 1, 0, format) { name = "Exposition", filterMode = FilterMode.Point };
                    moyennes[i].Create();
                }
                premiere = true;
            }
            // image réduite au 1/8 (lectures éparses mais la moyenne est lissée dans le temps)
            var petite = RenderTexture.GetTemporary(Mathf.Max(1, source.width / 8), Mathf.Max(1, source.height / 8), 0, source.format);
            petite.filterMode = FilterMode.Bilinear;
            Graphics.Blit(source, petite, m, 1);
            var avant = moyennes[moyenneCourante];
            moyenneCourante = 1 - moyenneCourante;
            m.SetTexture(idPrecedent, avant);
            m.SetFloat(idAdaptation, premiere ? 1f : 1f - Mathf.Exp(-adaptation * Time.unscaledDeltaTime));
            Graphics.Blit(petite, moyennes[moyenneCourante], m, 4);
            RenderTexture.ReleaseTemporary(petite);
            m.SetTexture(idExpo, moyennes[moyenneCourante]);
            premiere = false;
        }

        void OnRenderImage(RenderTexture source, RenderTexture destination)
        {
            if (materiau == null)
            {
                if (shader == null) shader = Shader.Find("Hidden/Plouf/PostRendu");
                if (shader == null || !shader.isSupported)
                {
                    Graphics.Blit(source, destination);
                    return;
                }
                materiau = new Material(shader) { hideFlags = HideFlags.HideAndDontSave };
            }
            var m = materiau;
            float g = Mathf.Max(genou * seuil, 1e-4f);
            m.SetVector(idSeuil, new Vector4(seuil, seuil - g, 2f * g, 0.25f / g));
            m.SetFloat(idForceHalo, halo / Paliers);
            m.SetFloat(idExposition, exposition);
            m.SetFloat(idSaturation, saturation);
            m.SetFloat(idContraste, contraste);
            m.SetFloat(idVignette, vignette);
            m.SetFloat(idAntialiasing, antialiasing && !Leger ? 1f : 0f);
            m.SetColor(idTeinte, teinte);
            m.SetFloat(idAutoExpo, autoExposition ? 1f : 0f);
            m.SetFloat(idCle, cle);
            m.SetFloat(idExpoMin, expoMin);
            m.SetFloat(idExpoMax, expoMax);
            if (autoExposition) Moyenne(source, m);
            if (Leger || halo <= 0f)
            {
                m.SetTexture(idHalo, Texture2D.blackTexture);
                m.SetFloat(idForceHalo, 0f);
                Graphics.Blit(source, destination, m, 3);
                return;
            }

            // halo : réductions successives (le 1er palier garde ce qui dépasse le seuil), puis remontée en additionnant
            var format = source.format;
            int l = source.width / 2, h = source.height / 2;
            RenderTexture courant = source;
            int n = 0;
            for (; n < Paliers && l >= 2 && h >= 2; n++)
            {
                paliers[n] = RenderTexture.GetTemporary(l, h, 0, format);
                paliers[n].filterMode = FilterMode.Bilinear;
                Graphics.Blit(courant, paliers[n], m, n == 0 ? 0 : 1);
                courant = paliers[n];
                l /= 2;
                h /= 2;
            }
            for (int i = n - 2; i >= 0; i--)
            {
                var haut = RenderTexture.GetTemporary(paliers[i].width, paliers[i].height, 0, format);
                haut.filterMode = FilterMode.Bilinear;
                m.SetTexture(idPlus, paliers[i]);
                Graphics.Blit(courant, haut, m, 2);
                if (courant != paliers[n - 1]) RenderTexture.ReleaseTemporary(courant);
                courant = haut;
            }
            m.SetTexture(idHalo, courant);
            Graphics.Blit(source, destination, m, 3);
            if (courant != paliers[n - 1]) RenderTexture.ReleaseTemporary(courant);
            for (int i = 0; i < n; i++)
            {
                RenderTexture.ReleaseTemporary(paliers[i]);
                paliers[i] = null;
            }
        }
    }
}
