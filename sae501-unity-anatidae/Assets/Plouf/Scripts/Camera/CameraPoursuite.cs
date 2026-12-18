using UnityEngine;
using UnityEngine.SceneManagement;

namespace Plouf
{
    /// <summary>
    /// Caméra derrière le coureur. Elle suit ses virages, un peu ses plongées, et ne traverse pas les parois.
    /// Garde-fous :
    ///  - la position voulue ET la position lissée sont ramenées devant ce qui les sépare du coureur
    ///    (dans un virage de tuyau, le lissage coupait la courbe et passait derrière la paroi) ;
    ///  - la caméra est une sphère assez grosse pour que les coins de l'image (le plan proche) restent devant les parois :
    ///    en écran partagé l'image est très large, ses coins sont à 75 cm de la caméra (on voyait à travers les murs) ;
    ///  - le point d'où l'on vise, au-dessus du coureur, est lui aussi gardé sous le plafond (au plafond d'un tuyau,
    ///    il passait de l'autre côté et la caméra avec) ; les parois sont vues des deux côtés ;
    ///  - du décor visible sans collision (fait pour les coureurs, qui nagent plus bas) arrête aussi la caméra :
    ///    l'île de mousse, les rochers de la faille... (`mursVisibles`, copiés dans une scène physique à part, que seule
    ///    la caméra interroge) ;
    ///  - les autres coureurs qui passent entre la caméra et le joueur (ou tout près d'elle) s'effacent en pointillés,
    ///    pour cette caméra seulement (en écran partagé, chacun voit ce qui le gêne lui), réglé juste avant le rendu ;
    ///  - jamais à cheval sur la surface de l'eau (l'image était coupée en deux par la ligne d'eau) ;
    ///  - le milieu où est la caméra (air ou eau, et lequel) se lit là où est la caméra, pas là où est le coureur :
    ///    le brouillard sous-marin ne s'allume plus quand le coureur plonge dans un tuyau alors que la caméra est dans l'air.
    /// </summary>
    [RequireComponent(typeof(Camera))]
    public class CameraPoursuite : MonoBehaviour
    {
        public Transform cible;
        public float distance = 8f;
        public float hauteur = 4.2f;
        public float regardDevant = 6f;
        public float souplesse = 6f;
        [Tooltip("Champ de vision à l'arrêt, à pleine vitesse, en turbo (degrés) : il s'ouvre avec la vitesse")]
        public float champArret = 56f;
        public float champ = 66f;
        public float champTurbo = 80f;
        [Tooltip("Écran partagé : l'image est deux fois moins haute, on resserre le champ et on rapproche la caméra pour que le perso reste lisible")]
        public float champPartage = 0.75f;
        public float distancePartage = 0.85f;
        [Tooltip("Ce qui bloque la caméra (les parois)")]
        public LayerMask obstacles = 1;
        [Tooltip("Rayon minimal de la caméra contre les parois (m) ; il grandit pour garder les coins de l'image devant les parois")]
        public float rayon = 0.45f;
        [Tooltip("Distance minimale à la surface de l'eau (m)")]
        public float margeSurface = 0.45f;
        [Tooltip("Décor visible sans collision que la caméra ne traverse pas (nom des objets du niveau)")]
        public string[] mursVisibles = { "Ile de mousse", "Bout du canal", "Rochers", "Rocher de la cascade", "Passerelle", "Arche" };
        [Tooltip("Visibilité d'un coureur qui passe entre la caméra et le joueur (0 = invisible, 1 = normal)")]
        public float visibiliteDevant = 0.3f;
        [Tooltip("Un coureur plus près de la caméra que ça (m) commence à s'effacer")]
        public float distanceFondu = 5f;

        public Camera Camera { get; private set; }
        /// <summary>Le coureur suivi.</summary>
        public Coureur Coureur { get; private set; }
        /// <summary>Avancement de la caméra elle-même sur la piste (m) et hauteur de l'eau là où elle est.</summary>
        public float SCamera { get; private set; }
        public float NiveauEau { get; private set; }
        public bool AMesure { get; private set; }

        Seabob seabob;
        bool Partage => Camera.rect.height < 0.9f;

        // les murs visibles, une fois par niveau chargé, pour les deux caméras
        static Scene sceneMurs;
        static PhysicsScene murs;

        // coureurs effacés (par caméra)
        const float RayonCoureur = 1.3f;
        static readonly int IdFondu = Shader.PropertyToID("_Fondu");
        static MaterialPropertyBlock bloc;
        Coureur[] connus;
        float[] fondus;
        Renderer[][] rendus;

        void Awake() => Camera = GetComponent<Camera>();

        void Start() => PreparerMurs(mursVisibles);

        static void PreparerMurs(string[] noms)
        {
            if (sceneMurs.IsValid() || noms == null || noms.Length == 0) return;
            sceneMurs = SceneManager.CreateScene("Murs de la caméra", new CreateSceneParameters(LocalPhysicsMode.Physics3D));
            murs = sceneMurs.GetPhysicsScene();
            foreach (var r in FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None))
            {
                if (!r.transform.root.name.StartsWith("Niveau")) continue;
                var nom = r.name.Split('#')[0].Trim();
                if (System.Array.IndexOf(noms, nom) < 0) continue;
                var filtre = r.GetComponent<MeshFilter>();
                if (filtre == null || filtre.sharedMesh == null) continue;
                var copie = new GameObject(nom);
                copie.transform.SetPositionAndRotation(r.transform.position, r.transform.rotation);
                copie.transform.localScale = r.transform.lossyScale;
                copie.AddComponent<MeshCollider>().sharedMesh = filtre.sharedMesh;
                SceneManager.MoveGameObjectToScene(copie, sceneMurs);
            }
        }

        public void Suivre(Transform nouvelleCible, bool immediat = true)
        {
            cible = nouvelleCible;
            seabob = cible != null ? cible.GetComponent<Seabob>() : null;
            Coureur = cible != null ? cible.GetComponent<Coureur>() : null;
            AMesure = false;
            if (immediat && cible != null) Placer(1f, 1f);
        }

        void LateUpdate()
        {
            if (cible == null) return;
            float k = 1f - Mathf.Exp(-souplesse * Time.deltaTime);
            Placer(k, Mathf.Clamp01(k * 1.6f));
            float vise = champ;
            if (seabob != null)
                vise = seabob.EnTurbo ? champTurbo : Mathf.Lerp(champArret, champ, seabob.VitesseAvant / seabob.vitesseMax);
            if (Partage) vise *= champPartage;
            // s'ouvre vite, se referme doucement
            float reaction = vise > Camera.fieldOfView ? 6f : 2f;
            Camera.fieldOfView = Mathf.Lerp(Camera.fieldOfView, vise, 1f - Mathf.Exp(-reaction * Time.deltaTime));
        }

        void Placer(float k, float kRotation)
        {
            float lacet = seabob != null ? seabob.Lacet : cible.eulerAngles.y;
            float assiette = seabob != null ? seabob.Assiette * 0.5f : 0f;
            var rotation = Quaternion.Euler(-assiette, lacet, 0f);
            float r = RayonCamera();
            // (depuis 30 cm au-dessus du coureur : son origine peut être posée sur le sol, que le rayon verrait tout de suite)
            var depuis = Degager(cible.position + Vector3.up * 0.3f, cible.position + Vector3.up * 1.5f, r);
            float pres = Partage ? distancePartage : 1f;
            var voulu = Degager(depuis, cible.position + (Vector3.up * hauteur - rotation * Vector3.forward * distance) * pres, r);
            var position = Degager(depuis, Vector3.Lerp(transform.position, voulu, k), r);
            // hors de la ligne d'eau : ça la bouge de quelques dizaines de centimètres en hauteur, pas dans une paroi pour autant
            position = HorsDeLaSurface(position);
            transform.position = Degager(depuis, position, r);
            var regard = cible.position + rotation * Vector3.forward * regardDevant + Vector3.up * 1.2f;
            transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(regard - transform.position), kRotation);
        }

        /// <summary>Juste avant que CETTE caméra dessine : chaque coureur prend sa visibilité pour elle. Un adversaire s'efface
        /// s'il est dans le cône qui va de la caméra à la silhouette du joueur, ou tout près de la caméra ; le joueur lui-même
        /// seulement si la caméra est collée à lui (poussée contre une paroi).</summary>
        void OnPreCull()
        {
            var course = Course.Instance;
            if (course == null || course.coureurs == null) return;
            var tous = course.coureurs;
            if (connus != tous)
            {
                connus = tous;
                fondus = new float[tous.Length];
                for (int i = 0; i < fondus.Length; i++) fondus[i] = 1f;
                rendus = new Renderer[tous.Length][];
            }
            bloc ??= new MaterialPropertyBlock();
            var oeil = transform.position;
            var vise = cible != null ? cible.position + Vector3.up * 0.8f : oeil + transform.forward * distance;
            var versVise = vise - oeil;
            float dVise = Mathf.Max(versVise.magnitude, 1e-3f);
            var axe = versVise / dVise;
            float pas = 1f - Mathf.Exp(-12f * Time.unscaledDeltaTime);
            for (int i = 0; i < tous.Length; i++)
            {
                var c = tous[i];
                if (c == null) continue;
                var centre = c.transform.position + Vector3.up * 0.8f;
                float d = Vector3.Distance(centre, oeil);
                float voulu;
                if (c == Coureur) voulu = Mathf.Lerp(0.4f, 1f, Mathf.InverseLerp(1f, 2.5f, d));
                else
                {
                    voulu = Mathf.Lerp(visibiliteDevant, 1f, Mathf.InverseLerp(distanceFondu * 0.5f, distanceFondu, d));
                    float t = Vector3.Dot(centre - oeil, axe);
                    if (t > 0f && t < dVise - 0.5f)
                    {
                        // le cône de la caméra vers la silhouette du joueur s'élargit en s'approchant de lui
                        float ecart = Vector3.Distance(centre, oeil + axe * t);
                        float seuil = RayonCoureur + RayonCoureur * t / dVise;
                        voulu = Mathf.Min(voulu, Mathf.Lerp(visibiliteDevant, 1f, Mathf.InverseLerp(seuil, seuil + 1f, ecart)));
                    }
                }
                fondus[i] = Mathf.Lerp(fondus[i], voulu, pas);
                rendus[i] ??= RendusEffacables(c);
                bloc.Clear();
                bloc.SetFloat(IdFondu, fondus[i] > 0.99f ? 1f : fondus[i]);
                foreach (var r in rendus[i])
                    if (r != null) r.SetPropertyBlock(bloc);
            }
        }

        static Renderer[] RendusEffacables(Coureur c)
        {
            var liste = new System.Collections.Generic.List<Renderer>();
            foreach (var r in c.GetComponentsInChildren<Renderer>(true))
                if ((r is SkinnedMeshRenderer || r is MeshRenderer) && r.sharedMaterial != null && r.sharedMaterial.HasProperty(IdFondu))
                    liste.Add(r);
            return liste.ToArray();
        }

        /// <summary>Rayon de la caméra : au moins 'rayon', et assez pour que les coins du plan proche restent devant les parois.</summary>
        float RayonCamera()
        {
            float proche = Camera.nearClipPlane;
            float h = proche * Mathf.Tan(Camera.fieldOfView * 0.5f * Mathf.Deg2Rad);
            float w = h * Camera.aspect;
            return Mathf.Max(rayon, Mathf.Sqrt(proche * proche + h * h + w * w) + 0.12f);
        }

        /// <summary>Point le plus loin possible vers 'vers' sans que la caméra (une sphère de rayon r) touche une paroi.
        /// Les parois sont vues des deux côtés ; un rayon fin complète la sphère, qui ne voit pas une paroi qu'elle touche
        /// déjà au départ.</summary>
        Vector3 Degager(Vector3 depuis, Vector3 vers, float r)
        {
            var trajet = vers - depuis;
            float d = trajet.magnitude;
            if (d < 1e-3f) return vers;
            var direction = trajet / d;
            float libre = d;
            bool dosAvant = Physics.queriesHitBackfaces;
            Physics.queriesHitBackfaces = true;
            if (Physics.SphereCast(depuis, r, direction, out var touche, d, obstacles, QueryTriggerInteraction.Ignore))
                libre = touche.distance - 0.05f;
            if (Physics.Raycast(depuis, direction, out var rayonFin, d + r, obstacles, QueryTriggerInteraction.Ignore))
                libre = Mathf.Min(libre, rayonFin.distance - r);
            if (sceneMurs.IsValid())
            {
                if (murs.SphereCast(depuis, r, direction, out touche, d, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
                    libre = Mathf.Min(libre, touche.distance - 0.05f);
                if (murs.Raycast(depuis, direction, out rayonFin, d + r, Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore))
                    libre = Mathf.Min(libre, rayonFin.distance - r);
            }
            Physics.queriesHitBackfaces = dosAvant;
            return libre >= d ? vers : depuis + direction * Mathf.Max(libre, 0f);
        }

        Vector3 HorsDeLaSurface(Vector3 p)
        {
            var piste = Piste.Instance;
            if (piste == null || piste.Donnees == null || Coureur == null) return p;
            SCamera = piste.Projeter(p, Coureur.S - distance * 0.7f, 30f);
            NiveauEau = piste.Surface(SCamera, p);
            AMesure = true;
            float ecart = p.y - NiveauEau;
            if (Mathf.Abs(ecart) < margeSurface)
            {
                // du côté du coureur : s'il nage sous l'eau la caméra plonge avec lui, sinon elle reste au-dessus
                bool dessous = cible.position.y < NiveauEau - 0.4f;
                p.y = NiveauEau + (dessous ? -margeSurface : margeSurface);
            }
            return p;
        }
    }
}
