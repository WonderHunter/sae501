using System;
using System.Collections.Generic;
using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Le repêchage : quand un coureur se perd (sorti du décor, tombé dessous, coincé), une canne à pêche géante le sort de là.
    /// L'hameçon (avec son bouchon) descend du ciel, ferre le coureur, le balade au bout du fil en gigotant, puis le relâche
    /// dans l'eau sur la piste et remonte. Ça coûte un peu de temps, comme un vrai repêchage.
    /// </summary>
    public class Repechage : MonoBehaviour
    {
        enum Phase { Rien, Descente, Ferrage, Transport, Pose }

        const float DureeDescente = 0.55f, DureeFerrage = 0.3f, DureePose = 0.35f, DureeRemontee = 0.7f;
        const float Accroche = 0.75f;    // l'hameçon tient le coureur par le dos, un peu au-dessus de son centre
        const float Echelle = 1.7f;      // l'hameçon est géant (à l'échelle des coureurs, c'est une canne pour baleines)

        public bool EnCours => phase != Phase.Rien;

        Seabob seabob;
        Phase phase;
        float debutPhase, dureeTransport;
        Vector3 depart, arrivee, direction, hautArc;
        Quaternion rotationDepart;
        Action fini;
        Transform hamecon;
        float remonteeJusqua;
        Vector3 hameconLache;

        void Awake() => seabob = GetComponent<Seabob>();

        /// <summary>Va chercher le coureur où il est et le pose en « vers », tourné dans « sens ». « fini » : au moment du lâcher.</summary>
        public void Lancer(Vector3 vers, Vector3 sens, Action fini)
        {
            if (EnCours) return;
            this.fini = fini;
            depart = transform.position;
            rotationDepart = transform.rotation;
            arrivee = vers;
            sens.y = 0f;
            direction = sens.sqrMagnitude > 1e-4f ? sens.normalized : Vector3.forward;
            float distance = Vector3.Distance(depart, arrivee);
            dureeTransport = Mathf.Clamp(distance / 28f, 0.9f, 1.8f);
            // l'arc du transport : on monte au-dessus du plus haut des deux points, plus haut si c'est loin
            hautArc = (depart + arrivee) * 0.5f;
            hautArc.y = Mathf.Max(depart.y, arrivee.y) + 5f + Mathf.Min(distance * 0.12f, 10f);
            seabob.Suspendre(true);
            Montrer(true);
            Changer(Phase.Descente);
        }

        void Changer(Phase p)
        {
            phase = p;
            debutPhase = Time.time;
        }

        void Update()
        {
            // l'hameçon remonte tout seul après le lâcher
            if (phase == Phase.Rien)
            {
                if (hamecon != null && hamecon.gameObject.activeSelf)
                {
                    float k = 1f - (remonteeJusqua - Time.time) / DureeRemontee;
                    if (k >= 1f) Montrer(false);
                    else PlacerHamecon(hameconLache + Vector3.up * (k * k * 30f), 0f);
                }
                return;
            }

            float t = Time.time - debutPhase;
            switch (phase)
            {
                case Phase.Descente:
                {
                    float k = Mathf.Clamp01(t / DureeDescente);
                    float e = 1f - (1f - k) * (1f - k);
                    PlacerHamecon(depart + Vector3.up * (Accroche + Mathf.Lerp(28f, 0f, e)), Mathf.Sin(k * 9f) * (1f - k) * 12f);
                    seabob.Porter(depart, rotationDepart);
                    if (k >= 1f) Changer(Phase.Ferrage);
                    break;
                }
                case Phase.Ferrage:
                {
                    // le coup sec : l'hameçon tire, le coureur décolle en se cabrant
                    float k = Mathf.Clamp01(t / DureeFerrage);
                    float saut = Mathf.Sin(k * Mathf.PI * 0.5f) * 1.6f;
                    var p = depart + Vector3.up * saut;
                    PlacerHamecon(p + Vector3.up * Accroche, 0f);
                    seabob.Porter(p, Balancement(rotationDepart, Time.time, k));
                    if (k >= 1f)
                    {
                        if (depart.y < seabob.NiveauEau + 0.3f) Effets.Gerbe(depart, 7f);   // arraché à l'eau
                        depart = p;
                        Changer(Phase.Transport);
                    }
                    break;
                }
                case Phase.Transport:
                {
                    float k = Mathf.Clamp01(t / dureeTransport);
                    float e = k * k * (3f - 2f * k);
                    var haut = arrivee + Vector3.up * 2.2f;
                    // courbe de Bézier : départ -> au-dessus du milieu -> au-dessus de l'arrivée
                    var a = Vector3.Lerp(depart, hautArc, e);
                    var b = Vector3.Lerp(hautArc, haut, e);
                    var p = Vector3.Lerp(a, b, e);
                    var cap = Quaternion.Slerp(rotationDepart, Quaternion.LookRotation(direction), e);
                    PlacerHamecon(p + Vector3.up * Accroche, 0f);
                    seabob.Porter(p, Balancement(cap, Time.time, 1f));
                    if (k >= 1f) Changer(Phase.Pose);
                    break;
                }
                case Phase.Pose:
                {
                    float k = Mathf.Clamp01(t / DureePose);
                    var p = Vector3.Lerp(arrivee + Vector3.up * 2.2f, arrivee, k * k);
                    PlacerHamecon(p + Vector3.up * Accroche, 0f);
                    seabob.Porter(p, Balancement(Quaternion.LookRotation(direction), Time.time, 1f - k));
                    if (k >= 1f) Lacher();
                    break;
                }
            }
        }

        void Lacher()
        {
            Changer(Phase.Rien);
            seabob.Suspendre(false);
            hameconLache = hamecon != null ? hamecon.position : arrivee;
            remonteeJusqua = Time.time + DureeRemontee;
            Effets.Gerbe(arrivee, 8f);
            Sons.Joueur(GetComponent<Coureur>(), "repechage");
            var f = fini;
            fini = null;
            f?.Invoke();
        }

        /// <summary>Au bout du fil, le coureur gigote : il se balance, pique du nez et tourne un peu sur lui-même.</summary>
        static Quaternion Balancement(Quaternion cap, float temps, float force)
        {
            var plat = cap * Vector3.forward;
            plat.y = 0f;
            var lacet = Quaternion.LookRotation(plat.sqrMagnitude > 1e-4f ? plat : Vector3.forward);
            return lacet * Quaternion.Euler(18f * force + Mathf.Sin(temps * 3.1f) * 10f * force,
                                            Mathf.Sin(temps * 1.7f) * 25f * force,
                                            Mathf.Sin(temps * 5.3f) * 22f * force);
        }

        void PlacerHamecon(Vector3 bas, float roulis)
        {
            if (hamecon == null) return;
            hamecon.SetPositionAndRotation(bas, Quaternion.Euler(0f, Time.time * 40f, roulis));
        }

        /// <summary>Arrête tout (nouvelle course, coureur désactivé) : le coureur est relâché sur place, l'hameçon disparaît.</summary>
        public void Annuler()
        {
            if (EnCours)
            {
                phase = Phase.Rien;
                fini = null;
                seabob.Suspendre(false);
            }
            Montrer(false);
        }

        void OnDisable() => Annuler();

        // --- l'hameçon : fil, bouchon rouge et blanc, crochet doré (maillages faits une fois, couleurs dans les sommets) --------

        static Mesh maillageHamecon;

        void Montrer(bool oui)
        {
            if (oui && hamecon == null) Construire();
            if (hamecon != null) hamecon.gameObject.SetActive(oui);
        }

        void Construire()
        {
            if (maillageHamecon == null) Fabriquer();
            var capacite = GetComponent<Capacite>();
            var materiau = capacite != null ? capacite.materiau : null;
            hamecon = Objet("Hameçon", maillageHamecon, materiau);
            hamecon.localScale = Vector3.one * Echelle;
        }

        static Transform Objet(string nom, Mesh mesh, Material materiau)
        {
            var go = new GameObject(nom);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var rendu = go.AddComponent<MeshRenderer>();
            if (materiau != null) rendu.sharedMaterial = materiau;
            rendu.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            rendu.receiveShadows = false;
            rendu.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.BlendProbes;
            go.SetActive(false);
            return go.transform;
        }

        static void Fabriquer()
        {
            var or = new Color(0.95f, 0.78f, 0.3f);
            var rouge = new Color(0.92f, 0.2f, 0.14f);
            var blanc = new Color(0.96f, 0.96f, 0.94f);
            var gris = new Color(0.85f, 0.88f, 0.9f);

            // le crochet (unités du crochet ; origine = le fond de la courbe, là où pend le coureur) : œillet en haut de la tige,
            // courbe, pointe avec son ardillon ; puis le fil, le bouchon et le fil qui monte très haut (on ne voit pas la canne)
            var m = new Maillage();
            const float r = 0.055f, courbe = 0.42f, tige = 1.55f, x0 = -courbe;
            m.Tore(new Vector3(x0, tige + 0.14f, 0f), 0.14f, 0.04f, or);
            var chemin = new List<Vector3> { new Vector3(x0, tige, 0f), new Vector3(x0, 0.4f, 0f) };
            for (int k = 1; k <= 12; k++)
            {
                float a = Mathf.PI + Mathf.PI * k / 12f;   // demi-cercle par le bas, de la tige vers la pointe
                chemin.Add(new Vector3(Mathf.Cos(a) * courbe, 0.4f + Mathf.Sin(a) * courbe, 0f));
            }
            chemin.Add(new Vector3(courbe, 0.75f, 0f));
            m.Tube(chemin, r, or);
            m.Cone(new Vector3(courbe, 0.75f, 0f), new Vector3(courbe, 1.02f, 0f), r, or);
            m.Cone(new Vector3(courbe, 0.85f, 0f), new Vector3(courbe - 0.16f, 0.72f, 0f), r * 0.8f, or);
            // le bouchon : rouge en haut, blanc en bas, avec ses deux petites tiges
            var b = new Vector3(x0, 3.2f, 0f);
            m.Sphere(b, 0.42f, rouge, blanc);
            m.Tube(new List<Vector3> { b + Vector3.up * 0.38f, b + Vector3.up * 0.85f }, 0.035f, rouge);
            m.Tube(new List<Vector3> { b + Vector3.down * 0.38f, b + Vector3.down * 0.6f }, 0.04f, blanc);
            m.Tube(new List<Vector3> { new Vector3(x0, tige + 0.28f, 0f), b + Vector3.down * 0.58f }, 0.014f, gris, 4);
            m.Tube(new List<Vector3> { b + Vector3.up * 0.84f, new Vector3(x0, 120f, 0f) }, 0.014f, gris, 4);
            maillageHamecon = m.Fini("Hameçon");
        }

        /// <summary>Petit fabricant de maillages à couleurs de sommets (tubes, cônes, sphère, tore).</summary>
        class Maillage
        {
            readonly List<Vector3> sommets = new List<Vector3>();
            readonly List<Vector3> normales = new List<Vector3>();
            readonly List<Color> couleurs = new List<Color>();
            readonly List<int> triangles = new List<int>();

            /// <summary>Tube le long d'un chemin (cadres transportés : pas de torsion).</summary>
            public void Tube(List<Vector3> chemin, float rayon, Color couleur, int cotes = 8)
            {
                int debut = sommets.Count;
                var t0 = (chemin[1] - chemin[0]).normalized;
                var n = Vector3.Cross(t0, Mathf.Abs(t0.y) < 0.9f ? Vector3.up : Vector3.right).normalized;
                for (int i = 0; i < chemin.Count; i++)
                {
                    var t = (chemin[Mathf.Min(i + 1, chemin.Count - 1)] - chemin[Mathf.Max(i - 1, 0)]).normalized;
                    n = Vector3.ProjectOnPlane(n, t).normalized;
                    var b = Vector3.Cross(n, t);
                    for (int k = 0; k <= cotes; k++)
                    {
                        float a = 2f * Mathf.PI * k / cotes;
                        var d = n * Mathf.Cos(a) + b * Mathf.Sin(a);
                        Ajouter(chemin[i] + d * rayon, d, couleur);
                    }
                }
                for (int i = 0; i < chemin.Count - 1; i++)
                    for (int k = 0; k < cotes; k++)
                    {
                        int a = debut + i * (cotes + 1) + k, c = a + cotes + 1;
                        Quad(a, c, c + 1, a + 1);
                    }
            }

            public void Cone(Vector3 pied, Vector3 pointe, float rayon, Color couleur, int cotes = 8)
            {
                var t = (pointe - pied).normalized;
                var n = Vector3.Cross(t, Mathf.Abs(t.y) < 0.9f ? Vector3.up : Vector3.right).normalized;
                var b = Vector3.Cross(n, t);
                int debut = sommets.Count;
                for (int k = 0; k <= cotes; k++)
                {
                    float a = 2f * Mathf.PI * k / cotes;
                    var d = n * Mathf.Cos(a) + b * Mathf.Sin(a);
                    Ajouter(pied + d * rayon, (d + t * 0.3f).normalized, couleur);
                    Ajouter(pointe, (d + t * 0.3f).normalized, couleur);
                }
                for (int k = 0; k < cotes; k++)
                {
                    int a = debut + k * 2;
                    triangles.Add(a); triangles.Add(a + 1); triangles.Add(a + 2);
                }
            }

            /// <summary>Sphère : couleur du haut au-dessus de l'équateur, du bas en dessous (le bouchon).</summary>
            public void Sphere(Vector3 centre, float rayon, Color haut, Color bas, int tranches = 16, int anneaux = 10)
            {
                int debut = sommets.Count;
                for (int i = 0; i <= anneaux; i++)
                {
                    float v = Mathf.PI * i / anneaux;
                    for (int k = 0; k <= tranches; k++)
                    {
                        float a = 2f * Mathf.PI * k / tranches;
                        var d = new Vector3(Mathf.Sin(v) * Mathf.Cos(a), Mathf.Cos(v), Mathf.Sin(v) * Mathf.Sin(a));
                        Ajouter(centre + d * rayon, d, i <= anneaux / 2 ? haut : bas);
                    }
                }
                for (int i = 0; i < anneaux; i++)
                    for (int k = 0; k < tranches; k++)
                    {
                        int a = debut + i * (tranches + 1) + k, c = a + tranches + 1;
                        Quad(a, a + 1, c + 1, c);
                    }
            }

            public void Tore(Vector3 centre, float rayon, float epaisseur, Color couleur, int tours = 16, int cotes = 6)
            {
                int debut = sommets.Count;
                for (int i = 0; i <= tours; i++)
                {
                    float a = 2f * Mathf.PI * i / tours;
                    var axe = new Vector3(Mathf.Cos(a), Mathf.Sin(a), 0f);
                    for (int k = 0; k <= cotes; k++)
                    {
                        float b = 2f * Mathf.PI * k / cotes;
                        var d = axe * Mathf.Cos(b) + Vector3.forward * Mathf.Sin(b);
                        Ajouter(centre + axe * rayon + d * epaisseur, d, couleur);
                    }
                }
                for (int i = 0; i < tours; i++)
                    for (int k = 0; k < cotes; k++)
                    {
                        int a = debut + i * (cotes + 1) + k, c = a + cotes + 1;
                        Quad(a, c, c + 1, a + 1);
                    }
            }

            void Ajouter(Vector3 p, Vector3 n, Color c)
            {
                sommets.Add(p);
                normales.Add(n);
                couleurs.Add(c);
            }

            void Quad(int a, int b, int c, int d)
            {
                triangles.Add(a); triangles.Add(b); triangles.Add(c);
                triangles.Add(a); triangles.Add(c); triangles.Add(d);
            }

            public Mesh Fini(string nom)
            {
                var mesh = new Mesh { name = nom };
                mesh.SetVertices(sommets);
                mesh.SetNormals(normales);
                mesh.SetColors(couleurs);
                mesh.SetTriangles(triangles, 0);
                mesh.RecalculateBounds();
                return mesh;
            }
        }
    }
}
