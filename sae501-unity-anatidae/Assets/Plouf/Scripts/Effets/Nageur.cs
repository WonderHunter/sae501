using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Animal du décor (L'aquarium englouti : baleine, requins, tortues) : il nage sur place, en ondulant doucement.
    /// L'origine de l'objet est au centre de l'animal (export Blender) ; chaque animal a son propre rythme.
    /// </summary>
    public class Nageur : MonoBehaviour
    {
        public float amplitude = 0.6f;   // mètres de haut en bas
        public float lacet = 6f;         // degrés de gauche à droite
        public float periode = 5f;       // secondes

        Vector3 depart;
        Quaternion orientation;
        float phase;

        void Start()
        {
            // en coordonnées du monde : le FBX du niveau n'a pas forcément l'axe Y en haut dans ses objets
            depart = transform.position;
            orientation = transform.rotation;
            phase = Random.value * Mathf.PI * 2f;
            periode *= Random.Range(0.8f, 1.25f);
            // les gros (la baleine) bougent plus lentement et plus large
            float taille = GetComponent<Renderer>() != null ? GetComponent<Renderer>().bounds.size.magnitude : 10f;
            if (taille > 20f) { periode *= 1.8f; amplitude *= 2f; lacet *= 0.5f; }
        }

        void Update()
        {
            float t = Time.time * Mathf.PI * 2f / periode + phase;
            transform.position = depart + Vector3.up * (Mathf.Sin(t) * amplitude);
            transform.rotation = Quaternion.AngleAxis(Mathf.Sin(t * 0.5f) * lacet, Vector3.up)
                                 * Quaternion.AngleAxis(Mathf.Cos(t) * lacet * 0.4f, Vector3.right) * orientation;
        }
    }
}
