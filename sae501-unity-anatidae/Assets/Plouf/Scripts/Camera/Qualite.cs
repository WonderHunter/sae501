using System.Collections.Generic;
using System.Runtime.InteropServices;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Plouf
{
    /// <summary>
    /// Qualité du rendu. « Borne » (par défaut dans le navigateur : la borne n'a pas de carte graphique) :
    /// - décor en version légère (Plouf/Decor, LOD 150), image finale sans halo ni antialiasing ;
    /// - moins de particules (Particules : 40 % des gerbes, bulles, écume, neige marine), pas d'ombres en temps réel ;
    /// - les persos hors de l'écran ne sont plus animés (Animator) ni secoués (Gelee) ;
    /// - le jeu dessine moins de pixels que l'écran (Echelle : 0,67 au départ, soit 1280x720 sur la borne) et
    ///   s'adapte : sous 45 images/s il baisse (jusqu'à 0,5), à 60 images/s pendant 5 s il remonte (jusqu'à 0,8).
    /// « Haute » : tout (éditeur). Dans l'adresse de la page : « ?qualite=haute » ou « ?qualite=borne » pour forcer,
    /// « ?res=0.75 » pour une échelle fixe (mesures, réglage à la main sur la borne).
    /// </summary>
    public static class Qualite
    {
        public static bool Borne { get; private set; }

        /// <summary>Part des particules gardées (gerbes, bulles, écume, neige marine).</summary>
        public static float Particules => Borne ? 0.4f : 1f;

        /// <summary>Un nombre de particules, réduit en mode borne (jamais sous min).</summary>
        public static int Nombre(float n, int min = 1) => Mathf.Max(min, Mathf.RoundToInt(n * Particules));

        /// <summary>Échelle de rendu actuelle (1 = un pixel par pixel de l'écran). Navigateur seulement.</summary>
        public static float Echelle { get; private set; } = 1f;

        static ShadowQuality ombres;
        // particules posées dans la scène (gerbes de l'égout...) : débit, nombre maximal et taille d'origine
        static readonly Dictionary<ParticleSystem, Vector3> origines = new Dictionary<ParticleSystem, Vector3>();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void Initialiser()
        {
            bool borne = Application.platform == RuntimePlatform.WebGLPlayer;
            string adresse = Application.absoluteURL ?? "";
            if (adresse.Contains("qualite=haute")) borne = false;
            else if (adresse.Contains("qualite=borne")) borne = true;
            Borne = borne;
            ombres = QualitySettings.shadows;
            SceneManager.sceneLoaded += (s, m) => Appliquer(true);
            Appliquer(false);
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void LancerResolution()
        {
            if (Application.platform != RuntimePlatform.WebGLPlayer) return;
            var go = new GameObject("Qualite");
            Object.DontDestroyOnLoad(go);
            go.AddComponent<Resolution>();
        }

        public static void Regler(bool borne)
        {
            Borne = borne;
            Appliquer(false);
        }

        static void Appliquer(bool chargement)
        {
            PostRendu.Leger = Borne;
            var decor = Shader.Find("Plouf/Decor");
            if (decor != null) decor.maximumLOD = Borne ? 150 : -1;
            QualitySettings.shadows = Borne ? ShadowQuality.Disable : ombres;

            // les persos : animés seulement s'ils sont à l'écran (la copie du studio de sélection reste toujours animée)
            foreach (var c in Object.FindObjectsByType<Capacite>(FindObjectsSortMode.None))
                if (c.animateur != null)
                    c.animateur.cullingMode = Borne ? AnimatorCullingMode.CullUpdateTransforms : AnimatorCullingMode.AlwaysAnimate;

            // les particules posées dans la scène (relevées au chargement ; celles d'Effets sont réglées à leur création) :
            // moins nombreuses, un peu plus grosses pour garder la même masse
            if (chargement)
            {
                var morts = new List<ParticleSystem>();
                foreach (var p in origines.Keys) if (p == null) morts.Add(p);
                foreach (var p in morts) origines.Remove(p);
                foreach (var ps in Object.FindObjectsByType<ParticleSystem>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                    if (!origines.ContainsKey(ps) && ps.GetComponentInParent<Coureur>(true) == null)
                        origines[ps] = new Vector3(ps.emission.rateOverTimeMultiplier, ps.main.maxParticles, ps.main.startSizeMultiplier);
            }
            foreach (var paire in origines)
            {
                var ps = paire.Key;
                if (ps == null) continue;
                var o = paire.Value;
                var em = ps.emission;
                em.rateOverTimeMultiplier = o.x * Particules;
                var main = ps.main;
                main.maxParticles = Mathf.Max(1, Mathf.RoundToInt(o.y * Particules));
                main.startSizeMultiplier = o.z * (Borne ? 1.2f : 1f);
            }
        }

#if UNITY_WEBGL && !UNITY_EDITOR
        [DllImport("__Internal")] static extern void PloufEchelle(float echelle);
#else
        static void PloufEchelle(float echelle) { }
#endif

        /// <summary>Change l'échelle de rendu (navigateur : la page redessine le canevas avec moins de pixels).</summary>
        public static void ReglerEchelle(float echelle)
        {
            Echelle = echelle;
            PloufEchelle(echelle);
        }

        /// <summary>Échelle de rendu qui s'adapte à la machine (médiane des durées d'image sur 2,5 s).</summary>
        class Resolution : MonoBehaviour
        {
            readonly List<float> durees = new List<float>(256);
            float depuis, haussee = -100f, plafond = 1f;
            int bonnes;
            bool fixe;

            void Start()
            {
                string adresse = Application.absoluteURL ?? "";
                int i = adresse.IndexOf("res=");
                if (i >= 0)
                {
                    string s = adresse.Substring(i + 4);
                    int fin = s.IndexOfAny(new[] { '&', '#' });
                    if (fin >= 0) s = s.Substring(0, fin);
                    if (float.TryParse(s, System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out var r) && r > 0f)
                    {
                        fixe = true;
                        ReglerEchelle(Mathf.Clamp(r, 0.1f, 2f));
                        return;
                    }
                }
                plafond = Borne ? 0.8f : 1f;
                ReglerEchelle(Borne ? 0.67f : 1f);
                depuis = Time.unscaledTime;
            }

            void Update()
            {
                if (fixe) return;
                durees.Add(Time.unscaledDeltaTime);
                if (Time.unscaledTime - depuis < 2.5f) return;
                durees.Sort();
                float fps = 1f / Mathf.Max(0.001f, durees[durees.Count / 2]);
                durees.Clear();
                depuis = Time.unscaledTime;

                float e = Echelle;
                if (fps < 45f && e > 0.5f)
                {
                    // baissée juste après une hausse : on ne retentera plus si haut (sinon ça monte et descend sans arrêt)
                    if (Time.unscaledTime - haussee < 6f) plafond = Mathf.Max(0.5f, e - 0.1f);
                    e = Mathf.Max(0.5f, e - 0.1f);
                    bonnes = 0;
                }
                else if (fps > 57f)
                {
                    if (++bonnes >= 2 && e < plafond - 0.01f)
                    {
                        e = Mathf.Min(plafond, e + 0.1f);
                        haussee = Time.unscaledTime;
                        bonnes = 0;
                    }
                }
                else bonnes = 0;
                if (Mathf.Abs(e - Echelle) > 0.001f) ReglerEchelle(e);
            }
        }
    }
}
