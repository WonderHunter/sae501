using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Réglages globaux des shaders du décor pour un niveau éclairé (posé par ConstructeurEclairage) :
    /// couleur que prend la lumière sous l'eau, selon la profondeur (le fond blanc de la cuvette devient bleu, le canal verdâtre).
    /// </summary>
    public class EclairageNiveau : MonoBehaviour
    {
        [Tooltip("Absorption par mètre d'eau (r, g, b) sous la séparation")] public Color absorptionBas = new Color(0.3f, 0.1f, 0.2f);
        [Tooltip("Absorption par mètre d'eau (r, g, b) au-dessus")] public Color absorptionHaut = new Color(0.28f, 0.08f, 0.03f);
        [Tooltip("Hauteur (y) qui sépare les deux eaux")] public float separation = 8f;

        static readonly int idBas = Shader.PropertyToID("_PloufAbsorptionBas");
        static readonly int idHaut = Shader.PropertyToID("_PloufAbsorptionHaut");
        static readonly int idSeparation = Shader.PropertyToID("_PloufSeparationEau");

        void OnEnable() => Appliquer();
        void OnValidate() => Appliquer();

        public void Appliquer()
        {
            Shader.SetGlobalVector(idBas, (Vector4)absorptionBas);
            Shader.SetGlobalVector(idHaut, (Vector4)absorptionHaut);
            Shader.SetGlobalFloat(idSeparation, separation);
        }
    }
}
