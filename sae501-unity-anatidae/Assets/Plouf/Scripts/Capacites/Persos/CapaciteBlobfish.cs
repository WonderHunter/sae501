using System.Collections;
using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Blobfish. Capacité : se recroqueville (3 s), plus rien ne l'atteint.
    /// Ulti : gros smack, un bisou baveux à tête chercheuse qui colle l'adversaire sur place 2,5 s.
    /// </summary>
    public class CapaciteBlobfish : Capacite
    {
        public Mesh bisou;
        public float dureeColle = 2.5f;

        public override string NomCapacite => "EN BOULE";
        public override string NomUlti => "SMACK";
        public override string TexteCapacite => "Se met en boule 3 s : plus rien ne l'atteint.";
        public override string TexteUlti => "Un gros bisou baveux à tête chercheuse qui colle l'adversaire sur place.";

        protected override IEnumerator DeroulerCapacite()   // animation de 3,5 s (page 3D) : en boule de 0,3 s à 3,05 s
        {
            statut.Proteger(3f);
            Crier("BLOB !", Ui.Rose, Color.white, 1.1f);
            yield return A(3.5f);
        }

        protected override IEnumerator DeroulerUlti(float visee)   // animation de 2 s (page 3D) : les lèvres sont au plus gros à 0,6 s, SMACK à 1 s
        {
            yield return A(0.6f);
            Crier("MWAAAH !", Ui.Rose, Color.white, 1.1f);
            if (gelee != null) gelee.Recul(0.6f);
            var cible = Adversaire(70f, 0.35f);
            var levres = Os("Levres");
            var dir = transform.forward;
            var p = Lancer("Bisou", bisou, levres.position + dir * 0.6f, dir * 30f + seabob.Corps.linearVelocity, 3.5f, 1.4f);
            p.rayon = 1.4f;
            if (cible != null)
                p.Guidage = pr =>
                {
                    var vers = cible.transform.position + Vector3.up * 0.8f - pr.transform.position;
                    return Vector3.RotateTowards(pr.vitesse, vers.normalized * pr.vitesse.magnitude, 5f * Time.deltaTime, 0f);
                };
            p.Touche = c =>
            {
                if (Frapper(c, 0f, Vector3.zero, colle: dureeColle, cri: "SMACK !", vitesseGardee: 0.1f)) Effets.Bave(c.transform, dureeColle);
            };
            yield return A(2f);
        }

        public override bool IAVeutCapacite() => Adversaire(6f, -1f) != null;
        public override bool IAVeutUlti() => Adversaire(60f, 0.4f) != null;
    }
}
