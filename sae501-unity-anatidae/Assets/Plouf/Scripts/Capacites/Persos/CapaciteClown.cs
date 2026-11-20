using System.Collections;
using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Poisson-clown. Capacité : deux gifles avec la queue, aller puis retour : la queue s'étire comme un élastique
    /// jusqu'au visage des voisins (PAF ! BAF !).
    /// Ulti : jet d'eau puissant devant lui pendant 1,9 s, qui fait partir en vrille et freine ceux qui sont dedans.
    /// </summary>
    public class CapaciteClown : Capacite
    {
        public float portee = 6.5f;

        static readonly float[] Departs = { 0.06f, 0.4f };   // contact vers 0,25 s et 0,6 s (= animer.py, GIFLES_CLOWN)
        static readonly string[] Mots = { "PAF !", "BAF !" };

        public override string NomCapacite => "GIFLES";
        public override string NomUlti => "JET D'EAU";
        public override string TexteCapacite => "Deux gifles avec la queue, qui s'étire jusqu'au visage des voisins.";
        public override string TexteUlti => "Un jet d'eau puissant qui fait partir en vrille tout ce qu'il touche.";

        protected override IEnumerator DeroulerCapacite()   // animation de 0,9 s
        {
            var cibles = Proches(portee, 2);
            for (int i = 0; i < Departs.Length; i++)
            {
                yield return A(Departs[i]);
                if (cibles.Count == 0)
                {
                    if (i == 0) Crier("FIOUUU !", Color.white, Ui.Violet, 0.8f);
                    continue;
                }
                var victime = cibles[i % cibles.Count];
                var mot = Mots[i];
                bool lance = gelee != null && gelee.Frapper("Queue", () => Visage(victime), () => Gifler(victime, mot), 0.1f, 0.09f, 0.06f, 0.3f);
                if (!lance)
                {
                    yield return A(Departs[i] + 0.19f);
                    Gifler(victime, mot);
                }
            }
            yield return A(0.9f);
        }

        void Gifler(Coureur c, string mot)
        {
            var cote = Vector3.ProjectOnPlane(c.transform.position - transform.position, Vector3.up).normalized;
            Frapper(c, 0.9f, cote * 8f + Vector3.up * 2.5f, cri: mot);
        }

        protected override IEnumerator DeroulerUlti(float visee)   // animation de 2,6 s, il crache de 0,35 à 2,25 s
        {
            yield return A(0.35f);
            Crier("PSCHHHH !", Color.white, Ui.Cyan, 1.1f);
            var bouche = Os("Bouche");
            var jet = Effets.Jet(transform);
            float prochain = 0f;
            float secousse = 0f;
            while (Ecoule < 2.25f)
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
            yield return A(2.6f);
        }

        public override bool IAVeutCapacite() => Adversaire(portee * 0.9f, -1f) != null;
        public override bool IAVeutUlti() => Adversaire(18f, 0.95f) != null;
    }
}
