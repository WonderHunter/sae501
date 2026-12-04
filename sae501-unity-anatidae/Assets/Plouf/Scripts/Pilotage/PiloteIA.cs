using UnityEngine;

namespace Plouf
{
    /// <summary>Adversaire : vise un point devant lui sur la piste, avec un petit écart qui varie, et utilise son turbo.</summary>
    public class PiloteIA : MonoBehaviour
    {
        [Tooltip("Part de la vitesse maximale (0,85 = prudent, 1 = à fond)")]
        [Range(0.7f, 1.05f)] public float talent = 0.92f;
        /// <summary>Niveau de tous les adversaires, réglé depuis l'admin (Reglages) : multiplie le talent de chacun.</summary>
        public static float Niveau = 1f;

        Seabob seabob;
        Coureur coureur;
        float graine;

        void Awake()
        {
            seabob = GetComponent<Seabob>();
            coureur = GetComponent<Coureur>();
            graine = Random.value * 100f;
        }

        void OnDisable()
        {
            if (seabob == null) return;
            seabob.Gaz = 0f;
            seabob.Direction = 0f;
            seabob.Profondeur = 0f;
        }

        void FixedUpdate()
        {
            var piste = Piste.Instance;
            if (piste == null) return;
            float vitesse = Mathf.Max(seabob.VitesseAvant, 8f);
            float avance = 9f + vitesse * 0.5f;
            float decalage = (Mathf.PerlinNoise(graine, Time.time * 0.07f) - 0.5f) * 9f;
            var cible = piste.Position(coureur.S + avance, decalage, 1.3f);
            var vers = cible - transform.position;

            var avantPlat = Vector3.ProjectOnPlane(transform.forward, Vector3.up);
            float angle = Vector3.SignedAngle(avantPlat, Vector3.ProjectOnPlane(vers, Vector3.up), Vector3.up);
            seabob.Direction = Mathf.Clamp(angle / 22f, -1f, 1f);

            float plat = new Vector2(vers.x, vers.z).magnitude;
            float angleVertical = Mathf.Atan2(vers.y, plat) * Mathf.Rad2Deg;
            seabob.Profondeur = Mathf.Clamp(angleVertical / seabob.assietteMax * 1.5f, -1f, 1f);

            seabob.Gaz = Mathf.Abs(angle) > 55f ? 0.55f : 1f;
            seabob.Frein = false;

            // l'élastique : les adversaires attendent un peu les joueurs ou les rattrapent
            float facteur = talent * Niveau;
            var course = Course.Instance;
            if (course != null && course.AvecJoueurs)
            {
                float ecart = coureur.Distance - course.DistanceMeilleurJoueur();
                if (ecart > 60f) facteur *= 0.88f;
                else if (ecart < -80f) facteur *= 1.07f;
            }
            coureur.FacteurPilote = facteur;

            // capacités : l'IA regarde deux fois par seconde si c'est le bon moment, avec un peu de hasard
            if (capacite != null && Time.time > prochainReflexe)
            {
                prochainReflexe = Time.time + 0.5f;
                if (capacite.Prete && Random.value < 0.45f && capacite.IAVeutCapacite()) capacite.Utiliser();
                else if (capacite.UltiPrete && Random.value < 0.35f && capacite.IAVeutUlti()) capacite.UtiliserUlti();
            }
        }

        Capacite capacite;
        float prochainReflexe;

        void Start() => capacite = GetComponent<Capacite>();
    }
}
