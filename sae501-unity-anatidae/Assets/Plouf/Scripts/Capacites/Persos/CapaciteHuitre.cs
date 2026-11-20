using System.Collections;
using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Huître. Capacité : se referme (3 s), plus rien ne l'atteint.
    /// Ulti : salve de 6 perles droit devant (stick tiré vers soi : vers l'arrière).
    /// </summary>
    public class CapaciteHuitre : Capacite
    {
        public Mesh perle;

        static readonly float[] Tirs = { 0.35f, 0.55f, 0.75f, 0.95f, 1.15f, 1.35f };   // = TIRS_HUITRE dans animer.py

        public override string NomCapacite => "REFERMÉE";
        public override string NomUlti => "PERLES";
        public override string TexteCapacite => "Se referme 3 s : plus rien ne l'atteint.";
        public override string TexteUlti => "Une salve de 6 perles droit devant (stick vers soi : derrière).";

        protected override IEnumerator DeroulerCapacite()   // animation de 3 s
        {
            statut.Proteger(2.9f);
            yield return A(0.12f);
            Crier("CLAP !", Color.white, Ui.Violet, 1.1f);
            if (gelee != null) gelee.Choc(Vector3.down, 0.5f);
            yield return A(3f);
        }

        protected override IEnumerator DeroulerUlti(float visee)   // animation de 2 s
        {
            var langue = Os("Langue_1");
            foreach (var tir in Tirs)
            {
                yield return A(tir);
                if (tir == Tirs[0]) Crier("PTOU PTOU !", Color.white, Ui.Violet, 1f);
                if (gelee != null) gelee.Recul(0.35f);
                var dir = Quaternion.AngleAxis(Random.Range(-4f, 4f), transform.up) * Visee(visee);
                var p = Lancer("Perle", perle, langue.position + dir * 0.8f, dir * 42f + seabob.Corps.linearVelocity, 1.6f, 1.5f);
                p.rayon = 1f;
                p.Touche = c => Frapper(c, 0.6f, dir * 4f + Vector3.up * 2f, cri: "PLOC !");
            }
            yield return A(2f);
        }

        public override bool IAVeutCapacite() => Adversaire(6f, -1f) != null;
    }
}
