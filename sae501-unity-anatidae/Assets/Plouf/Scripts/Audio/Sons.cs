using System.Collections.Generic;
using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Bruitages ponctuels. Chaque son est un fichier de Resources/Audio/Sons/ (wav, ogg ou mp3) appelé par son nom :
    /// pour en changer, on remplace le fichier en gardant le nom. Un fichier absent ne fait rien (le jeu ne plante pas).
    /// Noms utilisés : voir la liste <see cref="Noms"/>.
    /// </summary>
    public class Sons : MonoBehaviour
    {
        public static readonly string[] Noms =
        {
            "turbo", "perle", "capacite", "ulti", "choc", "plouf", "repechage",
            "decompte", "depart", "arrivee", "menu_deplacer", "menu_valider", "menu_retour",
        };

        public static float volume = 1f;   // les fichiers sont tous mis au même niveau (≈ -13 dB) : régler ici, pas son par son
        const int Voix = 8;   // sons en même temps au plus (au-delà, on reprend la plus ancienne)

        static Sons instance;
        static readonly Dictionary<string, AudioClip> clips = new Dictionary<string, AudioClip>();
        readonly AudioSource[] sources = new AudioSource[Voix];
        int suivante;

        /// <summary>Joue un son une fois. hauteur : variation de ton au hasard (±), pour que deux sons pareils ne sonnent pas pareil.</summary>
        public static void Jouer(string nom, float force = 1f, float hauteur = 0.06f)
        {
            if (!clips.TryGetValue(nom, out var clip) || clip == null)
            {
                // un absent n'est pas retenu : un fichier ajouté en cours de route est trouvé au coup suivant
                clip = Resources.Load<AudioClip>("Audio/Sons/" + nom);
                if (clip == null) return;
                clips[nom] = clip;
            }
            if (instance == null)
            {
                var go = new GameObject("Sons");
                DontDestroyOnLoad(go);
                instance = go.AddComponent<Sons>();
            }
            var s = instance.sources[instance.suivante];
            instance.suivante = (instance.suivante + 1) % Voix;
            s.pitch = 1f + Random.Range(-hauteur, hauteur);
            s.PlayOneShot(clip, volume * force);
        }

        /// <summary>Seulement si c'est un joueur (les IA ne font pas de bruit, sinon c'est la cacophonie).</summary>
        public static void Joueur(Coureur c, string nom, float force = 1f)
        {
            if (c != null && c.EstJoueur) Jouer(nom, force);
        }

        void Awake()
        {
            for (int i = 0; i < Voix; i++)
            {
                var s = sources[i] = gameObject.AddComponent<AudioSource>();
                s.playOnAwake = false;
                s.spatialBlend = 0f;
            }
        }
    }
}
