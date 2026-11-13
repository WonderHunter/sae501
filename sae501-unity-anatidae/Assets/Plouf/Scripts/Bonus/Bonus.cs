using UnityEngine;

namespace Plouf
{
    /// <summary>Outils communs aux bonus : retrouver le seabob et le coureur qui touchent un déclencheur.</summary>
    public static class Bonus
    {
        public static Seabob Seabob(Collider autre) =>
            autre.attachedRigidbody != null ? autre.attachedRigidbody.GetComponent<Seabob>() : null;

        public static Coureur Coureur(Collider autre) =>
            autre.attachedRigidbody != null ? autre.attachedRigidbody.GetComponent<Coureur>() : null;

        /// <summary>Affiche un message sur l'écran du joueur concerné (rien pour un adversaire).</summary>
        public static void Annoncer(Coureur coureur, string texte)
        {
            if (coureur != null && Course.Instance != null) Course.Instance.Annoncer(coureur, texte);
        }
    }
}
