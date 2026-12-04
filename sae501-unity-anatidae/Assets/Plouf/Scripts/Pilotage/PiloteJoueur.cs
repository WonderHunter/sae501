using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Commandes de la borne Anatidae (axes et boutons de l'Input Manager du toolkit).
    /// Stick : diriger (gauche/droite) et monter/plonger (haut/bas).
    /// B1 : accélérer · B2 : freiner / reculer · B4 : se replacer sur la piste · B5 : capacité · B6 : ulti.
    /// Clavier J1 : ZQSD (WASD), F, G, R, T, Y · J2 : flèches, pavé 1, 2, 4, 5, 6. (B3 n'est plus utilisé.)
    /// </summary>
    public class PiloteJoueur : MonoBehaviour
    {
        [Range(0, 1)] public int joueur;
        [Tooltip("Temps (s) pour passer du stick au neutre à plein braquage. On lit le stick brut : l'Input Manager du toolkit met 1 s au clavier, beaucoup trop mou")]
        public float reactivite = 0.12f;

        Seabob seabob;
        Coureur coureur;
        Capacite capacite;
        float direction, profondeur;

        string P => joueur == 0 ? "P1_" : "P2_";

        void Awake()
        {
            seabob = GetComponent<Seabob>();
            coureur = GetComponent<Coureur>();
            capacite = GetComponent<Capacite>();
        }

        void OnDisable()
        {
            if (seabob == null) return;
            seabob.Gaz = 0f;
            seabob.Direction = 0f;
            seabob.Profondeur = 0f;
            seabob.Frein = false;
        }

        void Update()
        {
            if (Anatidae.HighscoreManager.IsHighscoreInputScreenShown) return;
            direction = Lisser(direction, Input.GetAxisRaw(P + "Horizontal"));
            profondeur = Lisser(profondeur, Input.GetAxisRaw(P + "Vertical"));
            seabob.Direction = direction;
            seabob.Profondeur = profondeur;
            seabob.Gaz = Input.GetButton(P + "B1") ? 1f : 0f;
            seabob.Frein = Input.GetButton(P + "B2");
            if (Input.GetButtonDown(P + "B4")) coureur.Replacer();
            if (capacite != null)
            {
                if (Input.GetButtonDown(P + "B5")) capacite.Utiliser();
                // stick tiré vers soi au moment de l'ulti : on tire vers l'arrière (comme les carapaces)
                if (Input.GetButtonDown(P + "B6")) capacite.UtiliserUlti(Input.GetAxis(P + "Vertical"));
            }
        }

        /// <summary>Suit le stick en <see cref="reactivite"/> secondes ; on revient au neutre ou on contre-braque deux fois plus vite.</summary>
        float Lisser(float actuel, float vise)
        {
            float pas = Time.deltaTime / Mathf.Max(reactivite, 0.01f);
            if (Mathf.Abs(vise) < Mathf.Abs(actuel) || vise * actuel < 0f) pas *= 2f;
            return Mathf.MoveTowards(actuel, vise, pas);
        }
    }
}
