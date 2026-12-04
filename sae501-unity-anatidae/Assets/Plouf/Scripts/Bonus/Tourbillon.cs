using UnityEngine;

namespace Plouf
{
    /// <summary>Tourbillon d'écume à la surface de la cuvette (Tout à l'égout) : il tourne, et s'emballe pendant la chasse d'eau.</summary>
    public class Tourbillon : MonoBehaviour
    {
        public float vitesse = 12f;        // degrés par seconde
        public float vitesseChasse = 70f;

        float actuelle;

        void Update()
        {
            var piste = Piste.Instance;
            float vise = piste != null && piste.ChasseEnCours ? vitesseChasse : vitesse;
            actuelle = Mathf.Lerp(actuelle, vise, 1f - Mathf.Exp(-1.5f * Time.deltaTime));
            // la piste tourne dans le sens des aiguilles d'une montre vue de dessus : l'eau aussi
            transform.Rotate(0f, actuelle * Time.deltaTime, 0f, Space.World);
        }
    }
}
