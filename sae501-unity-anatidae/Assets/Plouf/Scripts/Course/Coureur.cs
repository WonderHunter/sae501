using UnityEngine;

namespace Plouf
{
    /// <summary>Un participant : où il en est sur le tour, ses tours, ses perles, son rang. Le replace s'il se perd.</summary>
    [RequireComponent(typeof(Seabob))]
    public class Coureur : MonoBehaviour
    {
        public string nom = "Poisson-globe";
        public Color couleur = Color.yellow;

        public Seabob Seabob { get; private set; }
        public float S { get; private set; }            // avancement sur le tour (m)
        public int Tour { get; private set; }           // 0 avant la ligne, 1..N en course, N+1 arrivé
        public bool Fini { get; private set; }
        public float TempsArrivee { get; private set; }
        public int Perles { get; set; }
        public int Rang { get; set; }
        public int Joueur { get; set; } = -1;           // -1 : adversaire, 0 : J1, 1 : J2
        public bool HorsPiste { get; private set; }
        public bool MauvaisSens { get; private set; }
        public float FacteurPilote { get; set; } = 1f;

        public bool EstJoueur => Joueur >= 0;
        public bool EnRepechage => repechage != null && repechage.EnCours;
        public float Distance => (Tour - 1) * Piste.Instance.Longueur + S;

        bool miParcours;
        float sSur;               // dernier avancement où l'on était bien sur la piste
        float tempsCoince;
        float tempsMauvaisSens;
        float meilleureDistance;  // le plus loin atteint (pour voir si l'on avance encore)
        float tempsSansProgres;
        Repechage repechage;

        void Awake()
        {
            Seabob = GetComponent<Seabob>();
            repechage = GetComponent<Repechage>();
            if (repechage == null) repechage = gameObject.AddComponent<Repechage>();
        }

        /// <summary>Place le coureur sur la grille de départ.</summary>
        public void Preparer(float s, float decalage)
        {
            var piste = Piste.Instance;
            S = piste.Boucler(s);
            sSur = S;
            Tour = 0;
            Fini = false;
            Perles = 0;
            miParcours = false;
            repechage.Annuler();
            Seabob.Placer(PositionSure(S, decalage), piste.TangentePlate(S));
            OublierProgres();
        }

        void OublierProgres()
        {
            meilleureDistance = Distance;
            tempsSansProgres = 0f;
        }

        /// <summary>Sur la piste, dans l'eau (la hauteur de l'eau dépend de l'endroit : égouts, cuvette, tuyaux pleins).</summary>
        Vector3 PositionSure(float s, float decalage)
        {
            var piste = Piste.Instance;
            var p = piste.Position(s, decalage, 1.3f);
            Seabob.NiveauEau = piste.Surface(s, p);
            Seabob.Courant = Vector3.zero;
            p.y = Mathf.Min(p.y, Seabob.NiveauEau - 0.15f);
            return p;
        }

        /// <summary>Le coureur s'est perdu (ou le joueur le demande) : l'hameçon le repêche et le repose sur la piste, un peu avant
        /// le dernier endroit où il y était bien.</summary>
        public void Replacer()
        {
            if (EnRepechage) return;
            var piste = Piste.Instance;
            // place libre (équipe) : l'hameçon ne repose pas un coureur dans un autre
            float s = PlaceLibre(sSur - 3f);
            var arrivee = PositionSure(s, 0f);
            tempsCoince = 0f;
#if UNITY_EDITOR
            // pour les tests : on voit où les coureurs se coincent
            Debug.Log($"Plouf : {nom} repêché à s = {S:0} m, reposé à s = {s:0} m (tour {Tour})");
#endif
            repechage.Lancer(arrivee, piste.TangentePlate(s), () => Poser(s));
        }

        /// <summary>Lâché par l'hameçon à l'avancement s.</summary>
        void Poser(float s)
        {
            var piste = Piste.Instance;
            // perdu juste après la ligne et reposé juste avant : on la repasse à l'envers (comme en reculant)
            float L = piste.Longueur;
            if (S < 40f && s > L - 40f && Tour > 0)
            {
                Tour--;
                miParcours = true;
            }
            Seabob.Placer(PositionSure(s, 0f), piste.TangentePlate(s));
            S = s;
            sSur = s;
            tempsCoince = 0f;
            tempsMauvaisSens = 0f;
            OublierProgres();
        }

        /// <summary>
        /// Premier endroit libre sur l'axe de la piste, en reculant de 4 m à chaque fois : deux coureurs replacés
        /// au même endroit apparaissaient l'un dans l'autre et s'éjectaient. On reste sur l'axe (sûr dans les tuyaux).
        /// </summary>
        float PlaceLibre(float s)
        {
            var piste = Piste.Instance;
            var course = Course.Instance;
            for (int i = 0; i < 4; i++)
            {
                float essai = piste.Boucler(s - 4f * i);
                var p = piste.Position(essai, 0f, 1.3f);
                bool libre = true;
                if (course != null && course.coureurs != null)
                    foreach (var autre in course.coureurs)
                        if (autre != null && autre != this && (autre.transform.position - p).sqrMagnitude < 2.5f * 2.5f) { libre = false; break; }
                if (libre) return essai;
            }
            return piste.Boucler(s);
        }

        void FixedUpdate()
        {
            var piste = Piste.Instance;
            if (piste == null) return;
            if (EnRepechage)
            {
                HorsPiste = false;
                MauvaisSens = false;
                return;
            }
            float L = piste.Longueur;
            float avant = S;
            S = piste.Projeter(transform.position, S);

            // passage de la ligne (dans un sens ou dans l'autre)
            if (avant > L - 40f && S < 40f)
            {
                if (miParcours || Tour == 0)
                {
                    Tour++;
                    miParcours = false;
                    var course = Course.Instance;
                    if (course != null) course.LigneFranchie(this);
                }
            }
            else if (avant < 40f && S > L - 40f && Tour > 0)
            {
                Tour--;
                miParcours = true;
            }
            if (S > L * 0.4f && S < L * 0.6f) miParcours = true;

            // l'eau et le courant de l'endroit (égouts, tuyau, cuvette, chasse d'eau)
            Seabob.NiveauEau = piste.Surface(S, transform.position);
            float courant = piste.Courant(S);
            Seabob.Courant = courant != 0f ? piste.Tangente(S) * courant : Vector3.zero;

            float ecart = piste.EcartHorizontal(transform.position, S);
            HorsPiste = ecart > piste.Largeur / 2f + 5f;
            if (ecart < piste.Largeur / 2f) sSur = S;
            Seabob.FacteurVitesse = FacteurPilote * (HorsPiste ? 0.65f : 1f);

            // mauvais sens
            float allure = Vector3.Dot(Seabob.Corps.linearVelocity, piste.Tangente(S));
            tempsMauvaisSens = allure < -4f ? tempsMauvaisSens + Time.fixedDeltaTime : 0f;
            MauvaisSens = tempsMauvaisSens > 1.2f;

            // perdu ou coincé : on le replace
            bool coince = !Seabob.Bloque && !Seabob.Entrave && Seabob.Gaz > 0.5f && Seabob.Corps.linearVelocity.magnitude < 1.5f;
            tempsCoince = coince ? tempsCoince + Time.fixedDeltaTime : 0f;
            // coincé en tremblotant contre le décor : la vitesse remonte par à-coups, mais on n'avance plus sur la piste
            float distance = Distance;
            if (distance > meilleureDistance + 2f || distance < meilleureDistance - 100f)
            {
                meilleureDistance = distance;
                tempsSansProgres = 0f;
            }
            else if (!Seabob.Bloque && !Seabob.Entrave && Seabob.Gaz > 0.5f)
            {
                tempsSansProgres += Time.fixedDeltaTime;
            }
            // passé sous le décor (par un trou) : on le repêche tout de suite
            bool dessous = transform.position.y < piste.Plancher(S) - 4f;
            if (dessous || ecart > 45f || transform.position.y < -70f || tempsCoince > (EstJoueur ? 4f : 2.5f) ||
                tempsSansProgres > (EstJoueur ? 7f : 4f)) Replacer();
            if (!EstJoueur && MauvaisSens && tempsMauvaisSens > 3f) Replacer();
        }

        public void Arriver(float temps)
        {
            Fini = true;
            TempsArrivee = temps;
        }
    }
}
