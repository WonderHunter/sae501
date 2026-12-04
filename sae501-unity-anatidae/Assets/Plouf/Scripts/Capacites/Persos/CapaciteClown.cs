using System.Collections;
using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Poisson-clown. Capacité : deux gifles avec la queue, aller puis retour, sur les voisins (PAF ! BAF !).
    /// Ulti : jet d'eau puissant devant lui de 0,4 à 1,6 s, qui fait partir en vrille et freine ceux qui sont dedans.
    /// Les temps viennent des animations de la page 3D (personnages.js, clownClips) : à changer ensemble.
    /// </summary>
    public class CapaciteClown : Capacite
    {
        public float portee = 6.5f;

        static readonly float[] Gifles = { 0.46f, 0.74f };   // la queue arrive au bout de chaque coup (HITS de la page)
        const float DureeCapacite = 1.5f;
        const float DebutJet = 0.4f, FinJet = 1.6f, DureeUlti = 2.2f;
        static readonly string[] Mots = { "PAF !", "BAF !" };

        public override string NomCapacite => "GIFLES";
        public override string NomUlti => "JET D'EAU";
        public override string TexteCapacite => "Deux gifles avec la queue, aller puis retour, sur les voisins.";
        public override string TexteUlti => "Un jet d'eau puissant qui fait partir en vrille tout ce qu'il touche.";

        protected override IEnumerator DeroulerCapacite()   // animation de 1,5 s (page 3D)
        {
            var cibles = Proches(portee, 2);
            if (cibles.Count == 0) Crier("FIOUUU !", Color.white, Ui.Violet, 0.8f);
            for (int i = 0; i < Gifles.Length && cibles.Count > 0; i++)
            {
                yield return A(Gifles[i]);
                Gifler(cibles[i % cibles.Count], Mots[i]);
            }
            yield return A(DureeCapacite);
        }

        void Gifler(Coureur c, string mot)
        {
            if ((c.transform.position - transform.position).magnitude > portee * 1.4f) return;
            var cote = Vector3.ProjectOnPlane(c.transform.position - transform.position, Vector3.up).normalized;
            Frapper(c, 0.9f, cote * 8f + Vector3.up * 2.5f, cri: mot);
        }

        protected override IEnumerator DeroulerUlti(float visee)   // animation de 2,2 s (page 3D), il crache de 0,4 à 1,6 s
        {
            yield return A(DebutJet);
            Crier("PSCHHHH !", Color.white, Ui.Cyan, 1.1f);
            var bouche = Os("Bouche");
            var jet = Effets.Jet(transform);
            float prochain = 0f;
            float secousse = 0f;
            while (Ecoule < FinJet)
            {
                jet.transform.position = bouche.position;
                if (Time.time >= secousse && gelee != null)
                {
                    gelee.Recul(0.25f);
                    secousse = Time.time + 0.18f;
                }
                if (Time.time >= prochain)
                {
                    prochain = Time.time + 0.1f;
                    var avant = transform.forward;
                    foreach (var c in Adversaires())
                    {
                        var v = c.transform.position + Vector3.up * 0.5f - bouche.position;
                        float le_long = Vector3.Dot(v, avant);
                        if (le_long < 0f || le_long > 22f) continue;
                        var cote = v - avant * le_long;
                        if (cote.magnitude > 1.8f + le_long * 0.12f) continue;
                        var dehors = cote.sqrMagnitude > 0.01f ? cote.normalized : transform.right;
                        Frapper(c, 0.45f, dehors * 4f + Vector3.up * 1.5f, cri: "SPLASH !", vitesseGardee: 0.85f);
                    }
                }
                yield return null;
            }
            Effets.Arreter(jet);
            yield return A(DureeUlti);
        }

        public override bool IAVeutCapacite() => Adversaire(portee * 0.9f, -1f) != null;
        public override bool IAVeutUlti() => Adversaire(18f, 0.95f) != null;
    }
}
