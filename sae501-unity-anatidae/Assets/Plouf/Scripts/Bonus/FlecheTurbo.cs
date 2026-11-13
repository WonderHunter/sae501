using UnityEngine;

namespace Plouf
{
    /// <summary>Chevrons lumineux sur le sable : zone d'accélération.</summary>
    [RequireComponent(typeof(Collider))]
    public class FlecheTurbo : MonoBehaviour
    {
        public float duree = 0.9f;

        void OnTriggerEnter(Collider autre)
        {
            var seabob = Bonus.Seabob(autre);
            if (seabob != null) seabob.Boost(duree);
        }
    }
}
