using System;
using System.Collections;
using UnityEngine;
using UnityEngine.Networking;

namespace Plouf
{
    /// <summary>
    /// Réglages du jeu modifiés depuis la page /admin du site de gestion (web/api/reglages.php) : nombre de tours, niveau des
    /// adversaires, vitesses, bonus, capacités, message de l'écran titre… Lus au démarrage (puis au retour au titre s'ils datent
    /// de plus d'une minute), appliqués entre deux courses seulement (Course.AllerAuTitre et Course.Lancer).
    /// Sans réseau, ou tant que rien n'a été enregistré dans l'admin (version 0), le jeu garde les valeurs de ses scènes.
    /// Sur la borne, la requête passe par le proxy du serveur Anatidae, comme Statistiques.
    /// </summary>
    public static class Reglages
    {
        /// <summary>Adresse de l'API (modifiable pour tester contre un serveur local).</summary>
        public static string Adresse = "https://gestion.sae501.lbalocchi.fr/api/reglages.php";
        /// <summary>Au-delà, on abandonne et le jeu continue avec ce qu'il a.</summary>
        const float Attente = 4f;

        /// <summary>
        /// Valeurs par défaut = celles des scènes et de REGLAGES dans web/api/lib.php (même nom, même borne) : changer les deux ensemble.
        /// </summary>
        [Serializable]
        public class Valeurs
        {
            public int tours = 3;
            public float niveau_bots = 1f;
            public float vitesse_max = 22f;
            public float vitesse_turbo = 34f;
            public float acceleration = 20f;
            public float virage = 125f;
            public float adherence = 7f;
            public float duree_turbo_anneau = 1.4f;
            public float retour_perles = 8f;
            public float poussee_geyser = 30f;
            public float recharge_capacite = 15f;
            public int perles_par_ulti = 8;
            public int ultis_max = 4;
            public string message_titre = "";
            public bool qr_avis = true;
            public float distance_ombres = 35f;

            /// <summary>Mêmes limites que le serveur : une valeur folle ne doit jamais casser une course.</summary>
            public void Borner()
            {
                tours = Mathf.Clamp(tours, 1, 5);
                niveau_bots = Mathf.Clamp(niveau_bots, 0.85f, 1.1f);
                vitesse_max = Mathf.Clamp(vitesse_max, 12f, 40f);
                vitesse_turbo = Mathf.Clamp(vitesse_turbo, Mathf.Max(18f, vitesse_max), 60f);
                acceleration = Mathf.Clamp(acceleration, 5f, 60f);
                virage = Mathf.Clamp(virage, 60f, 250f);
                adherence = Mathf.Clamp(adherence, 2f, 20f);
                duree_turbo_anneau = Mathf.Clamp(duree_turbo_anneau, 0.5f, 4f);
                retour_perles = Mathf.Clamp(retour_perles, 2f, 30f);
                poussee_geyser = Mathf.Clamp(poussee_geyser, 10f, 60f);
                recharge_capacite = Mathf.Clamp(recharge_capacite, 5f, 40f);
                perles_par_ulti = Mathf.Clamp(perles_par_ulti, 2, 30);
                ultis_max = Mathf.Clamp(ultis_max, 0, 10);
                message_titre = message_titre == null ? "" : message_titre.Trim();
                if (message_titre.Length > 80) message_titre = message_titre.Substring(0, 80);
                distance_ombres = Mathf.Clamp(distance_ombres, 0f, 80f);
            }
        }

        [Serializable] class Reponse { public bool ok; public int version; public Valeurs valeurs; }

        /// <summary>Les réglages en vigueur (ceux du build tant que le serveur n'a rien donné).</summary>
        public static Valeurs V { get; private set; } = new Valeurs();
        /// <summary>Version enregistrée dans l'admin ; 0 = valeurs du build. Envoyée avec chaque partie (Statistiques).</summary>
        public static int Version { get; private set; }
        /// <summary>De nouveaux réglages viennent d'arriver.</summary>
        public static event Action Changes;

        static ChargeurReglages chargeur;
        static bool enCours;
        static float dernierEssai = float.NegativeInfinity;

        /// <summary>Demande les réglages au serveur, sauf si un essai date de moins de ageMax secondes.</summary>
        public static void Charger(float ageMax = 0f)
        {
            if (enCours || Time.unscaledTime - dernierEssai < ageMax) return;
            if (chargeur == null)
            {
                // survit aux changements de scène (un circuit = une scène) : la requête n'est pas coupée en route
                var go = new GameObject("Reglages");
                UnityEngine.Object.DontDestroyOnLoad(go);
                chargeur = go.AddComponent<ChargeurReglages>();
            }
            chargeur.StartCoroutine(Telecharger());
        }

        static IEnumerator Telecharger()
        {
            enCours = true;
            dernierEssai = Time.unscaledTime;
            // sur la borne (page servie par le serveur Anatidae), on passe par son proxy ; sinon on appelle l'API directement
            bool surLaBorne = Application.absoluteURL.StartsWith("http://localhost:3000");
            var requete = surLaBorne ? Anatidae.AnatidaeProxyWebRequest.Get(Adresse) : UnityWebRequest.Get(Adresse);
            using (requete)
            {
                var envoi = requete.SendWebRequest();
                float debut = Time.unscaledTime;
                while (!envoi.isDone && Time.unscaledTime - debut < Attente) yield return null;
                if (!envoi.isDone) requete.Abort();

                Reponse reponse = null;
                if (requete.result == UnityWebRequest.Result.Success)
                    try { reponse = JsonUtility.FromJson<Reponse>(requete.downloadHandler.text); } catch (Exception) { }
                if (reponse == null || !reponse.ok || reponse.valeurs == null)
                    Debug.LogWarning($"Réglages : pas de réponse du serveur ({requete.responseCode} {requete.error}), on garde ceux du build");
                else if (reponse.version != Version)
                {
                    reponse.valeurs.Borner();
                    V = reponse.version > 0 ? reponse.valeurs : new Valeurs();
                    Version = reponse.version;
                    Debug.Log($"Réglages : version {Version} reçue");
                    Changes?.Invoke();
                }
            }
            enCours = false;
        }

        /// <summary>Applique les réglages à la scène. À appeler hors course (titre, avant le départ).</summary>
        public static void Appliquer(Course course)
        {
            if (Version == 0) return;   // rien d'enregistré dans l'admin : les scènes gardent leurs propres valeurs
            course.nbTours = V.tours;
            PiloteIA.Niveau = V.niveau_bots;
            foreach (var c in course.coureurs)
            {
                var s = c.Seabob;
                s.vitesseMax = V.vitesse_max;
                s.vitesseTurbo = V.vitesse_turbo;
                s.acceleration = V.acceleration;
                s.virage = V.virage;
                s.adherence = V.adherence;
                var capacite = c.GetComponent<Capacite>();
                if (capacite != null)
                {
                    capacite.recharge = V.recharge_capacite;
                    capacite.perlesParUlti = V.perles_par_ulti;
                    capacite.ultiMax = V.ultis_max;
                }
            }
            foreach (var a in UnityEngine.Object.FindObjectsByType<AnneauTurbo>(FindObjectsInactive.Include, FindObjectsSortMode.None)) a.duree = V.duree_turbo_anneau;
            foreach (var p in UnityEngine.Object.FindObjectsByType<Perle>(FindObjectsInactive.Include, FindObjectsSortMode.None)) p.retour = V.retour_perles;
            foreach (var g in UnityEngine.Object.FindObjectsByType<Geyser>(FindObjectsInactive.Include, FindObjectsSortMode.None)) g.poussee = V.poussee_geyser;
            QualitySettings.shadowDistance = V.distance_ombres;
        }
    }

    /// <summary>Porte la requête des réglages (un objet invisible qui ne meurt pas au changement de scène).</summary>
    public class ChargeurReglages : MonoBehaviour { }
}
