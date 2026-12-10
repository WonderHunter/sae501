using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Ombre ronde sous un coureur : posée sur le fond (rayon vers le bas sur les parois), ou sur l'eau quand il nage
    /// en surface ; plus grande et plus pâle quand il s'éloigne du sol. Un seul petit carré par coureur : presque gratuit.
    /// </summary>
    public class OmbreRonde : MonoBehaviour
    {
        public Material materiau;
        public float taille = 2.4f;
        public float portee = 14f;
        public LayerMask sol = 1;

        Transform ombre;
        Coureur coureur;
        Mesh maillage;
        readonly Color32[] couleurs = new Color32[4];

        void Start()
        {
            coureur = GetComponent<Coureur>();
            var go = new GameObject("Ombre");
            go.layer = gameObject.layer;
            ombre = go.transform;
            maillage = new Mesh { name = "Ombre ronde" };
            maillage.vertices = new[] { new Vector3(-0.5f, 0, -0.5f), new Vector3(0.5f, 0, -0.5f), new Vector3(0.5f, 0, 0.5f), new Vector3(-0.5f, 0, 0.5f) };
            maillage.uv = new[] { new Vector2(0, 0), new Vector2(1, 0), new Vector2(1, 1), new Vector2(0, 1) };
            maillage.triangles = new[] { 0, 2, 1, 0, 3, 2 };
            maillage.colors32 = couleurs;
            maillage.bounds = new Bounds(Vector3.zero, Vector3.one * 2f);
            go.AddComponent<MeshFilter>().sharedMesh = maillage;
            var rendu = go.AddComponent<MeshRenderer>();
            rendu.sharedMaterial = materiau;
            rendu.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            rendu.receiveShadows = false;
            rendu.lightProbeUsage = UnityEngine.Rendering.LightProbeUsage.Off;
            rendu.reflectionProbeUsage = UnityEngine.Rendering.ReflectionProbeUsage.Off;
        }

        void OnDestroy()
        {
            if (ombre != null) Destroy(ombre.gameObject);
            if (maillage != null) Destroy(maillage);
        }

        void LateUpdate()
        {
            if (ombre == null) return;
            var p = transform.position + Vector3.up * 0.5f;
            bool touche = Physics.Raycast(p, Vector3.down, out var h, portee, sol, QueryTriggerInteraction.Ignore);
            var point = touche ? h.point : p - Vector3.up * portee;
            var normale = touche ? h.normal : Vector3.up;
            // en surface : l'ombre se pose sur l'eau
            var piste = Piste.Instance;
            if (piste != null && piste.Donnees != null && coureur != null)
            {
                float eau = piste.Surface(coureur.S, transform.position);
                if (transform.position.y > eau - 1.2f && point.y < eau)
                {
                    point = new Vector3(transform.position.x, eau + 0.03f, transform.position.z);
                    normale = Vector3.up;
                    touche = true;
                }
            }
            float hauteur = Mathf.Max(0f, p.y - point.y - 0.5f);
            float force = touche ? Mathf.Clamp01(1f - hauteur / portee) : 0f;
            byte a = (byte)(force * force * 255f);
            if (couleurs[0].a != a)
            {
                for (int i = 0; i < 4; i++) couleurs[i] = new Color32(255, 255, 255, a);
                maillage.colors32 = couleurs;
            }
            ombre.position = point + normale * 0.04f;
            var avant = Vector3.ProjectOnPlane(transform.forward, normale);
            if (avant.sqrMagnitude < 1e-4f) avant = Vector3.ProjectOnPlane(Vector3.forward, normale);
            ombre.rotation = Quaternion.LookRotation(avant, normale);
            ombre.localScale = Vector3.one * taille * (1f + hauteur * 0.08f);
        }
    }
}
