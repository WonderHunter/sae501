using UnityEngine;

namespace Plouf
{
    /// <summary>Anneau lumineux : on passe dedans, coup d'accélération (il n'en reste que 3 sur le circuit).
    /// Des traits de lumière y filent en continu dans le sens de la course, et s'emballent quand quelqu'un passe.</summary>
    [RequireComponent(typeof(Collider))]
    public class AnneauTurbo : MonoBehaviour
    {
        public float duree = 1.4f;

        ParticleSystem traits;
        float emballe;   // 1 au passage d'un coureur, redescend à 0

        void Start()
        {
            var sphere = GetComponent<SphereCollider>();
            if (Effets.Materiau != null && sphere != null) traits = Effets.Aspiration(transform, sphere.radius);
        }

        void Update()
        {
            if (traits == null || emballe <= 0f) return;
            emballe = Mathf.Max(0f, emballe - Time.deltaTime * 1.6f);
            var main = traits.main;
            main.simulationSpeed = 1f + 2.5f * emballe;
        }

        void OnTriggerEnter(Collider autre)
        {
            var seabob = Bonus.Seabob(autre);
            if (seabob == null) return;
            seabob.Boost(duree);
            Sons.Joueur(seabob.GetComponent<Coureur>(), "turbo");
            var gelee = seabob.GetComponent<Gelee>();
            if (gelee != null) gelee.Etirer(0.35f);
            if (traits != null)
            {
                emballe = 1f;
                traits.Emit(Qualite.Nombre(20, 6));
            }
        }
    }
}
