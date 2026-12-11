using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Réglages globaux des shaders du décor pour un niveau éclairé (posé par ConstructeurEclairage) :
    /// couleur que prend la lumière sous l'eau, selon la profondeur (le fond blanc de la cuvette devient bleu, le canal verdâtre),
    /// et lumière cuite assagie (moins colorée, ombres moins dures).
    /// </summary>
    public class EclairageNiveau : MonoBehaviour
    {
        [Tooltip("Absorption par mètre d'eau (r, g, b) sous la séparation")] public Color absorptionBas = new Color(0.3f, 0.1f, 0.2f);
        [Tooltip("Absorption par mètre d'eau (r, g, b) au-dessus")] public Color absorptionHaut = new Color(0.28f, 0.08f, 0.03f);
        [Tooltip("Hauteur (y) qui sépare les deux eaux")] public float separation = 8f;
        [Tooltip("Lumière cuite ramenée vers le blanc (0 : telle quelle) : elle prend la couleur des murs sur lesquels elle rebondit")]
        [Range(0f, 1f)] public float lumiereAssagie = 0.7f;
        [Tooltip("Lumière ajoutée dans le noir : ombres moins dures")] [Range(0f, 0.5f)] public float plancher = 0.15f;

        static readonly int idBas = Shader.PropertyToID("_PloufAbsorptionBas");
        static readonly int idHaut = Shader.PropertyToID("_PloufAbsorptionHaut");
        static readonly int idSeparation = Shader.PropertyToID("_PloufSeparationEau");
        static readonly int idAssagie = Shader.PropertyToID("_PloufLumiereAssagie");
        static readonly int idPlancher = Shader.PropertyToID("_PloufLumierePlancher");

        void OnEnable() => Appliquer();
        void OnValidate() => Appliquer();

        // réglages globaux : le niveau suivant (sans réglage) ne doit pas en hériter
        void OnDisable()
        {
            Shader.SetGlobalFloat(idAssagie, 0f);
            Shader.SetGlobalFloat(idPlancher, 0f);
        }

        public void Appliquer()
        {
            Shader.SetGlobalVector(idBas, (Vector4)absorptionBas);
            Shader.SetGlobalVector(idHaut, (Vector4)absorptionHaut);
            Shader.SetGlobalFloat(idSeparation, separation);
            Shader.SetGlobalFloat(idAssagie, lumiereAssagie);
            Shader.SetGlobalFloat(idPlancher, plancher);
        }
    }
}
