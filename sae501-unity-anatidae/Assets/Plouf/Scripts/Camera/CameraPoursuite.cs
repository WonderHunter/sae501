using UnityEngine;

namespace Plouf
{
    /// <summary>Caméra derrière le coureur. Elle suit ses virages, un peu ses plongées, et ne passe jamais sous le sol.</summary>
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
        [Tooltip("Ce qui bloque la caméra (le sol)")]
        public LayerMask obstacles = 1;

        public Camera Camera { get; private set; }
        /// <summary>Le coureur suivi (pour savoir dans quelle eau est la caméra).</summary>
        public Coureur Coureur { get; private set; }
        Seabob seabob;

        void Awake() => Camera = GetComponent<Camera>();

        public void Suivre(Transform nouvelleCible, bool immediat = true)
        {
            cible = nouvelleCible;
            seabob = cible != null ? cible.GetComponent<Seabob>() : null;
            Coureur = cible != null ? cible.GetComponent<Coureur>() : null;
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
            var voulu = cible.position - rotation * Vector3.forward * distance + Vector3.up * hauteur;

            var depuis = cible.position + Vector3.up * 1.5f;
            var trajet = voulu - depuis;
            if (Physics.SphereCast(depuis, 0.4f, trajet.normalized, out var touche, trajet.magnitude, obstacles, QueryTriggerInteraction.Ignore))
                voulu = touche.point + touche.normal * 0.6f;

            transform.position = Vector3.Lerp(transform.position, voulu, k);
            var regard = cible.position + rotation * Vector3.forward * regardDevant + Vector3.up * 1.2f;
            transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(regard - transform.position), kRotation);
        }
    }
}
