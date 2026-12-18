using UnityEngine;

namespace Plouf
{
    /// <summary>Perle à ramasser : elle compte pour le score et charge l'ulti (8 perles = 1 ulti). Elle revient après quelques secondes.</summary>
    [RequireComponent(typeof(Collider))]
    public class Perle : MonoBehaviour
    {
        public float retour = 8f;

        Renderer rendu;
        Collider zone;
        Vector3 depart;
        float revientA = -1f;
        float phase;

        void Awake()
        {
            rendu = GetComponent<Renderer>();
            // les perles sont dessinées ensemble (GPU instancing, matériau Perle) seulement si elles ont les mêmes reflets :
            // avec les sondes de reflets, 40 perles à l'écran faisaient 25 à 33 dessins (une sonde par coin du niveau),
            // sans, 3 (aquarium, 2026-12-18). Elles brillent surtout par leur émission : à l'œil, pas de différence.
            rendu.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
            zone = GetComponent<Collider>();
            depart = transform.position;
            phase = Random.value * 6f;
        }

        void Update()
        {
            transform.position = depart + Vector3.up * Mathf.Sin(Time.time * 2f + phase) * 0.25f;
            if (revientA > 0f && Time.time >= revientA) Montrer(true);
        }

        void Montrer(bool visible)
        {
            rendu.enabled = visible;
            zone.enabled = visible;
            revientA = visible ? -1f : Time.time + retour;
        }

        void OnTriggerEnter(Collider autre)
        {
            var coureur = Bonus.Coureur(autre);
            if (coureur == null) return;
            coureur.Perles++;
            Sons.Joueur(coureur, "perle");
            var capacite = coureur.GetComponent<Capacite>();
            if (capacite != null) capacite.AjouterPerle();
            Montrer(false);
        }

        /// <summary>Toutes les perles reviennent (nouvelle course).</summary>
        public static void ToutesRemettre()
        {
            foreach (var p in FindObjectsByType<Perle>(FindObjectsSortMode.None)) p.Montrer(true);
        }
    }
}
