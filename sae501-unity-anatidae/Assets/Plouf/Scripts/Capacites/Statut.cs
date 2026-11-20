using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Ce que les capacités font à un coureur : protégé (gonflé, refermée, recroquevillé), invisible (pieuvre),
    /// étourdi (il part en toupie), collé sur place (bisou du blobfish).
    /// Toutes les attaques passent par Toucher(), qui ne fait rien si le coureur est protégé ou invisible.
    /// </summary>
    [RequireComponent(typeof(Coureur))]
    public class Statut : MonoBehaviour
    {
        float protegeJusqua = -1f, invisibleJusqua = -1f, etourdiJusqua = -1f, colleJusqua = -1f, criJusqua = -1f;

        public bool Protege => Time.time < protegeJusqua;
        public bool Invisible => Time.time < invisibleJusqua;
        public bool Etourdi => Time.time < etourdiJusqua;
        public bool Colle => Time.time < colleJusqua;
        public bool Intouchable => Protege || Invisible;
        public bool Entrave => Etourdi || Colle;

        Coureur coureur;
        Capacite capacite;
        Gelee gelee;

        void Awake()
        {
            coureur = GetComponent<Coureur>();
            capacite = GetComponent<Capacite>();
            gelee = GetComponent<Gelee>();
        }

        public void Proteger(float duree) => protegeJusqua = Mathf.Max(protegeJusqua, Time.time + duree);

        public void RendreInvisible(float duree) => invisibleJusqua = Mathf.Max(invisibleJusqua, Time.time + duree);

        public void Reinitialiser()
        {
            protegeJusqua = invisibleJusqua = etourdiJusqua = colleJusqua = criJusqua = -1f;
            Update();
        }

        /// <summary>
        /// Une attaque arrive. etourdi / colle : durées (s) ; poussee : vitesse ajoutée (m/s).
        /// Renvoie false si elle n'a rien fait (protégé, invisible, déjà arrivé).
        /// </summary>
        public bool Toucher(Coureur auteur, float etourdi, Vector3 poussee, float colle = 0f, string cri = "PAF !", float vitesseGardee = 0.5f)
        {
            var tete = gelee != null ? gelee.CentreCorps + Vector3.up * 0.6f : transform.position + Vector3.up * 1.8f;
            if (Intouchable || coureur.Fini)
            {
                // ça rebondit dessus
                if (!coureur.Fini && Time.time > criJusqua)
                {
                    Onomatopees.Afficher(tete, Invisible ? "RATÉ !" : "BOING !", Color.white, Ui.Violet, 0.9f, transform, coureur, auteur);
                    if (gelee != null) gelee.Choc(poussee * 0.3f, 0.4f);
                    criJusqua = Time.time + 0.5f;
                }
                return false;
            }
            bool nouveau = !Entrave;
            etourdiJusqua = Mathf.Max(etourdiJusqua, Time.time + etourdi);
            colleJusqua = Mathf.Max(colleJusqua, Time.time + colle);
            coureur.Seabob.Bousculer(poussee, vitesseGardee);
            Update();
            if (gelee != null) gelee.Choc(poussee.sqrMagnitude > 0.01f ? poussee : Random.onUnitSphere, nouveau ? 1f : 0.35f);
            if (nouveau)
            {
                Effets.Paf(tete, colle > 0f ? Ui.Rose : Ui.Jaune);
                if (capacite != null) capacite.JouerTouche();
            }
            // l'onomatopée (pas une par image quand un jet d'eau touche en continu)
            if (Time.time > criJusqua)
            {
                if (colle > 0f) Onomatopees.Afficher(tete, cri, Ui.Rose, Color.white, 1.15f, transform, coureur, auteur);
                else Onomatopees.Afficher(tete, cri, Ui.Jaune, Onomatopees.Rouge, 1.1f, transform, coureur, auteur);
                criJusqua = Time.time + 0.35f;
            }
            return true;
        }

        void Update()
        {
            var sb = coureur.Seabob;
            sb.Etourdi = Etourdi;
            sb.Colle = Colle;
        }
    }
}
