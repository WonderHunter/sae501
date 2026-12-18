using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// La capacité (B5) et l'ultime (B6) d'un perso. Chaque perso a sa sous-classe (CapaciteGlobe, CapaciteCrabe...).
    /// La capacité se recharge en 15 s ; l'ulti se charge avec les perles (8 perles = 1 ulti) et ne sert que 4 fois par course.
    /// Les animations viennent de Blender (crea/outils/animer.py) : états Rouler, Capacite, Ulti, Touche de l'Animator.
    /// Les durées et les moments clés ci-dessous sont les mêmes que dans animer.py (DUREES, TIRS...).
    /// </summary>
    [RequireComponent(typeof(Coureur))]
    public abstract class Capacite : MonoBehaviour
    {
        [Tooltip("Secondes entre deux capacités")]
        public float recharge = 15f;
        [Tooltip("Perles à ramasser pour remplir la jauge d'ulti")]
        public int perlesParUlti = 8;
        [Tooltip("Nombre d'ultis au maximum par course")]
        public int ultiMax = 4;
        public Animator animateur;
        [Tooltip("Matériau des projectiles (couleurs des sommets)")]
        public Material materiau;

        public abstract string NomCapacite { get; }
        public abstract string NomUlti { get; }
        /// <summary>Ce que fait la capacité, en une phrase (écran de sélection).</summary>
        public abstract string TexteCapacite { get; }
        /// <summary>Ce que fait l'ulti, en une phrase (écran de sélection).</summary>
        public abstract string TexteUlti { get; }

        /// <summary>0 juste après usage, 1 quand la capacité est prête.</summary>
        public float Recharge01 => occupe ? 0f : Mathf.Clamp01(1f - (pretA - Time.time) / recharge);
        public float Ulti01 { get; private set; }
        public bool Prete => !occupe && Time.time >= pretA;
        public bool UltiPrete => !occupe && Ulti01 >= 1f && UltisRestants > 0;
        public int UltisRestants => Mathf.Max(0, ultiMax - ultisLances);
        public bool Occupe => occupe;

        protected Coureur coureur;
        protected Seabob seabob;
        protected Statut statut;
        protected Gelee gelee;
        bool occupe;
        float pretA;
        int ultisLances;
        float debut;
        readonly Dictionary<string, Transform> os = new Dictionary<string, Transform>();

        protected virtual void Awake()
        {
            coureur = GetComponent<Coureur>();
            seabob = GetComponent<Seabob>();
            statut = GetComponent<Statut>();
            gelee = GetComponent<Gelee>();
        }

        bool PeutAgir => !seabob.Bloque && !statut.Entrave;

        public bool Utiliser()
        {
            if (!Prete || !PeutAgir) return false;
            occupe = true;
            Jouer("Capacite");
            Crier(false);
            Sons.Joueur(coureur, "capacite");
            StartCoroutine(Derouler(DeroulerCapacite(), false));
            return true;
        }

        /// <summary>visee : axe vertical du stick au moment du tir (tiré vers soi = vers l'arrière, comme les carapaces).</summary>
        public bool UtiliserUlti(float visee = 0f)
        {
            if (!UltiPrete || !PeutAgir) return false;
            Ulti01 = 0f;
            ultisLances++;
            occupe = true;
            Jouer("Ulti");
            Crier(true);
            Sons.Joueur(coureur, "ulti");
            StartCoroutine(Derouler(DeroulerUlti(visee), true));
            return true;
        }

        IEnumerator Derouler(IEnumerator action, bool ulti)
        {
            debut = Time.time;
            yield return action;
            occupe = false;
            if (!ulti) pretA = Time.time + recharge;
        }

        protected abstract IEnumerator DeroulerCapacite();
        protected abstract IEnumerator DeroulerUlti(float visee);

        /// <summary>Retour à l'état de départ (nouvelle course, écran titre).</summary>
        public void Reinitialiser()
        {
            StopAllCoroutines();
            occupe = false;
            pretA = 0f;
            Ulti01 = 0f;
            ultisLances = 0;
            Finir();
            if (animateur != null && animateur.isActiveAndEnabled) animateur.Play("Rouler", 0, 0f);
        }

        /// <summary>Au départ de la course : la capacité commence en recharge (15 s), pour qu'on ne s'en serve pas sur la ligne.</summary>
        public void ChargerAuDepart() => pretA = Time.time + recharge;

        /// <summary>Défait ce que la capacité a changé (matériau, collisions...).</summary>
        protected virtual void Finir() { }

        public void JouerTouche()
        {
            if (!occupe) Jouer("Touche");
        }

        public void AjouterUlti(float quantite) => Ulti01 = Mathf.Clamp01(Ulti01 + quantite);

        /// <summary>Une perle ramassée : un huitième de la jauge d'ulti (rien quand les 4 ultis de la course sont utilisées).</summary>
        public void AjouterPerle()
        {
            if (UltisRestants > 0) AjouterUlti(1f / Mathf.Max(1, perlesParUlti));
        }

        // -----------------------------------------------------------------
        // Pour l'IA : est-ce le bon moment ?
        // -----------------------------------------------------------------
        public virtual bool IAVeutCapacite() => Adversaire(4.5f, -1f) != null;
        public virtual bool IAVeutUlti() => Adversaire(35f, 0.85f) != null;

        // -----------------------------------------------------------------
        // Outils pour les sous-classes
        // -----------------------------------------------------------------
        protected void Jouer(string etat)
        {
            if (animateur != null && animateur.isActiveAndEnabled) animateur.CrossFadeInFixedTime(etat, 0.06f, 0, 0f);
        }

        /// <summary>Secondes écoulées depuis le début de la capacité en cours.</summary>
        protected float Ecoule => Time.time - debut;

        /// <summary>Attend jusqu'à t secondes après le début de la capacité.</summary>
        protected IEnumerator A(float t)
        {
            while (Time.time - debut < t) yield return null;
        }

        /// <summary>Un os du squelette (Bouche, Pince_D, Langue_3...), ou le coureur lui-même s'il n'existe pas.</summary>
        protected Transform Os(string nom)
        {
            if (os.TryGetValue(nom, out var t) && t != null) return t;
            t = animateur != null ? Chercher(animateur.transform, nom) : null;
            os[nom] = t != null ? t : transform;
            return os[nom];
        }

        static Transform Chercher(Transform parent, string nom)
        {
            if (parent.name == nom) return parent;
            foreach (Transform enfant in parent)
            {
                var t = Chercher(enfant, nom);
                if (t != null) return t;
            }
            return null;
        }

        protected IEnumerable<Coureur> Adversaires()
        {
            var course = Course.Instance;
            if (course == null) yield break;
            foreach (var c in course.coureurs)
                if (c != coureur && !c.Fini) yield return c;
        }

        /// <summary>L'adversaire visible le plus proche à moins de 'portee', dans un cône devant (cosinus minimal ; -1 = tout autour).</summary>
        protected Coureur Adversaire(float portee, float cosinus, Vector3? direction = null)
        {
            var d = direction ?? transform.forward;
            Coureur meilleur = null;
            float mieux = portee;
            foreach (var c in Adversaires())
            {
                var vers = c.transform.position - transform.position;
                float dist = vers.magnitude;
                if (dist > mieux || c.GetComponent<Statut>().Invisible) continue;
                if (cosinus > -1f && Vector3.Dot(vers / Mathf.Max(dist, 0.01f), d) < cosinus) continue;
                meilleur = c;
                mieux = dist;
            }
            return meilleur;
        }

        /// <summary>Les adversaires visibles à moins de 'portee', du plus proche au plus loin (au plus 'max').</summary>
        protected List<Coureur> Proches(float portee, int max)
        {
            var liste = new List<Coureur>();
            foreach (var c in Adversaires())
                if (!c.GetComponent<Statut>().Invisible && (c.transform.position - transform.position).magnitude < portee) liste.Add(c);
            liste.Sort((a, b) => (a.transform.position - transform.position).sqrMagnitude.CompareTo((b.transform.position - transform.position).sqrMagnitude));
            if (liste.Count > max) liste.RemoveRange(max, liste.Count - max);
            return liste;
        }

        static Vector3 CorpsDe(Coureur c)
        {
            var g = c.GetComponent<Gelee>();
            return g != null ? g.CentreCorps : c.transform.position + Vector3.up * 1.1f;
        }

        /// <summary>Le visage d'un coureur (pour les gifles).</summary>
        protected static Vector3 Visage(Coureur c) => CorpsDe(c) + c.transform.forward * 0.85f + Vector3.up * 0.1f;

        /// <summary>Les fesses d'un coureur (pour les claques de la pieuvre).</summary>
        protected static Vector3 Fesses(Coureur c) => CorpsDe(c) - c.transform.forward * 0.9f - Vector3.up * 0.25f;

        /// <summary>Le côté du corps qui fait face à 'depuis' (pour la pince).</summary>
        protected static Vector3 Flanc(Coureur c, Vector3 depuis)
        {
            var centre = CorpsDe(c);
            var vers = depuis - centre;
            vers.y = 0f;
            return centre + (vers.sqrMagnitude > 0.01f ? vers.normalized : c.transform.right) * 0.8f;
        }

        /// <summary>
        /// L'onomatopée du lancement (POUF !, ZING !...), à côté de soi : une seule, au moment où l'on appuie.
        /// Image Resources/Onomatopees/&lt;perso&gt;_capacite ou _ulti (globe, clown, pieuvre, crabe, blobfish, huitre).
        /// </summary>
        void Crier(bool ulti)
            => Onomatopees.Afficher(coureur, GetType().Name.Replace("Capacite", "").ToLowerInvariant() + (ulti ? "_ulti" : "_capacite"));

        protected bool Frapper(Coureur c, float etourdi, Vector3 poussee, float colle = 0f, float vitesseGardee = 0.5f)
            => c.GetComponent<Statut>().Toucher(coureur, etourdi, poussee, colle, vitesseGardee);

        protected Projectile Lancer(string nom, Mesh mesh, Vector3 position, Vector3 vitesse, float vie, float echelle = 1f)
            => Projectile.Lancer(nom, mesh, materiau, position, vitesse, coureur, vie, echelle);

        /// <summary>Direction de tir : devant, ou derrière si le stick est tiré vers soi.</summary>
        protected Vector3 Visee(float visee) => visee < -0.5f ? -transform.forward : transform.forward;
    }
}

