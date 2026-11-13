using UnityEngine;

namespace Plouf
{
    /// <summary>Le grand cerceau orange et jaune au-dessus du tremplin : passer dedans rapporte un gros turbo.</summary>
    [RequireComponent(typeof(Collider))]
    public class CerceauSaut : MonoBehaviour
    {
        public float duree = 1.6f;
        public float jauge = 0.15f;

        void OnTriggerEnter(Collider autre)
        {
            var seabob = Bonus.Seabob(autre);
            if (seabob == null) return;
            seabob.Boost(duree);
            seabob.AjouterJauge(jauge);
            Bonus.Annoncer(Bonus.Coureur(autre), "SUPER SAUT !");
        }
    }
}
