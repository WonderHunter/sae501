using System.Collections;
using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Crabe. Capacité : son bras s'étire jusqu'au voisin le plus proche et le pince (CRAC !).
    /// Ulti : lance sa grosse pince en boomerang ; elle fait une boucle devant lui, touche tout le monde au passage et revient dans sa main.
    /// </summary>
    public class CapaciteCrabe : Capacite
    {
        public Mesh pince;
        public float portee = 6f;

        const float Lancer_ = 0.45f, Vol = 1.75f;   // la pince revient à 0,45 + 1,75 = 2,2 s (= animer.py)
        const float Portee = 28f, Ecart = 6f;

        public override string NomCapacite => "PINCE";
        public override string NomUlti => "BOOMERANG";
        public override string TexteCapacite => "Son bras s'étire jusqu'au voisin le plus proche et le pince.";
        public override string TexteUlti => "Lance sa pince en boomerang : elle fait une boucle et revient dans sa main.";

        protected override IEnumerator DeroulerCapacite()   // animation de 0,8 s, la pince se referme vers 0,4 s
        {
            var victime = Adversaire(portee, -0.2f) ?? Adversaire(portee * 0.8f, -1f);
            yield return A(0.12f);
            if (victime == null)
            {
                Crier("CLIC CLAC ?", Color.white, Ui.Violet, 0.8f);
                yield return A(0.8f);
                yield break;
            }
            var v = victime;
            bool lance = gelee != null && gelee.Frapper("BrasD", () => Flanc(v, transform.position), () => Pincer(v), 0.12f, 0.12f, 0.12f, 0.3f);
            if (!lance)
            {
                yield return A(0.4f);
                Pincer(v);
            }
            yield return A(0.8f);
        }

        void Pincer(Coureur c)
        {
            if ((c.transform.position - transform.position).magnitude > portee * 1.4f) return;
            Frapper(c, 1f, transform.forward * 2f + Vector3.up * 6f, cri: "CRAC !");
        }

        protected override IEnumerator DeroulerUlti(float visee)   // animation de 2,6 s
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
            yield return A(2.6f);
        }

        public override bool IAVeutCapacite() => Adversaire(portee * 0.85f, -1f) != null;
        public override bool IAVeutUlti() => Adversaire(28f, 0.9f) != null;
    }
}
