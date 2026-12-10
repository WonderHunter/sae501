using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Caméra derrière le coureur. Elle suit ses virages, un peu ses plongées, et ne traverse pas les parois.
    /// Trois garde-fous :
    ///  - la position voulue ET la position lissée sont ramenées devant ce qui les sépare du coureur
    ///    (dans un virage de tuyau, le lissage coupait la courbe et passait derrière la paroi) ;
    ///  - jamais à cheval sur la surface de l'eau (l'image était coupée en deux par la ligne d'eau) ;
    ///  - le milieu où est la caméra (air ou eau, et lequel) se lit là où est la caméra, pas là où est le coureur :
    ///    le brouillard sous-marin ne s'allume plus quand le coureur plonge dans un tuyau alors que la caméra est dans l'air.
    /// </summary>
    [RequireComponent(typeof(Camera))]
    public class CameraPoursuite : MonoBehaviour
    {
        public Transform cible;
        public float distance = 7f;
        public float hauteur = 2.6f;
        public float regardDevant = 6f;
        public float souplesse = 6f;
        public float champ = 62f;
        public float champTurbo = 74f;
        [Tooltip("Ce qui bloque la caméra (les parois)")]
        public LayerMask obstacles = 1;
        [Tooltip("Rayon de la caméra contre les parois (m)")]
        public float rayon = 0.45f;
        [Tooltip("Distance minimale à la surface de l'eau (m)")]
        public float margeSurface = 0.45f;

        public Camera Camera { get; private set; }
        /// <summary>Le coureur suivi.</summary>
        public Coureur Coureur { get; private set; }
        /// <summary>Avancement de la caméra elle-même sur la piste (m) et hauteur de l'eau là où elle est.</summary>
        public float SCamera { get; private set; }
        public float NiveauEau { get; private set; }
        public bool AMesure { get; private set; }

        Seabob seabob;

        void Awake() => Camera = GetComponent<Camera>();

        public void Suivre(Transform nouvelleCible, bool immediat = true)
        {
            cible = nouvelleCible;
            seabob = cible != null ? cible.GetComponent<Seabob>() : null;
            Coureur = cible != null ? cible.GetComponent<Coureur>() : null;
            AMesure = false;
            if (immediat && cible != null) Placer(1f, 1f);
        }

        void LateUpdate()
        {
            if (cible == null) return;
            float k = 1f - Mathf.Exp(-souplesse * Time.deltaTime);
            Placer(k, Mathf.Clamp01(k * 1.6f));
            float vise = seabob != null && seabob.EnTurbo ? champTurbo : champ;
            Camera.fieldOfView = Mathf.Lerp(Camera.fieldOfView, vise, 1f - Mathf.Exp(-4f * Time.deltaTime));
        }

        void Placer(float k, float kRotation)
        {
            float lacet = seabob != null ? seabob.Lacet : cible.eulerAngles.y;
            float assiette = seabob != null ? seabob.Assiette * 0.5f : 0f;
            var rotation = Quaternion.Euler(-assiette, lacet, 0f);
            var depuis = cible.position + Vector3.up * 1.5f;
            var voulu = Degager(depuis, cible.position - rotation * Vector3.forward * distance + Vector3.up * hauteur);
            var position = Degager(depuis, Vector3.Lerp(transform.position, voulu, k));
            transform.position = HorsDeLaSurface(position);
            var regard = cible.position + rotation * Vector3.forward * regardDevant + Vector3.up * 1.2f;
            transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(regard - transform.position), kRotation);
        }

        /// <summary>Point le plus loin possible vers 'vers' sans que la caméra (une petite sphère) touche une paroi.</summary>
        Vector3 Degager(Vector3 depuis, Vector3 vers)
        {
            var trajet = vers - depuis;
            float d = trajet.magnitude;
            if (d < 1e-3f) return vers;
            var direction = trajet / d;
            if (Physics.SphereCast(depuis, rayon, direction, out var touche, d, obstacles, QueryTriggerInteraction.Ignore))
                return depuis + direction * Mathf.Max(0.3f, touche.distance - 0.05f);
            return vers;
        }

        Vector3 HorsDeLaSurface(Vector3 p)
        {
            var piste = Piste.Instance;
            if (piste == null || piste.Donnees == null || Coureur == null) return p;
            SCamera = piste.Projeter(p, Coureur.S - distance * 0.7f, 30f);
            NiveauEau = piste.Surface(SCamera, p);
            AMesure = true;
            float ecart = p.y - NiveauEau;
            if (Mathf.Abs(ecart) < margeSurface)
            {
                // du côté du coureur : s'il nage sous l'eau la caméra plonge avec lui, sinon elle reste au-dessus
                bool dessous = cible.position.y < NiveauEau - 0.4f;
                p.y = NiveauEau + (dessous ? -margeSurface : margeSurface);
            }
            return p;
        }
    }
}
