using UnityEngine;

namespace Plouf
{
    /// <summary>Le grand cerceau orange et jaune au-dessus du tremplin : passer dedans donne une grosse accélération.</summary>
    [RequireComponent(typeof(Collider))]
    public class CerceauSaut : MonoBehaviour
    {
        public float duree = 1.6f;

        void OnTriggerEnter(Collider autre)
        {
            var seabob = Bonus.Seabob(autre);
            if (seabob == null) return;
            seabob.Boost(duree);
            Bonus.Annoncer(Bonus.Coureur(autre), "SUPER SAUT !");
        }
    }
}
