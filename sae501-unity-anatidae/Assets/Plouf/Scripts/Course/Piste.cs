using System;
using UnityEngine;

namespace Plouf
{
    // Données exportées par les scripts des niveaux (crea/outils/niveau_lagon.py, niveau_egouts.py, mode "export"),
    // en coordonnées Blender.
    [Serializable] public class ZoneDonnees { public string nom; public float debut, fin; }
    [Serializable] public class AnneauDonnees { public float[] centre, direction; public float rayon; }
    [Serializable] public class FlecheDonnees { public float[] centre, direction; public float longueur; }
    [Serializable] public class GeyserDonnees { public float[] pied; public float hauteur; }
    /// <summary>Courant le long de la piste entre deux avancements (m/s) ; « chasse » : seulement pendant la chasse d'eau.</summary>
    [Serializable] public class CourantDonnees { public float debut, fin, force; public bool chasse; }
    /// <summary>Brume d'un milieu (égouts, tuyau, cuvette) : sous l'eau et au-dessus.</summary>
    [Serializable] public class AmbianceDonnees { public string nom, eau, air; public float densite, densite_air; }
    [Serializable] public class ChasseDonnees { public float periode, duree; public string annonce; }
    /// <summary>Éclairage précalculé (lightmaps) : soleil, lampes, sondes de reflets (boîtes min/max en repère Blender).</summary>
    [Serializable] public class SoleilDonnees { public float[] direction; public string couleur; public float intensite; }
    [Serializable] public class LampeDonnees { public float[] position; public string couleur; public float intensite, portee; }
    [Serializable] public class SondeDonnees { public float[] centre, min, max; public bool boite; public int importance; }
    [Serializable] public class AbsorptionDonnees { public float[] bas, haut; public float separation; }
    /// <summary>Bouche d'un tuyau plein qui crache dans une eau plate (Tout à l'égout) : centre du cercle, sens de l'eau, haut
    /// du cercle, rayon, niveau de l'eau plate, vitesse de l'eau qui sort, teinte de l'eau.</summary>
    [Serializable] public class JetDonnees { public string nom, couleur; public float[] bouche, direction, haut; public float rayon, eau, vitesse; }
    /// <summary>Tuyaux pleins (Tout à l'égout) : leur axe passe à « decalage » au-dessus du centre de la piste ; rayon intérieur.</summary>
    [Serializable] public class TuyauDonnees { public float decalage, rayon; public BoucheDonnees[] bouches; }
    /// <summary>Bout d'un tuyau plein qui débouche dans la cuvette ; dedans : sens de l'intérieur du tuyau le long de la piste (±1).</summary>
    [Serializable] public class BoucheDonnees { public float s, dedans; }
    [Serializable] public class EclairageDonnees
    {
        public SoleilDonnees soleil;
        public string ciel;
        public LampeDonnees[] lampes;
        public SondeDonnees[] sondes;
        public AbsorptionDonnees absorption;
    }

    [Serializable]
    public class DonneesPiste
    {
        public string nom;
        public float longueur, largeur, pas;
        public float[] points;
        public float[] s_points;
        public ZoneDonnees[] zones;
        public AnneauDonnees[] anneaux;
        public AnneauDonnees cerceau;
        public bool tremplin = true;         // tremplin sous le cerceau (Volcan Plouf)
        public FlecheDonnees[] fleches;
        public float[] perles;
        public GeyserDonnees geyser;         // absent : pas de geyser
        // niveaux à plusieurs hauteurs d'eau (absents : la mer à 0 partout)
        public float[] surfaces;             // hauteur de l'eau à chaque point du tracé
        public int[] milieux;                // milieu à chaque point (indice dans ambiances)
        public AmbianceDonnees[] ambiances;
        public CourantDonnees[] courants;
        public ChasseDonnees chasse;         // chasse d'eau : toutes les « periode » s, pendant « duree » s
        public float[] tourbillon;
        public EclairageDonnees eclairage;   // absent : éclairage simple en temps réel
        public JetDonnees[] jets;            // tuyaux qui crachent leur eau (gerbes) ; absent : aucun
        public TuyauDonnees tuyau;           // forme des tuyaux pleins ; absent (rayon 0) : pas de tuyaux

        public bool AJets => jets != null && jets.Length > 0;

        public bool AGeyser => geyser != null && geyser.pied != null && geyser.pied.Length == 3;
        public bool Eclaire => eclairage != null && eclairage.soleil != null && eclairage.soleil.direction != null
                               && eclairage.soleil.direction.Length == 3 && eclairage.lampes != null;
    }

    /// <summary>Le tracé de la course : centre de la piste, direction, avancement le long du tour.</summary>
    public class Piste : MonoBehaviour
    {
        public TextAsset fichier;

        public static Piste Instance { get; private set; }
        public DonneesPiste Donnees { get; private set; }
        public Vector3[] Points { get; private set; }
        public float Longueur { get; private set; }
        public float Largeur { get; private set; }
        public float Pas { get; private set; }

        /// <summary>Blender (x, y, z), z en haut → Unity (−x, z, −y), y en haut.</summary>
        public static Vector3 Convertir(float x, float y, float z) => new Vector3(-x, z, -y);
        public static Vector3 Convertir(float[] t, int i = 0) => Convertir(t[i], t[i + 1], t[i + 2]);

        void Awake()
        {
            Instance = this;
            Charger();
        }

        public void Charger()
        {
            if (Donnees != null || fichier == null) return;
            Donnees = JsonUtility.FromJson<DonneesPiste>(fichier.text);
            int n = Donnees.points.Length / 3;
            Points = new Vector3[n];
            for (int i = 0; i < n; i++) Points[i] = Convertir(Donnees.points, i * 3);
            Longueur = Donnees.longueur;
            Largeur = Donnees.largeur;
            Pas = Donnees.pas;
            PreparerEaux();
        }

        public float Boucler(float s) => Mathf.Repeat(s, Longueur);

        public Vector3 Centre(float s)
        {
            float f = Boucler(s) / Pas;
            int i = Mathf.FloorToInt(f) % Points.Length;
            return Vector3.Lerp(Points[i], Points[(i + 1) % Points.Length], f - Mathf.Floor(f));
        }

        /// <summary>Direction de la piste en 3D (elle monte et descend).</summary>
        public Vector3 Tangente(float s) => (Centre(s + 2f) - Centre(s - 2f)).normalized;

        public Vector3 TangentePlate(float s)
        {
            var t = Tangente(s);
            t.y = 0;
            return t.normalized;
        }

        /// <summary>Vers la droite de la piste, à l'horizontale.</summary>
        public Vector3 Droite(float s) => Vector3.Cross(Vector3.up, TangentePlate(s)).normalized;

        public Vector3 Position(float s, float decalage = 0f, float hauteur = 0f) =>
            Centre(s) + Droite(s) * decalage + Vector3.up * hauteur;

        /// <summary>Avancement (en m) du point le plus proche, cherché autour de l'avancement précédent.</summary>
        public float Projeter(Vector3 p, float precedent, float fenetre = 40f)
        {
            int n = Points.Length;
            int centre = Mathf.RoundToInt(Boucler(precedent) / Pas);
            int demi = Mathf.CeilToInt(fenetre / Pas);
            int meilleur = centre;
            float mieux = float.MaxValue;
            for (int k = -demi; k <= demi; k++)
            {
                int i = ((centre + k) % n + n) % n;
                float d = (Points[i] - p).sqrMagnitude;
                if (d < mieux) { mieux = d; meilleur = i; }
            }
            return Affiner(p, meilleur);
        }

        /// <summary>Avancement du point le plus proche sur tout le tour (pour un replacement).</summary>
        public float ProjeterPartout(Vector3 p)
        {
            int meilleur = 0;
            float mieux = float.MaxValue;
            for (int i = 0; i < Points.Length; i++)
            {
                float d = (Points[i] - p).sqrMagnitude;
                if (d < mieux) { mieux = d; meilleur = i; }
            }
            return Affiner(p, meilleur);
        }

        float Affiner(Vector3 p, int i)
        {
            int n = Points.Length;
            var a = Points[i];
            var b = Points[(i + 1) % n];
            var ab = b - a;
            float t = Mathf.Clamp01(Vector3.Dot(p - a, ab) / Mathf.Max(ab.sqrMagnitude, 1e-4f));
            if (t <= 0f)
            {
                var c = Points[(i - 1 + n) % n];
                var ca = a - c;
                float t2 = Mathf.Clamp01(Vector3.Dot(p - c, ca) / Mathf.Max(ca.sqrMagnitude, 1e-4f));
                return Boucler((i - 1 + t2) * Pas);
            }
            return Boucler((i + t) * Pas);
        }

        /// <summary>Écart horizontal entre un point et le centre de la piste.</summary>
        public float EcartHorizontal(Vector3 p, float s)
        {
            var d = p - Centre(s);
            d.y = 0;
            return d.magnitude;
        }

        public string Zone(float s)
        {
            float f = Boucler(s) / Longueur;
            foreach (var z in Donnees.zones)
                if (f >= z.debut && f < z.fin) return z.nom;
            return Donnees.zones[0].nom;
        }

        int Indice(float s, int n) => Mathf.RoundToInt(Boucler(s) / Pas) % n;

        /// <summary>Hauteur de l'eau (y) à l'avancement s : la mer à 0 sur Volcan Plouf ; égouts, cuvette ou tuyaux pleins ailleurs.
        /// Sans tenir compte de l'endroit exact : pour un coureur ou une caméra, voir Surface(s, p).</summary>
        public float Surface(float s)
        {
            var t = Donnees.surfaces;
            return t == null || t.Length == 0 ? Seabob.NiveauMer : t[Indice(s, t.Length)];
        }

        /// <summary>Au-dessus : un tuyau plein (de l'eau jusqu'en haut).</summary>
        public const float SurfaceTuyau = 999f;
        const float Gravite = 9.81f, Etalement = 0.12f;   // comme le jet de niveau_egouts.py et ConstructeurEclairage.Gerbe

        float[] eauDehors;     // pour chaque point dans un tuyau plein : l'eau libre la plus proche le long de la piste
        struct Jet { public Vector3 bouche, direction, plat, cote; public float vitesse, rayon; }
        Jet[] jetsPrets;

        void PreparerEaux()
        {
            var t = Donnees.surfaces;
            eauDehors = null;
            if (t != null && t.Length > 0)
            {
                int n = t.Length;
                eauDehors = new float[n];
                for (int i = 0; i < n; i++)
                {
                    eauDehors[i] = t[i];
                    if (t[i] <= SurfaceTuyau) continue;
                    for (int k = 1; k < n; k++)
                    {
                        float avant = t[(i + k) % n], arriere = t[((i - k) % n + n) % n];
                        if (avant <= SurfaceTuyau) { eauDehors[i] = avant; break; }
                        if (arriere <= SurfaceTuyau) { eauDehors[i] = arriere; break; }
                    }
                }
            }
            jetsPrets = null;
            if (Donnees.AJets)
            {
                jetsPrets = new Jet[Donnees.jets.Length];
                for (int k = 0; k < jetsPrets.Length; k++)
                {
                    var j = Donnees.jets[k];
                    var d = Convertir(j.direction).normalized;
                    var plat = new Vector3(d.x, 0f, d.z);
                    float vitessePlate = plat.magnitude * j.vitesse;
                    plat = plat.sqrMagnitude > 1e-6f ? plat.normalized : Vector3.forward;
                    jetsPrets[k] = new Jet
                    {
                        bouche = Convertir(j.bouche), direction = d * j.vitesse, plat = plat,
                        cote = Vector3.Cross(Vector3.up, plat), vitesse = Mathf.Max(vitessePlate, 0.5f), rayon = j.rayon
                    };
                }
            }
        }

        /// <summary>Hauteur de l'eau là où est p (à l'avancement s). Dans un tuyau plein, l'eau va jusqu'en haut, mais seulement
        /// dans le tuyau : par-dessus ou à côté, c'est l'eau libre la plus proche. Dans la gerbe d'une bouche, l'eau monte
        /// jusqu'en haut du jet, mais seulement dans le jet : à côté, c'est l'eau plate (sinon on nage dans le vide).</summary>
        public float Surface(float s, Vector3 p, bool avecJets = true)
        {
            float eau = Surface(s);
            var tuyau = Donnees.tuyau;
            if (eau > SurfaceTuyau && eauDehors != null && tuyau != null && tuyau.rayon > 0f)
            {
                var t = Tangente(s);
                var e = p - (Centre(s) + Vector3.up * tuyau.decalage);
                e -= t * Vector3.Dot(e, t);
                if (e.sqrMagnitude > (tuyau.rayon + 1.5f) * (tuyau.rayon + 1.5f)) eau = eauDehors[Indice(s, eauDehors.Length)];
            }
            if (avecJets && jetsPrets != null)
                foreach (var j in jetsPrets) eau = Mathf.Max(eau, HautDuJet(j, p));
            return eau;
        }

        float[] planchers;   // pour chaque point du tracé : le plus bas des sols sous la piste (y) ; -∞ : rien dessous

        /// <summary>Le plus bas des sols sous la piste à l'avancement s (mesuré une fois en jeu, par des rayons vers le bas).
        /// Un coureur bien en dessous est passé sous le décor.</summary>
        public float Plancher(float s)
        {
            if (planchers == null) MesurerPlanchers();
            return planchers[Indice(s, planchers.Length)];
        }

        void MesurerPlanchers()
        {
            int n = Points.Length;
            planchers = new float[n];
            for (int i = 0; i < n; i++)
            {
                float s = i * Pas, bas = float.PositiveInfinity;
                for (int k = -2; k <= 2; k++)
                    if (Physics.Raycast(Position(s, k * Largeur * 0.25f, 1.5f), Vector3.down, out var h, 80f,
                                        Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
                        bas = Mathf.Min(bas, h.point.y);
                planchers[i] = float.IsPositiveInfinity(bas) ? float.NegativeInfinity : bas;
            }
        }

        /// <summary>Haut de la gerbe au-dessus de p ; -∞ si p n'est pas dans le jet (à côté, au-dessus ou loin dessous).</summary>
        static float HautDuJet(in Jet j, Vector3 p)
        {
            float x = Vector3.Dot(p - j.bouche, j.plat);
            if (x < -0.5f || x > 60f) return float.NegativeInfinity;
            float tau = Mathf.Max(x, 0f) / j.vitesse;
            float r = j.rayon * (1f + Etalement * tau);
            var c = j.bouche + j.direction * tau + Vector3.down * (0.5f * Gravite * tau * tau);
            float l = Vector3.Dot(p - c, j.cote);
            if (Mathf.Abs(l) > r) return float.NegativeInfinity;
            float demi = Mathf.Sqrt(r * r - l * l);
            if (p.y > c.y + demi + 1.5f || p.y < c.y - demi - 3f) return float.NegativeInfinity;
            return c.y + demi;
        }

        /// <summary>Brume du milieu où l'on est (null : celle réglée dans Ambiance).</summary>
        public AmbianceDonnees Ambiance(float s)
        {
            var m = Donnees.milieux;
            var a = Donnees.ambiances;
            if (m == null || m.Length == 0 || a == null || a.Length == 0) return null;
            return a[Mathf.Clamp(m[Indice(s, m.Length)], 0, a.Length - 1)];
        }

        /// <summary>La chasse d'eau est tirée (toutes les « periode » secondes, pendant « duree »).</summary>
        public bool ChasseEnCours
        {
            get
            {
                var c = Donnees.chasse;
                return c != null && c.periode > 0f && Mathf.Repeat(Time.time, c.periode) > c.periode - c.duree;
            }
        }

        /// <summary>Force du courant (m/s, dans le sens de la piste) à l'avancement s.</summary>
        public float Courant(float s)
        {
            var liste = Donnees.courants;
            if (liste == null) return 0f;
            s = Boucler(s);
            bool chasse = ChasseEnCours;
            float f = 0f;
            foreach (var c in liste)
                if (s >= c.debut && s < c.fin && (!c.chasse || chasse)) f += c.force;
            return f;
        }

        bool chasseAvant;

        void Update()
        {
            // la chasse d'eau part : on prévient les joueurs
            bool chasse = ChasseEnCours;
            if (chasse && !chasseAvant && Course.Instance != null && Course.Instance.coureurs != null)
            {
                // le texte vient du JSON (« LA BALEINE SOUFFLE ! » dans l'aquarium), « CHASSE D'EAU ! » par défaut
                string annonce = Donnees != null && Donnees.chasse != null && !string.IsNullOrEmpty(Donnees.chasse.annonce)
                    ? Donnees.chasse.annonce : "CHASSE D'EAU !";
                foreach (var c in Course.Instance.coureurs) Course.Instance.Annoncer(c, annonce);
            }
            chasseAvant = chasse;
        }

        void OnDrawGizmos()
        {
            if (Points == null) { Charger(); if (Points == null) return; }
            Gizmos.color = Color.yellow;
            for (int i = 0; i < Points.Length; i += 2)
                Gizmos.DrawLine(Points[i], Points[(i + 2) % Points.Length]);
        }
    }
}
