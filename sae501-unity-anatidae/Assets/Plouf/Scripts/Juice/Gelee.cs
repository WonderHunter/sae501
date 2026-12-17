using System;
using System.Collections.Generic;
using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Le « juice » des persos, par-dessus les animations de Blender (dans LateUpdate, après l'Animator) :
    /// - le corps est une gelée : il respire, s'écrase à l'atterrissage, s'étire quand ça accélère, penche avec du retard dans les virages ;
    /// - queues, nageoires, tentacules, langue, antennes et pattes ballottent : chaque membre est une chaîne de ressorts ;
    /// - les yeux clignent et suivent le voisin le plus proche ;
    /// - Choc() : la gifle fait partir la tête sur le côté, le corps s'écrase, les yeux s'écarquillent ;
    /// - Frapper() : un membre (queue, tentacule, bras) s'étire comme un élastique jusqu'à une cible, tape, puis revient en vibrant.
    /// Tout passe par les os du squelette exporté par crea/outils/animer.py (noms : Centre, Corps, Queue, Tentacule3_0...).
    /// </summary>
    [DefaultExecutionOrder(200)]
    public class Gelee : MonoBehaviour
    {
        public Animator animateur;
        [Tooltip("Force de tous les effets (0 = animations de Blender seules)")]
        [Range(0f, 2f)] public float intensite = 1f;

        Coureur coureur;
        Seabob seabob;
        Transform centre, corps;
        Vector3 axeOs = Vector3.up;     // axe local des os le long de leur longueur (le même pour tous les os)

        // Part du chemin du coureur que les membres suivent tout de suite. Les ressorts freinent la vitesse absolue :
        // sans ça, en course, un membre traîne de amorti × vitesse / raideur derrière sa pose (1 à 2 m) et s'étire au maximum.
        // Avec 0,9, il ne garde que 10 % de ce retard : ça ballotte encore dans les virages et les accélérations.
        const float SuiviMembres = 0.9f;
        // étirement maximal d'un membre qui ballotte (en frappant, 8 : l'élastique va chercher la cible)
        const float EtirementMax = 1.3f, EcrasementMax = 0.75f;
        bool construit;

        // ressorts du corps
        float ecrase, ecraseV;           // > 0 : étiré en hauteur, < 0 : écrasé
        Vector3 penche, pencheV;         // degrés : x tangage, y lacet, z roulis
        Vector3 decale, decaleV;         // mètres
        Vector3 vitessePrec, accel, dernierePosition;
        Vector3 deplacement;             // chemin fait par le coureur depuis l'image d'avant (les membres le suivent)
        float surprise;                  // yeux écarquillés après un choc
        float phase;

        // yeux
        readonly List<Transform> yeux = new List<Transform>();
        readonly List<Transform> pupilles = new List<Transform>();
        float clignA, clignement, clignDebut = -1f;
        bool doubleClign;
        Vector3 regard;

        readonly List<Chaine> chaines = new List<Chaine>();

        // Pose de base de chaque os qu'on modifie. Unity ne réécrit pas un os que l'animation ne bouge pas :
        // sans ça, nos modifications s'empileraient d'une image à l'autre (et l'os partirait à l'infini).
        class Base
        {
            public Transform t;
            public Vector3 p, s, pe, se;
            public Quaternion r, re;
            public bool ok;
        }
        readonly List<Base> bases = new List<Base>();

        void Suivre(Transform t)
        {
            if (t != null && !bases.Exists(b => b.t == t)) bases.Add(new Base { t = t });
        }

        /// <summary>Avant de modifier : reprend la pose de l'animation, ou la pose de base si l'animation n'a rien écrit.</summary>
        void LirePoses()
        {
            foreach (var b in bases)
            {
                var t = b.t;
                Vector3 p = t.localPosition, s = t.localScale;
                var r = t.localRotation;
                if (b.ok && p == b.pe) t.localPosition = b.p; else b.p = p;
                if (b.ok && r == b.re) t.localRotation = b.r; else b.r = r;
                if (b.ok && s == b.se) t.localScale = b.s; else b.s = s;
                b.ok = true;
            }
        }

        /// <summary>Après avoir modifié : note ce qu'on a écrit.</summary>
        void NoterPoses()
        {
            foreach (var b in bases)
            {
                b.pe = b.t.localPosition;
                b.re = b.t.localRotation;
                b.se = b.t.localScale;
            }
        }

        class Chaine
        {
            public string nom;
            public Transform[] os;
            public float raideur, amorti, longueurSeule;
            public bool boutRigide, prise;
            public bool aPlat;   // ne ballotte que dans le plan horizontal du coureur (une queue de poisson : gauche-droite)
            public Vector3[] pts, vit, tetes, dirs, cibles;
            public float[] longueurs;
            public bool init;
            public Frappe frappe;
        }

        class Frappe
        {
            public Func<Vector3> cible;
            public Action touche;
            public float t0, elan, coup, tenue, retour;
            public bool fait;
            public Vector3 cote;
        }

        /// <summary>Position du corps (pour viser le visage ou les fesses d'un coureur).</summary>
        public Vector3 CentreCorps => corps != null ? corps.position : transform.position + Vector3.up * 1.1f;

        void Awake()
        {
            coureur = GetComponent<Coureur>();
            seabob = GetComponent<Seabob>();
            // contre un mur, le freinage brutal le faisait pencher en avant, dans le mur : la tête repart en arrière
            if (seabob != null) seabob.Cogne += (normale, force) => Choc(normale, force);
            phase = UnityEngine.Random.value * 10f;
            clignA = Time.time + UnityEngine.Random.Range(1f, 3f);
        }

        // -----------------------------------------------------------------
        // Ce que les autres scripts déclenchent
        // -----------------------------------------------------------------
        /// <summary>Coup reçu : la tête part dans la direction du coup, le corps s'écrase, les yeux s'écarquillent.</summary>
        public void Choc(Vector3 direction, float force = 1f)
        {
            force *= intensite;
            ecraseV -= 9f * force;
            if (direction.sqrMagnitude > 1e-4f)
            {
                var d = direction.normalized;
                decaleV += d * 3.5f * force;
                var local = transform.InverseTransformDirection(d);
                pencheV += new Vector3(-local.z * 260f, local.x * 520f, -local.x * 380f) * force;
            }
            surprise = Mathf.Max(surprise, 1f);
        }

        /// <summary>S'étire d'un coup (accélération d'un anneau, départ) puis vibre.</summary>
        public void Etirer(float force = 0.3f) => ecraseV += 9f * force * intensite;

        /// <summary>Petit sursaut (tir, lancer) : le corps recule et s'écrase un peu.</summary>
        public void Recul(float force = 0.5f)
        {
            ecraseV -= 5f * force * intensite;
            decaleV -= transform.forward * 2.5f * force * intensite;
            pencheV.x += 180f * force * intensite;
        }

        /// <summary>
        /// Un membre s'étire jusqu'à la cible, tape (touche() est appelé au contact), tient un instant, puis revient en vibrant.
        /// prefixe : "Queue", "Tentacule", "BrasD"... ; c'est la chaîne la plus proche de la cible qui frappe.
        /// </summary>
        public bool Frapper(string prefixe, Func<Vector3> cible, Action touche, float elan = 0.12f, float coup = 0.09f, float tenue = 0.07f, float retour = 0.32f)
        {
            Construire();
            Chaine meilleure = null;
            float mieux = float.MaxValue;
            var p = cible();
            foreach (var c in chaines)
            {
                if (!c.nom.StartsWith(prefixe) || c.frappe != null) continue;
                float d = (c.os[0].position - p).sqrMagnitude + (c.prise ? 100f : 0f);
                if (d < mieux)
                {
                    mieux = d;
                    meilleure = c;
                }
            }
            if (meilleure == null) return false;
            var vers = p - meilleure.os[0].position;
            meilleure.frappe = new Frappe
            {
                cible = cible, touche = touche, t0 = Time.time, elan = elan, coup = coup, tenue = tenue, retour = retour,
                cote = Vector3.Cross(Vector3.up, vers).normalized
            };
            return true;
        }

        // -----------------------------------------------------------------
        // Mode borne : on ne secoue que les persos qu'on voit
        // -----------------------------------------------------------------
        Renderer rendu;

        /// <summary>Faux si le perso n'est sur aucun écran, ou à plus de 45 m de toutes les caméras de la course
        /// (son Animator est alors coupé aussi, voir Qualite). Une frappe en cours continue toujours : elle touche la cible.</summary>
        bool AVoir()
        {
            foreach (var c in chaines) if (c.frappe != null) return true;
            if (rendu == null) rendu = animateur.GetComponentInChildren<SkinnedMeshRenderer>();
            if (rendu != null && !rendu.isVisible) return false;
            var course = Course.Instance;
            if (course == null || course.Etat != EtatCourse.Course) return true;
            var p = transform.position;
            foreach (var cp in course.cameras)
                if (cp != null && cp.Camera != null && cp.Camera.isActiveAndEnabled
                    && (cp.Camera.transform.position - p).sqrMagnitude < 45f * 45f) return true;
            return false;
        }

        // -----------------------------------------------------------------
        // Construction : on retrouve les os par leur nom
        // -----------------------------------------------------------------
        void Construire()
        {
            if (construit || animateur == null) return;
            construit = true;
            var tous = new Dictionary<string, Transform>();
            foreach (var t in animateur.GetComponentsInChildren<Transform>(true))
                if (!tous.ContainsKey(t.name)) tous[t.name] = t;
            Transform T(string n) => tous.TryGetValue(n, out var t) ? t : null;

            centre = T("Centre");
            corps = T("Corps");

            // l'axe des os : on le mesure sur deux os qui se suivent
            foreach (var (a, b) in new[] { ("Nageoire_G", "Nageoire_G_bout"), ("Tentacule0_0", "Tentacule0_1"), ("Langue_0", "Langue_1"), ("Bras_D", "AvantBras_D") })
            {
                var ta = T(a);
                var tb = T(b);
                if (ta == null || tb == null) continue;
                var d = ta.InverseTransformDirection(tb.position - ta.position);
                int i = Mathf.Abs(d.x) > Mathf.Abs(d.y) ? (Mathf.Abs(d.x) > Mathf.Abs(d.z) ? 0 : 2) : (Mathf.Abs(d.y) > Mathf.Abs(d.z) ? 1 : 2);
                axeOs = Vector3.zero;
                axeOs[i] = Mathf.Sign(d[i]);
                break;
            }

            void Ajouter(string nom, float raideur, float amorti, float longueurSeule, bool boutRigide, bool prise, params string[] noms)
            {
                var os = new List<Transform>();
                foreach (var n in noms)
                {
                    var t = T(n);
                    if (t == null) return;
                    os.Add(t);
                }
                int k = os.Count;
                chaines.Add(new Chaine
                {
                    nom = nom, os = os.ToArray(), raideur = raideur, amorti = amorti, longueurSeule = longueurSeule,
                    boutRigide = boutRigide, prise = prise, pts = new Vector3[k], vit = new Vector3[k], tetes = new Vector3[k],
                    dirs = new Vector3[k], cibles = new Vector3[k], longueurs = new float[k]
                });
            }

            // membres mous (raideur basse = ça ballotte plus)
            Ajouter("Queue", 70f, 6f, 0.65f, true, false, "Queue");
            // la queue ne bat que de gauche à droite, sans s'étirer (2026-12-04 : celle du poisson-clown montait et descendait)
            if (chaines.Count > 0 && chaines[chaines.Count - 1].nom == "Queue") chaines[chaines.Count - 1].aPlat = true;
            Ajouter("Nez", 60f, 4.5f, 0.6f, false, false, "Nez");
            Ajouter("Yeux", 170f, 17f, 0.5f, false, false, "Yeux");   // tiges des yeux du crabe : raides et amorties (2026-12-04 : « remuent trop »)
            Ajouter("Levres", 120f, 6f, 0.5f, false, false, "Levres");
            // pas de ressort sur le couvercle de l'huître : le ressort freine la vitesse absolue, donc en course la coque
            // traînait d'1 à 2 m derrière et fouettait dans les virages. Elle suit l'animation de Blender (et l'écrasement du corps).
            foreach (var s in new[] { "G", "D" })
                Ajouter("Nageoire" + s, 170f, 9f, 0.3f, false, true, "Nageoire_" + s, "Nageoire_" + s + "_bout");
            for (int i = 0; i < 8; i++)
            {
                bool prise = i == 5 || i == 6;
                Ajouter("Tentacule" + i, prise ? 170f : 38f, prise ? 9f : 4f, 0.4f, false, prise, $"Tentacule{i}_0", $"Tentacule{i}_1", $"Tentacule{i}_2", $"Tentacule{i}_3");
            }
            Ajouter("Langue", 150f, 8f, 0.2f, false, true, "Langue_0", "Langue_1", "Langue_2", "Langue_3");
            Ajouter("BrasD", 190f, 10f, 0.8f, true, true, "Bras_D", "AvantBras_D", "Pince_D");
            Ajouter("BrasG", 190f, 10f, 0.5f, true, true, "Bras_G", "Pince_G");
            for (int r = 0; r < 3; r++)
                foreach (var s in new[] { "G", "D" })
                    Ajouter($"Patte{r}{s}", 140f, 15f, 0.6f, false, false, $"Patte{r}_{s}_haut", $"Patte{r}_{s}_bas");   // pattes du crabe : idem

            foreach (var n in new[] { "Oeil_G", "Oeil_D" })
                if (T(n) != null) yeux.Add(T(n));
            foreach (var n in new[] { "Pupille_G", "Pupille_D" })
                if (T(n) != null) pupilles.Add(T(n));

            Suivre(centre);
            Suivre(corps);
            foreach (var c in chaines)
                foreach (var os in c.os) Suivre(os);
            foreach (var t in yeux) Suivre(t);
            foreach (var t in pupilles) Suivre(t);
        }

        // -----------------------------------------------------------------
        void LateUpdate()
        {
            Construire();
            if (centre == null) return;
            if (Qualite.Borne && !AVoir()) return;
            float dt = Mathf.Min(Time.deltaTime, 1f / 30f);
            if (dt <= 0f) return;

            LirePoses();
            // replacé sur la piste (téléporté) : les membres repartent de leur pose, sans s'étirer sur des mètres
            deplacement = transform.position - dernierePosition;
            if (deplacement.sqrMagnitude > 25f)
            {
                foreach (var c in chaines) c.init = false;
                accel = Vector3.zero;
                vitessePrec = seabob != null ? seabob.Corps.linearVelocity : Vector3.zero;
                deplacement = Vector3.zero;
            }
            dernierePosition = transform.position;
            Ressorts(dt);
            AppliquerCorps();
            foreach (var c in chaines) Membre(c, dt);
            Yeux(dt);
            NoterPoses();
        }

        void Ressorts(float dt)
        {
            // accélération du seabob (filtrée), vue depuis le coureur
            var v = seabob != null ? seabob.Corps.linearVelocity : Vector3.zero;
            var a = (v - vitessePrec) / dt;
            vitessePrec = v;
            accel = Vector3.Lerp(accel, a, 1f - Mathf.Exp(-12f * dt));
            var local = transform.InverseTransformDirection(accel);
            float k = intensite;

            float respire = 0.035f * Mathf.Sin(Time.time * 2.4f + phase);
            float cibleEcrase = respire + Mathf.Clamp(-local.y * 0.006f, -0.3f, 0.25f) + Mathf.Clamp(Mathf.Abs(local.z) * 0.002f, 0f, 0.08f);
            if (seabob != null && seabob.EnTurbo) cibleEcrase += 0.08f;
            ecraseV += (130f * (cibleEcrase * k - ecrase) - 7f * ecraseV) * dt;
            ecrase += ecraseV * dt;
            ecrase = Mathf.Clamp(ecrase, -0.45f, 0.6f);

            // il penche avec du retard : en arrière quand ça accélère, vers l'extérieur dans les virages
            var ciblePenche = new Vector3(Mathf.Clamp(local.z * 0.7f, -16f, 16f), 0f, Mathf.Clamp(local.x * 1.1f, -22f, 22f)) * k;
            pencheV += (90f * (ciblePenche - penche) - 8f * pencheV) * dt;
            penche += pencheV * dt;
            decaleV += (110f * -decale - 8f * decaleV) * dt;
            decale += decaleV * dt;
            surprise = Mathf.MoveTowards(surprise, 0f, dt * 1.6f);
        }

        void AppliquerCorps()
        {
            centre.position += decale;
            var rot = Quaternion.AngleAxis(penche.y, transform.up) * Quaternion.AngleAxis(-penche.x, transform.right) * Quaternion.AngleAxis(penche.z, transform.forward);
            centre.rotation = rot * centre.rotation;
            if (corps == null) return;
            // écrasé / étiré sans changer de volume, le long de l'axe de l'os qui pointe vers le haut
            var haut = corps.InverseTransformDirection(transform.up);
            int i = Mathf.Abs(haut.x) > Mathf.Abs(haut.y) ? (Mathf.Abs(haut.x) > Mathf.Abs(haut.z) ? 0 : 2) : (Mathf.Abs(haut.y) > Mathf.Abs(haut.z) ? 1 : 2);
            float h = 1f + ecrase;
            float l = 1f / Mathf.Sqrt(Mathf.Max(h, 0.2f));
            var s = corps.localScale;
            for (int j = 0; j < 3; j++) s[j] *= j == i ? h : l;
            corps.localScale = s;
        }

        void Membre(Chaine c, float dt)
        {
            int n = c.os.Length;
            // pose donnée par l'animation : têtes, directions, longueurs
            for (int k = 0; k < n; k++)
            {
                c.tetes[k] = c.os[k].position;
                c.dirs[k] = c.os[k].rotation * axeOs;
            }
            for (int k = 0; k < n; k++)
            {
                c.longueurs[k] = k < n - 1 ? Mathf.Max(0.05f, (c.tetes[k + 1] - c.tetes[k]).magnitude)
                                           : (n > 1 ? c.longueurs[k - 1] : c.longueurSeule);
                c.cibles[k] = c.tetes[k] + c.dirs[k] * c.longueurs[k];
            }

            // une frappe en cours remplace la pose de l'animation
            float raideur = c.raideur * Mathf.Lerp(0.6f, 1.4f, Mathf.Clamp01(intensite));
            var f = c.frappe;
            if (f != null)
            {
                float t = Time.time - f.t0;
                float poids;
                float avance;
                if (t < f.elan) { poids = Mathf.SmoothStep(0f, 1f, t / f.elan); avance = 0f; }
                else if (t < f.elan + f.coup) { poids = 1f; avance = Mathf.Pow((t - f.elan) / f.coup, 2f); }
                else if (t < f.elan + f.coup + f.tenue) { poids = 1f; avance = 1f; }
                else { poids = 1f - Mathf.SmoothStep(0f, 1f, (t - f.elan - f.coup - f.tenue) / f.retour); avance = 1f; }
                if (!f.fait && t >= f.elan + f.coup)
                {
                    f.fait = true;
                    f.touche?.Invoke();
                }
                var racine = c.tetes[0];
                var but = f.cible();
                var vers = but - racine;
                float total = 0f;
                foreach (var lg in c.longueurs) total += lg;
                var dirElan = (-vers.normalized * 0.7f + Vector3.up * 0.9f + f.cote * 0.3f).normalized;
                for (int k = 0; k < n; k++)
                {
                    float u = (k + 1f) / n;
                    var elan = racine + dirElan * total * u * 1.2f;
                    var coup = racine + vers * u + (Vector3.up * 0.9f + f.cote * 0.6f) * Mathf.Sin(Mathf.PI * u) * (1f - avance) * Mathf.Min(vers.magnitude, 4f) * 0.4f;
                    var q = Vector3.Lerp(elan, coup, avance);
                    c.cibles[k] = Vector3.Lerp(c.cibles[k], q, poids);
                }
                raideur *= Mathf.Lerp(1f, 6f, poids);
                if (t > f.elan + f.coup + f.tenue + f.retour) c.frappe = null;
            }

            // ressorts : chaque bout suit sa cible avec du retard (et dépasse un peu)
            bool casse = false;
            for (int k = 0; k < n; k++)
                if (float.IsNaN(c.pts[k].x) || float.IsInfinity(c.pts[k].x) || (c.pts[k] - c.cibles[k]).sqrMagnitude > 400f) casse = true;
            if (!c.init || casse)
            {
                for (int k = 0; k < n; k++) { c.pts[k] = c.cibles[k]; c.vit[k] = Vector3.zero; }
                c.init = true;
            }
            else
                for (int k = 0; k < n; k++) c.pts[k] += deplacement * SuiviMembres;
            int pas = dt > 0.02f ? 2 : 1;
            float h = dt / pas;
            for (int p = 0; p < pas; p++)
                for (int k = 0; k < n; k++)
                {
                    c.vit[k] += (raideur * (c.cibles[k] - c.pts[k]) - c.amorti * c.vit[k]) * h;
                    c.pts[k] += c.vit[k] * h;
                }
            if (c.aPlat && c.frappe == null)
            {
                var haut = transform.up;
                for (int k = 0; k < n; k++)
                {
                    c.pts[k] = c.cibles[k] + Vector3.ProjectOnPlane(c.pts[k] - c.cibles[k], haut);
                    c.vit[k] = Vector3.ProjectOnPlane(c.vit[k], haut);
                }
            }

            // on pose les os : chaque morceau part du bout du précédent, tourné et étiré vers son point
            var tete = c.tetes[0];
            for (int k = 0; k < n; k++)
            {
                var vers = c.pts[k] - tete;
                float lg = vers.magnitude;
                if (lg < 1e-4f) continue;
                var cible = c.frappe != null ? 8f : EtirementMax;   // en frappant, il peut s'étirer beaucoup plus (élastique)
                lg = Mathf.Clamp(lg, c.longueurs[k] * (c.frappe != null ? 0.45f : EcrasementMax), c.longueurs[k] * cible);
                var dir = vers / vers.magnitude;
                var os = c.os[k];
                os.SetPositionAndRotation(tete, Quaternion.FromToRotation(c.dirs[k], dir) * os.rotation);
                if (!(c.boutRigide && k == n - 1))
                {
                    var s = os.localScale;
                    int i = axeOs.x != 0 ? 0 : axeOs.y != 0 ? 1 : 2;
                    s[i] *= lg / c.longueurs[k];
                    os.localScale = s;
                }
                tete += dir * lg;
            }
        }

        void Yeux(float dt)
        {
            // clignements (parfois deux de suite)
            if (Time.time >= clignA)
            {
                clignDebut = Time.time;
                doubleClign = UnityEngine.Random.value < 0.25f;
                clignA = Time.time + UnityEngine.Random.Range(1.6f, 4.5f);
            }
            float t = Time.time - clignDebut;
            clignement = t < 0.14f ? Mathf.Sin(t / 0.14f * Mathf.PI) : (doubleClign && t > 0.22f && t < 0.36f ? Mathf.Sin((t - 0.22f) / 0.14f * Mathf.PI) : 0f);
            float ouvert = (1f - 0.92f * clignement) * (1f + 0.35f * surprise);
            foreach (var oeil in yeux)
            {
                var haut = oeil.InverseTransformDirection(transform.up);
                int i = Mathf.Abs(haut.x) > Mathf.Abs(haut.y) ? (Mathf.Abs(haut.x) > Mathf.Abs(haut.z) ? 0 : 2) : (Mathf.Abs(haut.y) > Mathf.Abs(haut.z) ? 1 : 2);
                var s = oeil.localScale;
                for (int j = 0; j < 3; j++) s[j] *= j == i ? ouvert : 1f + 0.3f * surprise;
                oeil.localScale = s;
            }

            // le regard suit le voisin le plus proche, sinon regarde là où on tourne
            var vise = transform.forward + transform.right * (seabob != null ? seabob.Direction * 0.5f : 0f);
            var course = Course.Instance;
            if (course != null)
            {
                float mieux = 18f;
                foreach (var autre in course.coureurs)
                {
                    if (autre == coureur) continue;
                    var d = autre.transform.position - transform.position;
                    float dist = d.magnitude;
                    if (dist < mieux && Vector3.Dot(d, transform.forward) > -0.3f * dist)
                    {
                        mieux = dist;
                        vise = d / dist;
                    }
                }
            }
            regard = Vector3.Slerp(regard.sqrMagnitude > 0f ? regard : transform.forward, vise.normalized, 1f - Mathf.Exp(-5f * dt));
            var tourne = Quaternion.FromToRotation(transform.forward, Vector3.RotateTowards(transform.forward, regard, 35f * Mathf.Deg2Rad, 0f));
            foreach (var p in pupilles) p.rotation = tourne * p.rotation;
        }
    }
}
