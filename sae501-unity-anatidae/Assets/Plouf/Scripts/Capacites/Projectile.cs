using System;
using System.Collections.Generic;
using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Ce que lancent les ultis : piquants, perles, bisou, pince boomerang.
    /// Va tout droit, ou suit une trajectoire / une cible (Trajectoire). Touche les coureurs qui passent à portée
    /// (pas besoin de la physique : il n'y a que 6 coureurs).
    /// </summary>
    public class Projectile : MonoBehaviour
    {
        public Coureur auteur;
        public Vector3 vitesse;
        public float vie = 2f;
        public float rayon = 1.2f;
        [Tooltip("Continue après avoir touché (boomerang)")]
        public bool traverse;
        [Tooltip("Rotation du modèle sur lui-même (degrés par seconde)")]
        public Vector3 tourne;

        /// <summary>Appelé quand un coureur est touché.</summary>
        public Action<Coureur> Touche;
        /// <summary>Position imposée en fonction du temps écoulé (boomerang), sinon il avance avec 'vitesse'.</summary>
        public Func<float, Vector3> Trajectoire;
        /// <summary>Correction de la vitesse à chaque image (bisou à tête chercheuse).</summary>
        public Func<Projectile, Vector3> Guidage;

        Transform modele;
        float age;
        readonly HashSet<Coureur> deja = new HashSet<Coureur>();

        public static Projectile Lancer(string nom, Mesh mesh, Material materiau, Vector3 position, Vector3 vitesse, Coureur auteur,
                                        float vie, float echelle = 1f)
        {
            var go = new GameObject(nom);
            go.transform.SetPositionAndRotation(position, Quaternion.LookRotation(vitesse.sqrMagnitude > 0.01f ? vitesse : Vector3.forward));
            var p = go.AddComponent<Projectile>();
            p.vitesse = vitesse;
            p.auteur = auteur;
            p.vie = vie;
            var m = new GameObject("Modele");
            m.transform.SetParent(go.transform, false);
            m.transform.localScale = Vector3.one * echelle;
            if (mesh != null)
            {
                m.AddComponent<MeshFilter>().sharedMesh = mesh;
                var rendu = m.AddComponent<MeshRenderer>();
                rendu.sharedMaterial = materiau;
                rendu.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }
            p.modele = m.transform;
            return p;
        }

        void Update()
        {
            float dt = Time.deltaTime;
            age += dt;
            if (Trajectoire != null)
            {
                var avant = transform.position;
                transform.position = Trajectoire(age);
                vitesse = (transform.position - avant) / Mathf.Max(dt, 1e-4f);
            }
            else
            {
                if (Guidage != null) vitesse = Guidage(this);
                transform.position += vitesse * dt;
            }
            if (vitesse.sqrMagnitude > 0.01f) transform.rotation = Quaternion.LookRotation(vitesse);
            if (tourne != Vector3.zero) modele.Rotate(tourne * dt, Space.Self);

            var course = Course.Instance;
            if (course != null)
                foreach (var c in course.coureurs)
                {
                    if (c == auteur || deja.Contains(c)) continue;
                    if ((c.transform.position + Vector3.up * 0.3f - transform.position).sqrMagnitude > (rayon + 0.9f) * (rayon + 0.9f)) continue;
                    if (c.GetComponent<Statut>().Invisible) continue;
                    deja.Add(c);
                    Touche?.Invoke(c);
                    if (!traverse)
                    {
                        Destroy(gameObject);
                        return;
                    }
                }
            if (age > vie) Destroy(gameObject);
        }
    }
}
