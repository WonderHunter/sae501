using UnityEngine;

namespace Plouf
{
    /// <summary>Perle à ramasser : elle compte pour le score et remplit la jauge de turbo. Elle revient après quelques secondes.</summary>
    [RequireComponent(typeof(Collider))]
    public class Perle : MonoBehaviour
    {
        public float jauge = 0.2f;
        public float retour = 8f;

        Renderer rendu;
        Collider zone;
        Vector3 depart;
        float revientA = -1f;
        float phase;

        void Awake()
        {
            rendu = GetComponent<Renderer>();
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
            coureur.Seabob.AjouterJauge(jauge);
            Montrer(false);
        }

        /// <summary>Toutes les perles reviennent (nouvelle course).</summary>
        public static void ToutesRemettre()
        {
            foreach (var p in FindObjectsByType<Perle>(FindObjectsSortMode.None)) p.Montrer(true);
        }
    }
}
