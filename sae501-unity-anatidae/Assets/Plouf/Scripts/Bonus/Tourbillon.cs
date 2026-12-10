using UnityEngine;

namespace Plouf
{
    /// <summary>Tourbillon d'écume à la surface de la cuvette (Tout à l'égout) : il tourne, et s'emballe pendant la chasse d'eau.</summary>
    public class Tourbillon : MonoBehaviour
    {
        public float vitesse = 12f;        // degrés par seconde
        public float vitesseChasse = 70f;

        float actuelle;
        bool trous;

        /// <summary>L'écume ne se dessine pas dans les bouches des tuyaux qui débouchent dans la cuvette : le haut de l'entrée
        /// du siphon et le bas du bec de cuivre passent la ligne d'eau, et l'écume se voyait en travers, depuis le tuyau.
        /// Un bout d'axe par bouche (de 1 m devant à 12 m dedans), à donner au matériau du décor (_TrouA0/B0, _TrouA1/B1).</summary>
        void PercerBouches(Piste piste)
        {
            trous = true;
            var tuyau = piste.Donnees != null ? piste.Donnees.tuyau : null;
            if (tuyau == null || tuyau.bouches == null || tuyau.bouches.Length == 0) return;
            var haut = Vector3.up * tuyau.decalage;
            var bloc = new MaterialPropertyBlock();
            for (int k = 0; k < Mathf.Min(2, tuyau.bouches.Length); k++)
            {
                var b = tuyau.bouches[k];
                bloc.SetVector(k == 0 ? "_TrouA0" : "_TrouA1", piste.Centre(b.s - b.dedans) + haut);
                bloc.SetVector(k == 0 ? "_TrouB0" : "_TrouB1", piste.Centre(b.s + b.dedans * 12f) + haut);
            }
            bloc.SetFloat("_TrouRayon", tuyau.rayon + 1.2f);   // jusqu'au dehors de la paroi
            GetComponent<Renderer>().SetPropertyBlock(bloc);
        }

        void Update()
        {
            var piste = Piste.Instance;
            if (!trous && piste != null) PercerBouches(piste);
            float vise = piste != null && piste.ChasseEnCours ? vitesseChasse : vitesse;
            actuelle = Mathf.Lerp(actuelle, vise, 1f - Mathf.Exp(-1.5f * Time.deltaTime));
            // la piste tourne dans le sens des aiguilles d'une montre vue de dessus : l'eau aussi
            transform.Rotate(0f, actuelle * Time.deltaTime, 0f, Space.World);
        }
    }
}
