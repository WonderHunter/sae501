using System.Collections.Generic;
using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Ciel et lumière, et l'ambiance sous-marine quand une caméra passe sous l'eau.
    /// Réglé caméra par caméra : en écran partagé, un joueur peut être sous l'eau et l'autre à la surface.
    /// Sous l'eau : fond marin en dégradé avec des rayons de lumière (Plouf/FondMarin), brume qui teinte aussi ce qui est proche,
    /// soleil plus bleu, particules qui flottent autour de la caméra (on sent l'eau et la vitesse), et on dessine moins loin
    /// (la brume cache tout au-delà) : c'est aussi un gros gain de fluidité.
    /// </summary>
    public class Ambiance : MonoBehaviour
    {
        public Material ciel;
        public Material fondMarin;
        public Color brouillardEau = new Color(0.09f, 0.40f, 0.66f);
        public float densiteEau = 0.022f;
        public Color soleilEau = new Color(0.55f, 0.78f, 0.92f);
        [Tooltip("Distance d'affichage sous l'eau / au-dessus (m)")]
        public float loinEau = 160f, loinAir = 700f;
        [Tooltip("Les ombres (seuls les coureurs en font) s'arrêtent à cette distance")]
        public float distanceOmbres = 35f;

        Light soleil;
        Color soleilAir;
        readonly Dictionary<Camera, ParticleSystem> particules = new Dictionary<Camera, ParticleSystem>();

        void Awake()
        {
            if (ciel != null) RenderSettings.skybox = ciel;
            RenderSettings.fogMode = FogMode.Exponential;
            QualitySettings.shadowDistance = distanceOmbres;
            soleil = RenderSettings.sun;
            if (soleil != null) soleilAir = soleil.color;
        }

        void OnEnable() => Camera.onPreRender += AvantRendu;
        void OnDisable() => Camera.onPreRender -= AvantRendu;

        void AvantRendu(Camera camera)
        {
            // caméras qui filment dans une texture (studio de l'écran de sélection) : fond transparent, pas de brouillard
            if (camera.targetTexture != null)
            {
                RenderSettings.fog = false;
                if (soleil != null) soleil.color = soleilAir;
                return;
            }
            float niveau = Niveau(camera, out var milieu, out float plat);
            bool dessous = camera.transform.position.y < niveau;
            // sous l'eau seulement parce qu'elle traverse une gerbe : brume légère, sinon voile laiteux d'une demi-seconde
            bool dansJet = dessous && camera.transform.position.y >= plat;
            bool brume = dessous;
            var couleur = brouillardEau;
            float densite = densiteEau;
            if (milieu != null)
            {
                // niveaux à plusieurs milieux (égouts, tuyaux, cuvette) : chacun sa brume, dessous et dessus
                if (dessous)
                {
                    couleur = Couleur(milieu.eau, brouillardEau);
                    densite = milieu.densite * (dansJet ? 0.25f : 1f);
                }
                else if (milieu.densite_air > 0f)
                {
                    brume = true;
                    couleur = Couleur(milieu.air, brouillardEau);
                    densite = milieu.densite_air;
                }
            }
            RenderSettings.fog = brume;
            RenderSettings.fogColor = couleur;
            RenderSettings.fogDensity = densite;
            if (soleil != null) soleil.color = dessous ? soleilEau : soleilAir;
            if (camera.cameraType != CameraType.Game) return;
            camera.clearFlags = CameraClearFlags.Skybox;
            RenderSettings.skybox = dessous && fondMarin != null ? fondMarin : ciel;
            camera.farClipPlane = dessous ? loinEau : loinAir;
        }

        void LateUpdate()
        {
            var course = Course.Instance;
            if (course == null) return;
            foreach (var c in course.cameras)
            {
                if (c == null || c.Camera == null) continue;
                var cam = c.Camera;
                if (!particules.TryGetValue(cam, out var ps) || ps == null) particules[cam] = ps = Neige(cam.transform);
                bool dessous = cam.isActiveAndEnabled && cam.transform.position.y < Niveau(cam, out _, out _) - 0.5f;
                var em = ps.emission;
                em.rateOverTime = dessous ? 70f * Qualite.Particules : 0f;
            }
        }

        readonly Dictionary<Camera, CameraPoursuite> poursuites = new Dictionary<Camera, CameraPoursuite>();
        readonly Dictionary<string, Color> couleurs = new Dictionary<string, Color>();

        /// <summary>Hauteur de l'eau là où est la caméra et brume du milieu (lus à l'avancement de la caméra elle-même).</summary>
        // plat : la même eau sans les gerbes
        float Niveau(Camera camera, out AmbianceDonnees milieu, out float plat)
        {
            milieu = null;
            plat = Seabob.NiveauMer;
            var piste = Piste.Instance;
            if (piste == null || piste.Donnees == null) return Seabob.NiveauMer;
            if (!poursuites.TryGetValue(camera, out var poursuite))
                poursuites[camera] = poursuite = camera.GetComponent<CameraPoursuite>();
            if (poursuite == null || poursuite.Coureur == null) return Seabob.NiveauMer;
            float s = poursuite.AMesure ? poursuite.SCamera : poursuite.Coureur.S - 4f;
            milieu = piste.Ambiance(s);
            plat = piste.Surface(s, camera.transform.position, false);
            return piste.Surface(s, camera.transform.position);
        }

        Color Couleur(string hexa, Color defaut)
        {
            if (string.IsNullOrEmpty(hexa)) return defaut;
            if (!couleurs.TryGetValue(hexa, out var c))
                couleurs[hexa] = c = ColorUtility.TryParseHtmlString("#" + hexa, out var lue) ? lue : defaut;
            return c;
        }

        /// <summary>« Neige marine » : poussières et petites bulles qui flottent autour de la caméra, dans l'eau (pas avec elle).</summary>
        static ParticleSystem Neige(Transform camera)
        {
            var go = new GameObject("Neige marine");
            go.transform.SetParent(camera, false);
            go.transform.localPosition = new Vector3(0f, 0f, 14f);
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            var main = ps.main;
            main.startLifetime = new ParticleSystem.MinMaxCurve(3f, 6f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(0f, 0.4f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.04f, 0.16f);
            main.startColor = new ParticleSystem.MinMaxGradient(new Color(1f, 1f, 1f, 0.55f), new Color(0.75f, 0.95f, 1f, 0.3f));
            main.gravityModifier = -0.02f;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.maxParticles = Qualite.Nombre(350);
            var forme = ps.shape;
            forme.shapeType = ParticleSystemShapeType.Box;
            forme.scale = new Vector3(34f, 18f, 30f);
            var taille = ps.sizeOverLifetime;
            taille.enabled = true;
            taille.size = new ParticleSystem.MinMaxCurve(1f, new AnimationCurve(new Keyframe(0f, 0f), new Keyframe(0.2f, 1f), new Keyframe(0.8f, 1f), new Keyframe(1f, 0f)));
            var rendu = go.GetComponent<ParticleSystemRenderer>();
            if (Effets.Materiau != null) rendu.sharedMaterial = Effets.Materiau;
            rendu.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.BlendProbes;
            rendu.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            rendu.receiveShadows = false;
            var em = ps.emission;
            em.rateOverTime = 0f;
            ps.Play();
            return ps;
        }
    }
}
