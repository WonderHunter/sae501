using System;
using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Le scooter sous-marin : on dirige à gauche et à droite, on pique et on remonte sous l'eau,
    /// on file à la surface du lagon et on vole quand on jaillit de l'eau.
    /// Les entrées (Gaz, Direction, Profondeur, Frein) sont écrites par PiloteJoueur ou PiloteIA.
    /// </summary>
    [RequireComponent(typeof(Rigidbody))]
    public class Seabob : MonoBehaviour
    {
        public const float NiveauMer = 0f;

        [Header("Vitesse (m/s)")]
        public float vitesseMax = 22f;
        public float vitesseTurbo = 34f;
        public float acceleration = 20f;
        public float freinage = 26f;
        public float vitesseArriere = 6f;

        [Header("Maniabilité")]
        public float virage = 125f;         // degrés par seconde
        [Tooltip("On tourne plus serré en freinant (B2 + stick)")]
        public float virageFrein = 1.4f;
        public float assietteMax = 40f;     // angle maximal pour piquer ou remonter
        public float vitesseAssiette = 5f;
        public float adherence = 7f;        // à quel point la trajectoire suit le nez (plus bas = ça glisse)
        public float graviteAir = 20f;

        [Header("Visuel")]
        public Transform modele;
        public Transform jet;

        // entrées
        [NonSerialized] public float Gaz;
        [NonSerialized] public float Direction;
        [NonSerialized] public float Profondeur;   // > 0 : remonter, < 0 : plonger
        [NonSerialized] public bool Frein;
        [NonSerialized] public bool Bloque = true;  // pendant le décompte
        [NonSerialized] public float FacteurVitesse = 1f;
        [NonSerialized] public bool Etourdi;        // touché par une capacité : il part en toupie et ne répond plus
        [NonSerialized] public bool Colle;          // collé sur place (bisou du blobfish)
        public bool Suspendu { get; private set; }  // au bout de l'hameçon (repêchage) : plus de physique, on est porté
        // écrits par Coureur selon l'endroit de la piste : hauteur de l'eau (égouts, cuvette, tuyaux pleins) et courant
        [NonSerialized] public float NiveauEau = NiveauMer;
        [NonSerialized] public Vector3 Courant;

        public bool Entrave => Etourdi || Colle;

        /// <summary>Accéléré par un anneau ou le cerceau du grand saut (il n'y a plus de turbo à déclencher).</summary>
        public bool EnTurbo => turboRestant > 0f;
        public bool EnLAir { get; private set; }
        public bool AuSol => Time.time - dernierContact < 0.15f;
        public float VitesseAvant => vitesseAvant;
        /// <summary>Force de l'accélération en cours (0 = vitesse tenue, 1.8 = départ arrêté, 2.5 = turbo).</summary>
        public float Elan { get; private set; }
        public float Lacet => lacet;
        public float Assiette => assiette;
        public Rigidbody Corps => corps;

        /// <summary>Appelé quand le seabob plonge dans l'eau après un saut (force de l'impact).</summary>
        public event Action<float> Plouf;

        /// <summary>Appelé quand le seabob tape le décor (direction qui l'éloigne du mur, force de 0 à 1).</summary>
        public event Action<Vector3, float> Cogne;

        Rigidbody corps;
        float vitesseAvant;
        float lacet;
        float assiette;
        float roulis;
        float turboRestant;
        float cabre;     // nez qui se lève quand ça pousse (degrés)
        float dernierContact = -10f;
        float tremplinJusqua;
        ParticleSystem bulles;
        ParticleSystem ecume;

        void Awake()
        {
            corps = GetComponent<Rigidbody>();
            corps.useGravity = false;
            corps.interpolation = RigidbodyInterpolation.Interpolate;
            corps.collisionDetectionMode = CollisionDetectionMode.ContinuousDynamic;
            corps.constraints = RigidbodyConstraints.FreezeRotation;
            lacet = transform.eulerAngles.y;
        }

        void Start()
        {
            if (jet != null)
            {
                bulles = Effets.Bulles(jet, 40f);
                ecume = Effets.Ecume(jet);
            }
        }

        public void Placer(Vector3 position, Vector3 direction)
        {
            direction.y = 0;
            lacet = Quaternion.LookRotation(direction.normalized).eulerAngles.y;
            assiette = 0f;
            vitesseAvant = 0f;
            turboRestant = 0f;
            corps.position = position;
            corps.rotation = Rotation();
            transform.SetPositionAndRotation(position, Rotation());
            corps.linearVelocity = Vector3.zero;
        }

        /// <summary>Coup d'accélération (anneau, cerceau du grand saut).</summary>
        public void Boost(float duree)
        {
            turboRestant = Mathf.Max(turboRestant, duree);
            vitesseAvant = Mathf.Max(vitesseAvant, vitesseMax);
        }

        /// <summary>Coup reçu : poussée (m/s) et perte d'une partie de la vitesse.</summary>
        public void Bousculer(Vector3 poussee, float vitesseGardee = 0.5f)
        {
            vitesseAvant *= vitesseGardee;
            turboRestant = 0f;
            corps.linearVelocity = corps.linearVelocity * vitesseGardee + poussee;
        }

        /// <summary>Tremplin : propulse vers le haut.</summary>
        public void Propulser(float vitesseVerticale)
        {
            var v = corps.linearVelocity;
            v.y = Mathf.Max(v.y, vitesseVerticale);
            corps.linearVelocity = v;
            tremplinJusqua = Time.time + 0.5f;
        }

        /// <summary>Geyser : poussée vers le haut tant qu'on est dedans.</summary>
        public void Pousser(float acceleration)
        {
            var v = corps.linearVelocity;
            v.y = Mathf.Min(v.y + acceleration * Time.fixedDeltaTime, 14f);
            corps.linearVelocity = v;
            tremplinJusqua = Time.time + 0.2f;
        }

        Quaternion Rotation() => Quaternion.Euler(-assiette, lacet, 0f);

        /// <summary>Accroché à l'hameçon (repêchage) : le corps ne bouge plus tout seul et ne touche plus rien ; on le porte.</summary>
        public void Suspendre(bool oui)
        {
            if (oui == Suspendu) return;
            Suspendu = oui;
            if (oui)
            {
                corps.linearVelocity = Vector3.zero;
                corps.collisionDetectionMode = CollisionDetectionMode.ContinuousSpeculative;  // (le continu n'existe pas en cinématique)
                corps.isKinematic = true;
                corps.detectCollisions = false;
                corps.interpolation = RigidbodyInterpolation.None;   // porté image par image, en phase avec l'hameçon
                vitesseAvant = 0f;
                turboRestant = 0f;
                Elan = 0f;
            }
            else
            {
                corps.isKinematic = false;
                corps.detectCollisions = true;
                corps.interpolation = RigidbodyInterpolation.Interpolate;
                corps.collisionDetectionMode = CollisionDetectionMode.ContinuousDynamic;
            }
        }

        /// <summary>Porté au bout du fil : position et orientation imposées (à chaque image).</summary>
        public void Porter(Vector3 position, Quaternion rotation)
        {
            transform.SetPositionAndRotation(position, rotation);
            corps.position = position;
            corps.rotation = rotation;
        }

        void FixedUpdate()
        {
            if (Suspendu) return;
            float dt = Time.fixedDeltaTime;
            Vector3 position = corps.position;
            bool etaitEnLAir = EnLAir;
            bool dansLEau = position.y < NiveauEau + 0.15f;
            EnLAir = !dansLEau && !AuSol;
            var v = corps.linearVelocity;

            // étourdi ou collé : on ne répond plus aux commandes
            float gaz = Entrave ? 0f : Gaz;
            float direction = Entrave ? 0f : Direction;
            float profondeur = Entrave ? 0f : Profondeur;
            bool frein = !Entrave && Frein;
            if (Entrave) turboRestant = 0f;

            // vitesse voulue
            float vmax = (EnTurbo ? vitesseTurbo : vitesseMax) * FacteurVitesse;
            float cible = 0f;
            if (!Bloque)
            {
                if (frein) cible = vitesseAvant > 1f ? 0f : -vitesseArriere;
                else cible = gaz * vmax;
                if (EnTurbo) cible = vmax;
            }
            // on part fort puis les derniers m/s viennent lentement (0 à fond en 1,9 s) : c'est ce qui fait sentir la poussée
            float relance = EnTurbo ? 2.5f : Mathf.Lerp(1.8f, 0.1f, vitesseAvant / Mathf.Max(vmax, 1f));
            float taux = cible > vitesseAvant ? acceleration * relance : (frein ? freinage : acceleration * 0.6f);
            if (Colle) taux = freinage * 3f;
            if (!dansLEau && AuSol) cible *= 0.4f;  // sur le sable de la plage : ça frotte
            float avantPas = vitesseAvant;
            vitesseAvant = Mathf.MoveTowards(vitesseAvant, cible, taux * dt);
            Elan = Mathf.Clamp((vitesseAvant - avantPas) / (acceleration * dt), 0f, 2.5f);

            // direction
            float sens = vitesseAvant < -0.5f ? -1f : 1f;
            float maniabilite = Mathf.Lerp(0.75f, 1f, Mathf.Clamp01(Mathf.Abs(vitesseAvant) / 6f));
            if (frein && vitesseAvant > 1f) maniabilite *= virageFrein;
            lacet += direction * virage * maniabilite * (EnLAir ? 0.6f : 1f) * sens * dt;

            // assiette : on pique et on remonte sous l'eau, le nez suit la trajectoire en l'air
            float assietteCible;
            if (EnLAir)
            {
                var plat = new Vector3(v.x, 0, v.z).magnitude;
                assietteCible = Mathf.Clamp(Mathf.Atan2(v.y, Mathf.Max(plat, 1f)) * Mathf.Rad2Deg, -45f, 45f);
            }
            else
            {
                assietteCible = profondeur * assietteMax;
                if (position.y > NiveauEau - 0.8f) assietteCible = Mathf.Min(assietteCible, 8f);  // à la surface, on reste sur l'eau
                if (AuSol && assietteCible < 0f) assietteCible *= 0.3f;
            }
            assiette = Mathf.Lerp(assiette, assietteCible, 1f - Mathf.Exp(-vitesseAssiette * dt));

            var rotation = Rotation();
            var avant = rotation * Vector3.forward;

            if (dansLEau)
            {
                var voulu = avant * vitesseAvant + (Entrave ? Vector3.zero : Courant);
                v = Vector3.Lerp(v, voulu, 1f - Mathf.Exp(-adherence * dt));
                // la surface fait plafond, sauf si on remonte très vite (on jaillit) ou qu'on glisse sur un tremplin
                bool libre = AuSol || Time.time < tremplinJusqua || v.y > 7f;
                if (!libre && position.y > NiveauEau - 0.1f && v.y > 0f)
                    v.y = Mathf.Min(v.y, (NiveauEau - 0.1f - position.y) * 6f);
                if (etaitEnLAir && v.y < -2f)
                {
                    Plouf?.Invoke(-v.y);
                    v.y *= 0.35f;
                }
            }
            else
            {
                v += Vector3.down * graviteAir * dt;
                var plat = new Vector3(avant.x, 0, avant.z).normalized * vitesseAvant;
                var horizontal = Vector3.Lerp(new Vector3(v.x, 0, v.z), plat, 1f - Mathf.Exp(-1.2f * dt));
                v = new Vector3(horizontal.x, v.y, horizontal.z);
                if (AuSol) vitesseAvant = Mathf.MoveTowards(vitesseAvant, 0f, 8f * dt);
            }

            if (Colle) v = Vector3.Lerp(v, Vector3.zero, 1f - Mathf.Exp(-12f * dt));

            corps.linearVelocity = v;
            corps.MoveRotation(rotation);
            turboRestant -= dt;
        }

        float vrille;   // tonneaux quand il est étourdi (degrés)

        void Update()
        {
            if (modele != null)
            {
                float vise = Entrave ? 0f : -Direction * 25f * Mathf.Clamp01(Mathf.Abs(vitesseAvant) / 10f);
                roulis = Mathf.Lerp(roulis, vise, 1f - Mathf.Exp(-6f * Time.deltaTime));
                // étourdi : on flotte, donc il part en vrille sur le côté (autour de l'axe du seabob),
                // puis se remet à l'endroit par le plus court
                if (Etourdi) vrille = Mathf.Repeat(vrille + 760f * Time.deltaTime, 360f);
                else vrille = Mathf.LerpAngle(vrille, 0f, 1f - Mathf.Exp(-7f * Time.deltaTime));
                cabre = Mathf.Lerp(cabre, Elan * 6f, 1f - Mathf.Exp(-9f * Time.deltaTime));
                modele.localRotation = Quaternion.Euler(-cabre, 0f, roulis + vrille);
            }
            if (bulles != null)
            {
                var em = bulles.emission;
                bool sousLEau = transform.position.y < NiveauEau - 0.5f;
                em.rateOverTime = sousLEau ? (8f + Mathf.Abs(vitesseAvant) * (EnTurbo ? 4f : 2f) + Elan * 120f) * Qualite.Particules : 0f;
                var em2 = ecume.emission;
                em2.rateOverTime = (!sousLEau && !EnLAir && Mathf.Abs(vitesseAvant) > 3f) ? (30f + Elan * 60f) * Qualite.Particules : 0f;
            }
        }

        /// <summary>Choc contre le décor : FixedUpdate réimpose vitesseAvant à chaque pas, donc sans ça un mur ne ralentissait pas.</summary>
        void OnCollisionEnter(Collision collision)
        {
            if (collision.rigidbody != null) return;  // un autre coureur : la physique s'en charge
            var avant = Rotation() * Vector3.forward;
            foreach (var contact in collision.contacts)
            {
                if (contact.normal.y > 0.35f) continue;  // le sol
                // de face on perd 70 % de la vitesse, en frôlant presque rien
                float choc = Mathf.Clamp01(-Vector3.Dot(avant, contact.normal));
                Cogne?.Invoke(contact.normal, choc * Mathf.Clamp01(Mathf.Abs(vitesseAvant) / vitesseMax));
                vitesseAvant *= 1f - 0.7f * choc;
                if (choc > 0.5f) turboRestant = 0f;
                break;
            }
        }

        void OnCollisionStay(Collision collision)
        {
            foreach (var contact in collision.contacts)
                if (contact.normal.y > 0.35f) { dernierContact = Time.time; break; }
        }
    }
}
