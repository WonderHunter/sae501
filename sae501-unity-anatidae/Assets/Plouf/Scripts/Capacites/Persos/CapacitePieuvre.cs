using System.Collections;
using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Pieuvre. Capacité : 4 claques sur les fesses des voisins, à droite puis à gauche : une tentacule s'enroule, puis claque en s'étirant (CLAC !).
    /// Ulti : POUF, un nuage d'encre, et elle est invisible et intouchable jusqu'à 5 s (on la voit à peine, les attaques et les coureurs la traversent).
    /// Les temps viennent des animations de la page 3D (personnages.js, pieuvreClips) : à changer ensemble.
    /// </summary>
    public class CapacitePieuvre : Capacite
    {
        [Tooltip("Matériau transparent (shader Plouf/Fantome)")]
        public Material fantome;
        public float portee = 7.5f;

        static readonly float[] Claques = { 0.62f, 1.12f, 1.62f, 2.12f };   // contacts (SLAPS de la page : droite, gauche, droite, gauche)
        const float DureeCapacite = 2.6f;
        const float Pouf = 0.42f, Retour = 5f, DureeUlti = 5.6f;   // ulti : nuage d'encre, invisible jusqu'à 5 s
        static readonly string[] Mots = { "CLAC !", "SCHLAK !", "CLAC !", "PAF !" };

        Renderer[] rendus;
        Material[] avant;
        Material instance;
        bool cachee;

        public override string NomCapacite => "CLAQUES";
        public override string NomUlti => "INVISIBLE";
        public override string TexteCapacite => "Quatre claques sur les fesses des voisins, à droite et à gauche.";
        public override string TexteUlti => "Invisible et intouchable pendant 5 s : tout la traverse.";

        protected override IEnumerator DeroulerCapacite()   // animation de 2,6 s (page 3D)
        {
            var cibles = Proches(portee, 2);
            if (cibles.Count == 0) Crier("FLAP FLAP !", Color.white, Ui.Violet, 0.8f);
            for (int i = 0; i < Claques.Length && cibles.Count > 0; i++)
            {
                yield return A(Claques[i]);
                Fesser(cibles[i % cibles.Count], Mots[i]);
            }
            yield return A(DureeCapacite);
        }

        void Fesser(Coureur c, string mot)
        {
            if ((c.transform.position - transform.position).magnitude > portee * 1.4f) return;
            // une claque sur les fesses : il saute en avant
            Frapper(c, 0.6f, c.transform.forward * 7f + Vector3.up * 3.5f, cri: mot, vitesseGardee: 0.7f);
        }

        protected override IEnumerator DeroulerUlti(float visee)   // animation de 5,6 s (page 3D) : POUF à 0,42 s, revient à 5 s
        {
            statut.RendreInvisible(Retour + 0.1f);
            yield return A(Pouf);
            Crier("POUF !", Color.white, Ui.Violet, 1.1f);
            Effets.Pouf(Os("Corps").position);
            Cacher(true);
            while (Ecoule < Retour)
            {
                if (instance != null) instance.SetFloat("_Opacite", 0.14f + 0.06f * Mathf.Sin(Time.time * 7f));
                yield return null;
            }
            Cacher(false);
            Effets.Pouf(Os("Corps").position);
            Crier("TADAAA !", Ui.Jaune, Ui.Violet, 1f);
            if (gelee != null) gelee.Etirer(0.5f);
            yield return A(DureeUlti);
        }

        void Cacher(bool oui)
        {
            if (rendus == null) rendus = (animateur != null ? animateur.gameObject : gameObject).GetComponentsInChildren<Renderer>();
            if (oui && !cachee)
            {
                avant = new Material[rendus.Length];
                instance = fantome != null ? new Material(fantome) : null;
                for (int i = 0; i < rendus.Length; i++)
                {
                    avant[i] = rendus[i].sharedMaterial;
                    if (instance != null) rendus[i].sharedMaterial = instance;
                    else rendus[i].enabled = false;
                }
            }
            else if (!oui && cachee)
            {
                for (int i = 0; i < rendus.Length; i++)
                {
                    rendus[i].sharedMaterial = avant[i];
                    rendus[i].enabled = true;
                }
                if (instance != null) Destroy(instance);
                instance = null;
            }
            cachee = oui;
            // intouchable : les autres seabobs la traversent
            var moi = GetComponent<Collider>();
            var course = Course.Instance;
            if (moi != null && course != null)
                foreach (var c in course.coureurs)
                    if (c != coureur) Physics.IgnoreCollision(moi, c.GetComponent<Collider>(), oui);
        }

        protected override void Finir()
        {
            if (cachee) Cacher(false);
        }

        public override bool IAVeutCapacite() => Adversaire(portee * 0.85f, -1f) != null;
        public override bool IAVeutUlti() => Adversaire(12f, -1f) != null;
    }
}
