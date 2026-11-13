using UnityEngine;

namespace Plouf
{
    /// <summary>Anneau lumineux : on passe dedans, coup de turbo et un peu de jauge.</summary>
    [RequireComponent(typeof(Collider))]
    public class AnneauTurbo : MonoBehaviour
    {
        public float duree = 1.2f;
        public float jauge = 0.08f;

        void OnTriggerEnter(Collider autre)
        {
            var seabob = Bonus.Seabob(autre);
            if (seabob == null) return;
            seabob.Boost(duree);
            seabob.AjouterJauge(jauge);
            Bonus.Annoncer(Bonus.Coureur(autre), "TURBO !");
        }
    }
}
