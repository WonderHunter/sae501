using System.Collections;
using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Pieuvre. Capacité : 4 claques sur les fesses des voisins : à chaque fois, une tentacule s'étire jusqu'à leur derrière (CLAC !).
    /// Ulti : invisible et intouchable pendant 5 s (on la voit à peine, les attaques et les coureurs la traversent).
    /// </summary>
    public class CapacitePieuvre : Capacite
    {
        [Tooltip("Matériau transparent (shader Plouf/Fantome)")]
        public Material fantome;
        public float dureeInvisible = 5f;
        public float portee = 7.5f;

        static readonly float[] Claques = { 0.25f, 0.42f, 0.6f, 0.75f };   // contacts (= CLAQUES dans animer.py)
        static readonly string[] Mots = { "CLAC !", "SCHLAK !", "CLAC !", "PAF !" };

        Renderer[] rendus;
        Material[] avant;
        Material instance;
        bool cachee;

        public override string NomCapacite => "CLAQUES";
        public override string NomUlti => "INVISIBLE";
        public override string TexteCapacite => "Quatre claques sur les fesses des voisins, à droite et à gauche.";
        public override string TexteUlti => "Invisible et intouchable pendant 5 s : tout la traverse.";

        protected override IEnumerator DeroulerCapacite()   // animation de 0,9 s
        {
            var cibles = Proches(portee, 2);
            if (cibles.Count == 0) Crier("FLAP FLAP !", Color.white, Ui.Violet, 0.8f);
            for (int i = 0; i < Claques.Length && cibles.Count > 0; i++)
            {
                yield return A(Claques[i] - 0.19f);
                var victime = cibles[i % cibles.Count];
                var mot = Mots[i];
                bool lance = gelee != null && gelee.Frapper("Tentacule", () => Fesses(victime), () => Fesser(victime, mot), 0.1f, 0.09f, 0.05f, 0.28f);
                if (!lance)
                {
                    yield return A(Claques[i]);
                    Fesser(victime, mot);
                }
            }
            yield return A(0.9f);
        }

        void Fesser(Coureur c, string mot)
        {
            if ((c.transform.position - transform.position).magnitude > portee * 1.4f) return;
            // une claque sur les fesses : il saute en avant
            Frapper(c, 0.6f, c.transform.forward * 7f + Vector3.up * 3.5f, cri: mot, vitesseGardee: 0.7f);
        }

        protected override IEnumerator DeroulerUlti(float visee)   // animation de 0,6 s, puis 5 s invisible
        {
            statut.RendreInvisible(dureeInvisible + 0.4f);
            Crier("POUF !", Color.white, Ui.Violet, 1.1f);
            Effets.Pouf(Os("Corps").position);
            yield return A(0.25f);
            Cacher(true);
            while (Ecoule < 0.25f + dureeInvisible)
            {
                if (instance != null) instance.SetFloat("_Opacite", 0.14f + 0.06f * Mathf.Sin(Time.time * 7f));
                yield return null;
            }
            Cacher(false);
            Effets.Pouf(Os("Corps").position);
            Crier("TADAAA !", Ui.Jaune, Ui.Violet, 1f);
            if (gelee != null) gelee.Etirer(0.5f);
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
