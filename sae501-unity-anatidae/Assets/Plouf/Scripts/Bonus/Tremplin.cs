using UnityEngine;

namespace Plouf
{
    /// <summary>Le tremplin du grand saut : on jaillit hors de l'eau, droit dans le cerceau.</summary>
    [RequireComponent(typeof(Collider))]
    public class Tremplin : MonoBehaviour
    {
        public float elan = 12f;

        void OnTriggerEnter(Collider autre)
        {
            var seabob = Bonus.Seabob(autre);
            if (seabob == null || seabob.VitesseAvant < 6f) return;
            seabob.Propulser(elan);
            seabob.Boost(0.8f);
            Effets.Gerbe(seabob.transform.position, 6f);
        }
    }
}
