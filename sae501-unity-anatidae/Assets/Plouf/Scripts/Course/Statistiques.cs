using System;
using System.Collections;
using UnityEngine;
using UnityEngine.Networking;

namespace Plouf
{
    /// <summary>
    /// Envoie le résultat de chaque partie à l'API du site de gestion (web/api/parties.php) : circuit, joueurs, et pour
    /// chacun des 6 coureurs le perso, la place, le temps, les perles et le score. La partie part dès l'arrivée (si
    /// personne ne tape de nom, la borne revient au menu au bout de 60 s), puis le nom du highscore Anatidae la complète
    /// quand il est saisi. Sur la borne, la requête passe par le proxy du serveur Anatidae ; un échec ne gêne jamais le jeu.
    /// </summary>
    public static class Statistiques
    {
        /// <summary>Adresse de l'API (modifiable pour tester contre un serveur local).</summary>
        public static string Adresse = "https://gestion.sae501.lbalocchi.fr/api/parties.php";
        /// <summary>Même valeur que 'cle_jeu' dans la config du serveur (elle est lisible dans le build : anti-bruit, pas sécurité).</summary>
        public const string Cle = "bloub-bloub-borne";

        [Serializable] class Resultat { public string perso; public int joueur; public int place; public float temps; public int perles; public int score; }
        [Serializable] class Partie
        {
            public string cle, version, circuit, nom;
            public int tours, joueurs, nom_joueur, meilleur_score;
            public int reglages;   // version des réglages de l'admin (0 = ceux du build)
            public Resultat[] coureurs;
        }
        [Serializable] class Nom { public string cle; public int id; public string nom; public int nom_joueur; }
        [Serializable] class Reponse { public bool ok; public int id; public string message; }

        /// <summary>À lancer à l'arrivée (StartCoroutine). meilleurJoueur : 0 = J1, 1 = J2 (celui qui saisit le nom).</summary>
        public static IEnumerator Envoyer(Course course, int meilleurScore, int meilleurJoueur)
        {
            var partie = new Partie
            {
                cle = Cle,
                version = Application.version,
                circuit = Menus.CircuitAvis,
                tours = course.nbTours,
                joueurs = course.NbJoueurs,
                nom = "",
                nom_joueur = -1,
                meilleur_score = meilleurScore,
                reglages = Reglages.Version,
                coureurs = new Resultat[course.Classement.Count],
            };
            for (int i = 0; i < course.Classement.Count; i++)
            {
                var c = course.Classement[i];
                partie.coureurs[i] = new Resultat
                {
                    perso = Menus.Code(c.nom),
                    joueur = c.Joueur,                                   // -1 : piloté par l'ordinateur
                    place = i + 1,
                    temps = c.Fini ? (float)Math.Round(c.TempsArrivee, 2) : -1f,
                    perles = c.Perles,
                    score = c.EstJoueur ? Course.CalculerScore(c) : -1,
                };
            }

            int id = 0;
            yield return Poster(JsonUtility.ToJson(partie), r => id = r != null && r.ok ? r.id : 0);
            if (id == 0) yield break;

            // le nom du highscore (saisi par le meilleur joueur, juste après l'arrivée)
            float debut = Time.unscaledTime;
            while (Anatidae.HighscoreManager.IsHighscoreInputScreenShown && Time.unscaledTime - debut < 180f) yield return null;
            string saisi = Anatidae.HighscoreManager.PlayerName;
            if (string.IsNullOrEmpty(saisi) || Anatidae.HighscoreManager.IsHighscoreInputScreenShown) yield break;
            var nom = new Nom { cle = Cle, id = id, nom = saisi, nom_joueur = course.NbJoueurs > 1 ? meilleurJoueur : 0 };
            yield return Poster(JsonUtility.ToJson(nom), null);
        }

        static IEnumerator Poster(string json, Action<Reponse> fini)
        {
            // sur la borne (page servie par le serveur Anatidae), on passe par son proxy ; sinon on appelle l'API directement
            bool surLaBorne = Application.absoluteURL.StartsWith("http://localhost:3000");
            UnityWebRequest requete;
            if (surLaBorne) requete = Anatidae.AnatidaeProxyWebRequest.Post(Adresse, json, "application/json");
            else
            {
                requete = new UnityWebRequest(Adresse, "POST")
                {
                    uploadHandler = new UploadHandlerRaw(System.Text.Encoding.UTF8.GetBytes(json)) { contentType = "application/json" },
                    downloadHandler = new DownloadHandlerBuffer(),
                };
                requete.SetRequestHeader("Content-Type", "application/json");
            }
            requete.timeout = 10;
            using (requete)
            {
                yield return requete.SendWebRequest();
                Reponse reponse = null;
                try { reponse = JsonUtility.FromJson<Reponse>(requete.downloadHandler.text); } catch (Exception) { }
                if (requete.result != UnityWebRequest.Result.Success || reponse == null || !reponse.ok)
                    Debug.LogWarning($"Statistiques : envoi non abouti ({requete.responseCode} {requete.error}) {requete.downloadHandler?.text}");
                else
                    Debug.Log($"Statistiques : partie {reponse.id} envoyée");
                fini?.Invoke(reponse);
            }
        }
    }
}
