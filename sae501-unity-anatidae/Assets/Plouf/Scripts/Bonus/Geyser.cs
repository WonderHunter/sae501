using UnityEngine;

namespace Plouf
{
    /// <summary>Geyser de bulles au fond de la faille : tant qu'on est dedans, il pousse vers le haut.</summary>
    [RequireComponent(typeof(Collider))]
    public class Geyser : MonoBehaviour
    {
        public float hauteur = 20f;
        public float poussee = 30f;

        void Start() => Effets.Colonne(transform, hauteur);

        void OnTriggerEnter(Collider autre) => Bonus.Annoncer(Bonus.Coureur(autre), "GEYSER !");

        void OnTriggerStay(Collider autre)
        {
            var seabob = Bonus.Seabob(autre);
            if (seabob != null) seabob.Pousser(poussee);
        }
    }
}
