using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Musique de fond, avec fondu croisé à chaque changement (et fondu d'entrée au tout début).
    /// Les morceaux sont dans Resources/Audio/Musiques/ ; le lecteur survit aux changements de scène
    /// (passer d'un circuit à l'autre sur le titre ne coupe pas la musique).
    /// </summary>
    public class Musique : MonoBehaviour
    {
        public const string MorceauMenu = "menu_music", MorceauCourse = "race_music";

        public static float volume = 0.7f;
        const float DureeFondu = 2f;

        static Musique instance;
        readonly AudioSource[] pistes = new AudioSource[2];
        int active;            // la piste qui monte (ou qui joue)
        float progres = 1f;    // 0 → 1 pendant un fondu
        float debut = -1f;     // heure réelle du début du fondu (-1 : pas encore commencé)
        float departAncienne;  // volume de l'autre piste au début du fondu

        /// <summary>Joue ce morceau en boucle. Le même que celui en cours : rien ne change.</summary>
        public static void Jouer(string nom)
        {
            if (instance == null)
            {
                var go = new GameObject("Musique");
                DontDestroyOnLoad(go);
                instance = go.AddComponent<Musique>();
            }
            instance.Changer(nom);
        }

        void Awake()
        {
            for (int i = 0; i < 2; i++)
            {
                var s = pistes[i] = gameObject.AddComponent<AudioSource>();
                s.loop = true;
                s.playOnAwake = false;
                s.spatialBlend = 0f;
                s.volume = 0f;
            }
        }

        void Changer(string nom)
        {
            var actuelle = pistes[active];
            if (actuelle.clip != null && actuelle.clip.name == nom && actuelle.isPlaying) return;
            var clip = Resources.Load<AudioClip>("Audio/Musiques/" + nom);
            if (clip == null) { Debug.LogWarning("Musique introuvable : " + nom); return; }

            departAncienne = actuelle.volume;
            active = 1 - active;
            var nouvelle = pistes[active];
            nouvelle.Stop();
            nouvelle.clip = clip;
            nouvelle.volume = 0f;
            nouvelle.Play();
            progres = 0f;
            debut = -1f;
        }

        void Update()
        {
            if (progres >= 1f) { pistes[active].volume = volume; return; }
            // horloge réelle, lancée à la 1re image après le changement : le chargement d'une scène ne mange pas le fondu,
            // et il dure 2 s même quand le jeu rame (la borne)
            if (debut < 0f) debut = Time.realtimeSinceStartup;
            progres = Mathf.Clamp01((Time.realtimeSinceStartup - debut) / DureeFondu);
            // fondu à puissance constante : le volume perçu ne creuse pas au milieu
            float a = progres * Mathf.PI * 0.5f;
            pistes[active].volume = volume * Mathf.Sin(a);
            var ancienne = pistes[1 - active];
            ancienne.volume = departAncienne * Mathf.Cos(a);
            if (progres >= 1f) ancienne.Stop();
        }
    }
}
