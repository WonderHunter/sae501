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
            // éclairées par les sondes de lumière du lieu (niveaux cuits, shader Plouf/Particules)
            rendu.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.BlendProbes;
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
            main.maxParticles = Qualite.Nombre(300);
            var forme = ps.shape;
            forme.shapeType = ParticleSystemShapeType.Cone;
            forme.angle = 14f;
            forme.radius = 0.12f;
            var em = ps.emission;
            em.rateOverTime = taux * Qualite.Particules;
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
            main.maxParticles = Qualite.Nombre(200);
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
            em.SetBursts(new[] { new ParticleSystem.Burst(0f, (short)Qualite.Nombre(25 + force * 3, 10)) });
            ps.Play();
        }

        // -----------------------------------------------------------------
        // Capacités
        // -----------------------------------------------------------------
        static ParticleSystem Eclat(string nom, Vector3 position, Color couleur, int nombre, float vitesse, float taille, float gravite)
        {
            var ps = Creer(nom, null, position, Quaternion.identity);
            var main = ps.main;
            main.duration = 0.2f;
            main.loop = false;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.35f, 0.7f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(vitesse * 0.5f, vitesse);
            main.startSize = new ParticleSystem.MinMaxCurve(taille * 0.5f, taille);
            main.startColor = couleur;
            main.gravityModifier = gravite;
            main.stopAction = ParticleSystemStopAction.Destroy;
            var forme = ps.shape;
            forme.shapeType = ParticleSystemShapeType.Sphere;
            forme.radius = 0.4f;
            var em = ps.emission;
            em.rateOverTime = 0f;
            em.SetBursts(new[] { new ParticleSystem.Burst(0f, (short)Qualite.Nombre(nombre, 8)) });
            var taillePs = ps.sizeOverLifetime;
            taillePs.enabled = true;
            taillePs.size = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.Linear(0f, 1f, 1f, 0f));
            ps.Play();
            return ps;
        }

        /// <summary>Impact d'une attaque (étoiles jaunes, ou roses pour le bisou).</summary>
        public static void Paf(Vector3 position, Color couleur) => Eclat("Paf", position, couleur, 18, 7f, 0.55f, 0.3f);

        /// <summary>Nuage de bulles quand la pieuvre disparaît ou réapparaît.</summary>
        public static void Pouf(Vector3 position) => Eclat("Pouf", position, Bulle, 40, 4f, 0.7f, -0.3f);

        /// <summary>Jet d'eau du poisson-clown, vers l'avant du coureur (à arrêter avec Arreter).</summary>
        /// <summary>Anneau turbo : des vagues de traits de lumière partent du bord, en cercle, filent dans le sens de la course
        /// et se resserrent, comme aspirées (on voit de loin que l'anneau pousse). Accélérer : simulationSpeed (voir AnneauTurbo).</summary>
        public static ParticleSystem Aspiration(Transform anneau, float rayon)
        {
            var ps = Creer("Aspiration", anneau, new Vector3(0f, 0f, -2.5f), Quaternion.identity);
            var main = ps.main;
            main.startLifetime = 0.6f;
            main.startSpeed = 0f;
            main.startSize = new ParticleSystem.MinMaxCurve(0.35f, 0.5f);
            main.startColor = new ParticleSystem.MinMaxGradient(Color.white, new Color(0.6f, 1f, 1f));   // blanc et cyan : se voit sur l'orange des tuyaux comme sur le bleu
            main.simulationSpace = ParticleSystemSimulationSpace.Local;
            main.maxParticles = Qualite.Nombre(80, 24);
            var forme = ps.shape;
            forme.shapeType = ParticleSystemShapeType.Cone;   // base dans le plan de l'anneau, droit vers l'avant
            forme.angle = 0f;
            forme.radius = rayon * 0.85f;
            forme.radiusThickness = 0f;                       // seulement sur le bord
            forme.arcMode = ParticleSystemShapeMultiModeValue.BurstSpread;   // chaque vague : des traits bien répartis en cercle
            var vitesse = ps.velocityOverLifetime;
            vitesse.enabled = true;
            vitesse.space = ParticleSystemSimulationSpace.Local;
            vitesse.z = 14f;
            vitesse.radial = -rayon * 1.1f;                   // se resserrent en passant l'anneau
            var couleur = ps.colorOverLifetime;
            couleur.enabled = true;
            var fondu = new Gradient();
            fondu.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                new[] { new GradientAlphaKey(0f, 0f), new GradientAlphaKey(1f, 0.2f), new GradientAlphaKey(0f, 1f) });
            couleur.color = fondu;
            var em = ps.emission;
            em.rateOverTime = 0f;
            em.SetBursts(new[] { new ParticleSystem.Burst(0f, (short)Qualite.Nombre(24, 12), 0, 0.3f) });   // une vague toutes les 0,3 s
            var rendu = ps.GetComponent<ParticleSystemRenderer>();
            rendu.renderMode = ParticleSystemRenderMode.Stretch;   // des traits, pas des points
            rendu.velocityScale = 0.12f;
            rendu.lengthScale = 2.5f;
            ps.Play();
            return ps;
        }

        public static ParticleSystem Jet(Transform coureur)
        {
            var ps = Creer("Jet d'eau", coureur, Vector3.zero, Quaternion.identity);
            var main = ps.main;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.45f, 0.65f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(30f, 38f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.35f, 1f);
            main.startColor = new Color(0.8f, 0.97f, 1f, 0.85f);
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.maxParticles = Qualite.Borne ? 360 : 600;
            var forme = ps.shape;
            forme.shapeType = ParticleSystemShapeType.Cone;
            forme.angle = 5f;
            forme.radius = 0.15f;
            var em = ps.emission;
            em.rateOverTime = Qualite.Borne ? 160f : 260f;
            var taille = ps.sizeOverLifetime;
            taille.enabled = true;
            taille.size = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.Linear(0f, 0.6f, 1f, 2.2f));
            ps.Play();
            return ps;
        }

        public static void Arreter(ParticleSystem ps)
        {
            if (ps == null) return;
            ps.Stop(true, ParticleSystemStopBehavior.StopEmitting);
            ps.transform.SetParent(null, true);
            Object.Destroy(ps.gameObject, 1f);
        }

        /// <summary>Bave rose qui dégouline d'un coureur collé par le bisou du blobfish.</summary>
        public static void Bave(Transform coureur, float duree)
        {
            var ps = Creer("Bave", coureur, Vector3.up * 1.2f, Quaternion.identity);
            var main = ps.main;
            main.duration = duree;
            main.loop = false;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.5f, 0.9f);
            main.startSpeed = new ParticleSystem.MinMaxCurve(0.5f, 2f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.3f, 0.7f);
            main.startColor = new Color(1f, 0.45f, 0.7f, 0.9f);
            main.gravityModifier = 0.6f;
            main.stopAction = ParticleSystemStopAction.Destroy;
            var forme = ps.shape;
            forme.shapeType = ParticleSystemShapeType.Sphere;
            forme.radius = 1.2f;
            var em = ps.emission;
            em.rateOverTime = 30f * Qualite.Particules;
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
            main.maxParticles = Qualite.Borne ? 250 : 500;
            var forme = ps.shape;
            forme.shapeType = ParticleSystemShapeType.Circle;
            forme.radius = 2f;
            var em = ps.emission;
            em.rateOverTime = Qualite.Borne ? 45f : 90f;
            ps.Play();
            return ps;
        }
    }
}
