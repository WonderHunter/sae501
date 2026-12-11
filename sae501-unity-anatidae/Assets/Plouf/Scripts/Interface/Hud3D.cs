using System;
using System.Collections.Generic;
using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// L'atlas du HUD en fausse 3D, rendu dans Blender (crea/outils/hud.py) : Resources/Hud/Hud.png + Hud.json.
    /// Lettres et chiffres blancs (teintés par Texte3D), places « rang_1 » à « rang_6 », « perle », « bulle_capacite »,
    /// « bulle_ulti », « reflet », têtes « tete_&lt;perso&gt; ». Une seule texture : tout le HUD se dessine d'un coup.
    /// </summary>
    public static class Hud3D
    {
        [Serializable] class Info { public string n; public int x, y, w, h; public float px, py, av; }
        [Serializable] class Fichier { public float cap, espace; public Info[] pieces; }

        static Dictionary<string, Sprite> sprites;
        static Dictionary<string, Info> infos;
        static float cap = 84f, espace = 45f;

        /// <summary>Hauteur des capitales dans l'atlas (pixels).</summary>
        public static float Cap { get { Charger(); return cap; } }
        /// <summary>Largeur d'une espace dans l'atlas (pixels).</summary>
        public static float Espace { get { Charger(); return espace; } }

        static void Charger()
        {
            if (sprites != null) return;
            sprites = new Dictionary<string, Sprite>();
            infos = new Dictionary<string, Info>();
            var tex = Resources.Load<Texture2D>("Hud/Hud");
            var json = Resources.Load<TextAsset>("Hud/Hud");
            if (tex == null || json == null)
            {
                Debug.LogWarning("Plouf : atlas du HUD introuvable (Resources/Hud), lancer crea/outils/hud.py");
                return;
            }
            var f = JsonUtility.FromJson<Fichier>(json.text);
            cap = f.cap;
            espace = f.espace;
            foreach (var i in f.pieces)
            {
                infos[i.n] = i;
                sprites[i.n] = Sprite.Create(tex, new Rect(i.x, i.y, i.w, i.h), new Vector2(i.px / i.w, i.py / i.h), 100f, 0, SpriteMeshType.FullRect);
            }
        }

        public static Sprite Piece(string nom)
        {
            Charger();
            return nom != null && sprites.TryGetValue(nom, out var s) ? s : null;
        }

        /// <summary>Avance d'une lettre (pixels de l'atlas), de son point de départ sur la ligne au début de la suivante.</summary>
        public static float Avance(string lettre)
        {
            Charger();
            return infos.TryGetValue(lettre, out var i) ? i.av : espace;
        }

        /// <summary>Le perso d'un coureur (globe, clown, pieuvre, crabe, blobfish, huitre), d'après sa capacité.</summary>
        public static string Perso(Coureur c)
        {
            var capacite = c != null ? c.GetComponent<Capacite>() : null;
            return capacite != null ? capacite.GetType().Name.Replace("Capacite", "").ToLowerInvariant() : null;
        }
    }
}
