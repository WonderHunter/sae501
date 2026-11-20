using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Ciel et lumière, et brouillard bleu quand une caméra passe sous l'eau.
    /// Réglé caméra par caméra : en écran partagé, un joueur peut être sous l'eau et l'autre à la surface.
    /// </summary>
    public class Ambiance : MonoBehaviour
    {
        public Material ciel;
        public Color brouillardEau = new Color(0.12f, 0.46f, 0.70f);
        public float densiteEau = 0.018f;
        public float distanceOmbres = 150f;

        void Awake()
        {
            if (ciel != null) RenderSettings.skybox = ciel;
            RenderSettings.fogMode = FogMode.ExponentialSquared;
            QualitySettings.shadowDistance = distanceOmbres;
        }

        void OnEnable() => Camera.onPreRender += AvantRendu;
        void OnDisable() => Camera.onPreRender -= AvantRendu;

        void AvantRendu(Camera camera)
        {
            // caméras qui filment dans une texture (studio de l'écran de sélection) : fond transparent, pas de brouillard
            if (camera.targetTexture != null)
            {
                RenderSettings.fog = false;
                return;
            }
            bool dessous = camera.transform.position.y < Seabob.NiveauMer;
            RenderSettings.fog = dessous;
            RenderSettings.fogColor = brouillardEau;
            RenderSettings.fogDensity = densiteEau;
            if (camera.cameraType != CameraType.Game) return;
            camera.clearFlags = dessous ? CameraClearFlags.SolidColor : CameraClearFlags.Skybox;
            camera.backgroundColor = brouillardEau;
        }
    }
}
