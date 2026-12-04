using System.Collections;
using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Poisson-globe. Capacité : se gonfle 3 s pour se défendre ; plus rien ne l'atteint (il ne fait pas de dégâts).
    /// Ulti : se gonfle et lance 3 salves de piquants devant lui, comme les carapaces de Mario Kart : ils glissent sur la piste
    /// (en suivant ses virages, ses montées et ses descentes), rebondissent sur les bords et touchent le premier qui passe.
    /// Stick tiré vers soi au moment de l'ulti : les piquants partent vers l'arrière.
    /// </summary>
    public class CapaciteGlobe : Capacite
    {
        public Mesh pic;
        [Tooltip("Vitesse des piquants le long de la piste (m/s) ; un seabob va à 22 m/s")]
        public float vitessePic = 34f;
        [Tooltip("Durée de vie d'un piquant (s)")]
        public float viePic = 3.5f;

        static readonly float[] Tirs = { 0.5f, 0.8f, 1.1f };   // = TIRS_GLOBE dans animer.py
        static readonly float[] Angles = { 0f, -14f, 14f };     // une salve : un droit devant, deux en biais qui rebondiront sur les bords

        public override string NomCapacite => "GONFLÉ";
        public override string NomUlti => "PIQUANTS";
        public override string TexteCapacite => "Se gonfle 3 s pour se protéger : plus rien ne l'atteint.";
        public override string TexteUlti => "Des salves de piquants qui filent sur la piste comme des carapaces et rebondissent sur les bords (stick vers soi : derrière).";

        protected override IEnumerator DeroulerCapacite()   // animation de 3 s
        {
            statut.Proteger(2.9f);
            Crier("POUF !", Ui.Jaune, Ui.Orange, 1.2f);
            if (gelee != null) gelee.Etirer(0.6f);
            yield return A(2.9f);
            Crier("PFFFT !", Color.white, Ui.Orange, 0.8f);
            yield return A(3f);
        }

        protected override IEnumerator DeroulerUlti(float visee)   // animation de 1,8 s
        {
            float sens = visee < -0.5f ? -1f : 1f;
            foreach (var tir in Tirs)
            {
                yield return A(tir);
                if (gelee != null) gelee.Recul(0.5f);
                if (tir == Tirs[0]) Crier("PIOU PIOU !", Color.white, Ui.Orange, 1f);
                foreach (var angle in Angles) Carapace(sens, angle);
            }
            yield return A(1.8f);
        }

        /// <summary>Un piquant qui glisse sur la piste comme une carapace et rebondit sur ses bords.</summary>
        void Carapace(float sens, float angle)
        {
            var piste = Piste.Instance;
            if (piste == null) return;
            float s = coureur.S + sens * 2.5f;
            // décalage du poisson-globe par rapport au milieu de la piste (négatif à gauche)
            float u = Vector3.Dot(transform.position - piste.Centre(coureur.S), piste.Droite(coureur.S));
            float a = angle * Mathf.Deg2Rad;
            float vs = sens * (vitessePic + (sens > 0f ? Mathf.Max(0f, seabob.VitesseAvant) * 0.5f : 0f)) * Mathf.Cos(a);
            float vu = vitessePic * Mathf.Sin(a);
            float bord = piste.Largeur / 2f - 1.2f;
            u = Mathf.Clamp(u, -bord, bord);
            float precedent = 0f;

            // 3 fois sa taille (2,2 m de long) : à 1,8, on le voyait mal depuis la caméra derrière le coureur (2026-12-04)
            var p = Lancer("Piquant", pic, piste.Position(s, u, 1.3f), piste.Tangente(s) * vs, viePic, 3f);
            p.rayon = 1.1f;
            p.tourne = new Vector3(0f, 0f, 900f);   // il tourne sur lui-même comme une vrille
            p.Trajectoire = age =>
            {
                float dt = age - precedent;
                precedent = age;
                s += vs * dt;
                u += vu * dt;
                // les bords de la piste font mur : il rebondit
                if (u > bord) { u = 2f * bord - u; vu = -Mathf.Abs(vu); }
                else if (u < -bord) { u = -2f * bord - u; vu = Mathf.Abs(vu); }
                return piste.Position(s, u, 1.3f + 0.25f * Mathf.Abs(Mathf.Sin(age * 11f)));   // petits sauts en glissant
            };
            p.Touche = c => Frapper(c, 1.2f, (c.transform.position - p.transform.position).normalized * 5f + Vector3.up * 3f, cri: "PIK !");
        }

        public override bool IAVeutCapacite() => Adversaire(5f, -1f) != null;
    }
}
