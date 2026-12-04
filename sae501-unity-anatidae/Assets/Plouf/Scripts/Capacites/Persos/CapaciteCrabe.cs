using System.Collections;
using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Crabe. Capacité : il se tourne vers le voisin le plus proche, ses deux pinces se rejoignent devant lui et le pincent deux fois (CRAC ! CRAC !).
    /// Ulti : lance sa grosse pince en boomerang ; elle fait une boucle devant lui, touche tout le monde au passage et revient dans sa main.
    /// </summary>
    public class CapaciteCrabe : Capacite
    {
        public Mesh pince;
        public float portee = 6f;

        // temps de l'animation de la page 3D (personnages.js, crabeClips) : à changer ensemble
        static readonly float[] Pinces = { 0.5f, 0.68f };   // Capacite (1,6 s) : les deux pinces se referment
        const float DureeCapacite = 1.6f, DureeUlti = 2.8f;
        const float Lancer_ = 0.5f, Vol = 1.7f;   // Ulti : la pince part à 0,5 s et revient dans sa main à 2,2 s
        const float Portee = 28f, Ecart = 6f;

        public override string NomCapacite => "PINCE";
        public override string NomUlti => "BOOMERANG";
        public override string TexteCapacite => "Ses deux pinces se referment sur le voisin le plus proche : CRAC ! CRAC !";
        public override string TexteUlti => "Lance sa pince en boomerang : elle fait une boucle et revient dans sa main.";

        protected override IEnumerator DeroulerCapacite()   // animation de 1,6 s (page 3D)
        {
            var victime = Adversaire(portee, -0.2f) ?? Adversaire(portee * 0.8f, -1f);
            if (victime == null)
            {
                yield return A(0.3f);
                Crier("CLIC CLAC ?", Color.white, Ui.Violet, 0.8f);
                yield return A(DureeCapacite);
                yield break;
            }
            var v = victime;
            yield return A(Pinces[0]);
            bool touche = Pincer(v);
            yield return A(Pinces[1]);
            // 2e coup de pince : le coureur est déjà étourdi, juste la bulle (Toucher n'en remet pas une si vite)
            if (touche) Onomatopees.Afficher(Visage(v) + Vector3.up * 0.5f, "CRAC !", Ui.Jaune, Onomatopees.Rouge, 1.2f, v.transform, coureur, v);
            yield return A(DureeCapacite);
        }

        bool Pincer(Coureur c)
        {
            if ((c.transform.position - transform.position).magnitude > portee * 1.4f) return false;
            return Frapper(c, 1f, transform.forward * 2f + Vector3.up * 6f, cri: "CRAC !");
        }

        protected override IEnumerator DeroulerUlti(float visee)   // animation de 2,8 s (page 3D)
        {
            yield return A(Lancer_);
            Crier("ZING !", Color.white, Ui.Violet, 0.9f);
            if (gelee != null) gelee.Recul(0.4f);
            var main = Os("Pince_D");
            var p = Lancer("Pince boomerang", pince, main.position, transform.forward * 30f, Vol + 0.05f, 1.3f);
            p.traverse = true;
            p.rayon = 1.6f;
            p.tourne = new Vector3(0f, 1080f, 0f);
            // une boucle qui suit le crabe : elle part 28 m devant lui par la droite et revient dans sa main par la gauche
            p.Trajectoire = t =>
            {
                float s = Mathf.Clamp01(t / Vol);
                return main.position + transform.forward * (Portee * Mathf.Sin(Mathf.PI * s))
                       + transform.right * (Ecart * Mathf.Sin(2f * Mathf.PI * s)) + Vector3.up * (0.6f * Mathf.Sin(Mathf.PI * s));
            };
            p.Touche = c => Frapper(c, 1.4f, (c.transform.position - transform.position).normalized * 6f + Vector3.up * 3f, cri: "TCHAK !");
            yield return A(Lancer_ + Vol);
            Crier("HOP !", Ui.Jaune, Ui.Violet, 0.8f);
            if (gelee != null) gelee.Choc(-transform.forward, 0.4f);
            yield return A(DureeUlti);
        }

        public override bool IAVeutCapacite() => Adversaire(portee * 0.85f, -1f) != null;
        public override bool IAVeutUlti() => Adversaire(28f, 0.9f) != null;
    }
}
