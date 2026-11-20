using UnityEngine;

namespace Plouf
{
    /// <summary>Anneau lumineux : on passe dedans, coup d'accélération (il n'en reste que 3 sur le circuit).</summary>
    [RequireComponent(typeof(Collider))]
    public class AnneauTurbo : MonoBehaviour
    {
        public float duree = 1.4f;

        void OnTriggerEnter(Collider autre)
        {
            var seabob = Bonus.Seabob(autre);
            if (seabob == null) return;
            seabob.Boost(duree);
            var gelee = seabob.GetComponent<Gelee>();
            if (gelee != null) gelee.Etirer(0.35f);
        }
    }
}
