using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Commandes de la borne Anatidae (axes et boutons de l'Input Manager du toolkit).
    /// Stick : diriger (gauche/droite) et monter/plonger (haut/bas).
    /// B1 : accélérer · B2 : freiner / reculer · B3 : turbo · B4 : se replacer sur la piste.
    /// Clavier J1 : ZQSD (WASD), F, G, H, R · J2 : flèches, pavé 1, 2, 3, 4.
    /// </summary>
    public class PiloteJoueur : MonoBehaviour
    {
        [Range(0, 1)] public int joueur;

        Seabob seabob;
        Coureur coureur;

        string P => joueur == 0 ? "P1_" : "P2_";

        void Awake()
        {
            seabob = GetComponent<Seabob>();
            coureur = GetComponent<Coureur>();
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
            seabob.Direction = Input.GetAxis(P + "Horizontal");
            seabob.Profondeur = Input.GetAxis(P + "Vertical");
            seabob.Gaz = Input.GetButton(P + "B1") ? 1f : 0f;
            seabob.Frein = Input.GetButton(P + "B2");
            if (Input.GetButtonDown(P + "B3")) seabob.UtiliserTurbo();
            if (Input.GetButtonDown(P + "B4")) coureur.Replacer();
        }
    }
}
