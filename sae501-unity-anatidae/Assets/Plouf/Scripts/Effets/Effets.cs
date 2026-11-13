using UnityEngine;

namespace Plouf
{
    /// <summary>Petits effets de particules fabriqués par code : bulles, écume, gerbes d'eau, colonne du geyser.</summary>
    public static class Effets
    {
        /// <summary>Matériau des particules (assigné par la course au démarrage).</summary>
        public static Material Materiau;

        static readonly Color Bulle = new Color(0.85f, 0.98f, 1f, 0.75f);

        static ParticleSystem Creer(string nom, Transform parent, Vector3 position, Quaternion rotation)
        {
            var go = new GameObject(nom);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = position;
            go.transform.localRotation = rotation;
            var ps = go.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            var rendu = go.GetComponent<ParticleSystemRenderer>();
            if (Materiau != null) rendu.sharedMaterial = Materiau;
            return ps;
        }

        /// <summary>Traînée de bulles derrière le jet (le taux est réglé par le seabob).</summary>
        public static ParticleSystem Bulles(Transform jet, float taux)
        {
            var ps = Creer("Bulles", jet, Vector3.zero, Quaternion.Euler(0f, 180f, 0f));
            var main = ps.main;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.8f, 1.6f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(0.5f, 2f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.1f, 0.35f);
            main.startColor = Bulle;
            main.gravityModifier = -0.12f;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.maxParticles = 300;
            var forme = ps.shape;
            forme.shapeType = ParticleSystemShapeType.Cone;
            forme.angle = 14f;
            forme.radius = 0.12f;
            var em = ps.emission;
            em.rateOverTime = taux;
            ps.Play();
            return ps;
        }

        /// <summary>Écume blanche quand on file à la surface.</summary>
        public static ParticleSystem Ecume(Transform jet)
        {
            var ps = Creer("Ecume", jet, Vector3.zero, Quaternion.Euler(-30f, 180f, 0f));
            var main = ps.main;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.4f, 0.8f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(2f, 5f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.25f, 0.7f);
            main.startColor = Color.white;
            main.gravityModifier = 1.2f;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.maxParticles = 200;
            var forme = ps.shape;
            forme.shapeType = ParticleSystemShapeType.Cone;
            forme.angle = 25f;
            forme.radius = 0.3f;
            var em = ps.emission;
            em.rateOverTime = 0f;
            ps.Play();
            return ps;
        }

        /// <summary>Gerbe d'eau quand on retombe dans l'eau ou qu'on en jaillit.</summary>
        public static void Gerbe(Vector3 position, float force)
        {
            var ps = Creer("Gerbe", null, position, Quaternion.Euler(-90f, 0f, 0f));
            var main = ps.main;
            main.duration = 0.2f;
            main.loop = false;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.6f, 1.1f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(3f, 4f + force * 0.6f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.3f, 0.9f);
            main.startColor = Color.white;
            main.gravityModifier = 1.5f;
            main.stopAction = ParticleSystemStopAction.Destroy;
            var forme = ps.shape;
            forme.shapeType = ParticleSystemShapeType.Cone;
            forme.angle = 35f;
            forme.radius = 1.2f;
            var em = ps.emission;
            em.rateOverTime = 0f;
            em.SetBursts(new[] { new ParticleSystem.Burst(0f, (short)(25 + force * 3)) });
            ps.Play();
        }

        /// <summary>Colonne de bulles qui monte (geyser).</summary>
        public static ParticleSystem Colonne(Transform parent, float hauteur)
        {
            var ps = Creer("Colonne de bulles", parent, Vector3.zero, Quaternion.Euler(-90f, 0f, 0f));
            var main = ps.main;
            main.startLifetime = 2.2f;
            main.startSpeed = new ParticleSystem.MinMaxCurve(hauteur / 2.6f, hauteur / 2.0f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.25f, 0.8f);
            main.startColor = Bulle;
            main.maxParticles = 500;
            var forme = ps.shape;
            forme.shapeType = ParticleSystemShapeType.Circle;
            forme.radius = 2f;
            var em = ps.emission;
            em.rateOverTime = 90f;
            ps.Play();
            return ps;
        }
    }
}
