using System.Collections.Generic;
using System.Diagnostics;
using System.Text;
using UnityEngine;
using UnityEngine.LowLevel;
using UnityEngine.SceneManagement;
using Debug = UnityEngine.Debug;

namespace Plouf
{
    /// <summary>
    /// Mesure des performances (borne, navigateur).
    /// - Compteur à l'écran : F3, ou B3 du joueur 1 maintenu 1,5 s (B3 ne sert pas en course) : images/s, temps du
    ///   processeur, résolution, puce graphique, qualité. « ?perf=1 » dans l'adresse de la page : affiché d'office.
    /// - Commandes envoyées par la page : ploufInstance.SendMessage("Perf", "Regler", "post=0;decor=1;etat")
    ///   (couper un à un ce qui se dessine, « borne=0/1 », « profil=1 » puis « etat » : temps de chaque étape de la
    ///   boucle de Unity, mesuré dans le jeu même, sans build de développement). « etat » écrit dans la console.
    /// </summary>
    public class Perf : MonoBehaviour
    {
        public static Perf Instance { get; private set; }
        bool afficher;
        float moyenne = 1f / 60f, maintien;
        readonly Dictionary<string, bool> coupe = new Dictionary<string, bool>();
        GUIStyle style;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Creer()
        {
            if (Instance != null) return;
            var go = new GameObject("Perf");
            DontDestroyOnLoad(go);
            Instance = go.AddComponent<Perf>();
            Instance.afficher = (Application.absoluteURL ?? "").Contains("perf=1");
            SceneManager.sceneLoaded += (s, m) => Instance.Appliquer();
        }

        void Update()
        {
            moyenne = Mathf.Lerp(moyenne, Time.unscaledDeltaTime, 0.05f);
            if (Input.GetKeyDown(KeyCode.F3)) afficher = !afficher;
            if (Input.GetButton("P1_B3"))
            {
                maintien += Time.unscaledDeltaTime;
                if (maintien >= 1.5f && maintien - Time.unscaledDeltaTime < 1.5f) afficher = !afficher;
            }
            else maintien = 0f;
        }

        void OnGUI()
        {
            if (!afficher) return;
            if (style == null) style = new GUIStyle(GUI.skin.label) { fontSize = Mathf.Max(14, Screen.height / 45), richText = false };
            string texte = $"{1f / moyenne:0} images/s  ({moyenne * 1000f:0.0} ms)  {Screen.width}x{Screen.height}  "
                         + $"qualité {(Qualite.Borne ? "borne" : "haute")}\n{SystemInfo.graphicsDeviceName} | {SystemInfo.graphicsDeviceVersion}";
            var r = new Rect(Screen.width * 0.25f, 8, Screen.width * 0.5f, style.fontSize * 3);
            style.normal.textColor = Color.black;
            GUI.Label(new Rect(r.x + 2, r.y + 2, r.width, r.height), texte, style);
            style.normal.textColor = Color.yellow;
            GUI.Label(r, texte, style);
        }

        /// <summary>Commandes séparées par des « ; » : cle=0 (coupé) ou cle=1 (remis), ou un mot seul.</summary>
        public void Regler(string commandes)
        {
            foreach (var brut in commandes.Split(';'))
            {
                var c = brut.Trim();
                if (c.Length == 0) continue;
                var morceaux = c.Split('=');
                string cle = morceaux[0].Trim(), val = morceaux.Length > 1 ? morceaux[1].Trim() : "";
                switch (cle)
                {
                    case "etat": Debug.Log("PERF " + Etat()); break;
                    case "fps": afficher = val != "0"; break;
                    case "borne": Qualite.Regler(val != "0"); break;
                    case "hdr": foreach (var cam in Camera.allCameras) cam.allowHDR = val != "0"; break;
                    case "profil": if (val != "0") Profil.Installer(); else Profil.Retirer(); break;
                    case "zero": Profil.Zero(); break;
                    case "scene": SceneManager.LoadScene(int.Parse(val)); break;
                    case "course": Course(-1); break;
                    case "course2": Course(1); break;
                    case "pause": Time.timeScale = val == "0" ? 1f : 0f; break;
                    default:
                        if (cle.StartsWith("script:"))   // script:Gelee=0 : coupe tous les scripts de ce type
                        {
                            string type = cle.Substring(7);
                            foreach (var mb in FindObjectsByType<MonoBehaviour>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                                if (mb.GetType().Name == type) mb.enabled = val != "0";
                        }
                        else coupe[cle] = val == "0";
                        break;
                }
            }
            Appliquer();
        }

        bool Coupe(string cle) => coupe.TryGetValue(cle, out var v) && v;

        static string Categorie(Renderer r)
        {
            if (r is SkinnedMeshRenderer) return "coureurs";
            if (r is ParticleSystemRenderer) return "particules";
            var m = r.sharedMaterial;
            string s = m != null && m.shader != null ? m.shader.name : "";
            if (s == "Plouf/Decor") return "decor";
            if (s.Contains("Eau") || s.Contains("Verre") || s.Contains("Jet") || s.Contains("Remous")) return "eau";
            if (s.Contains("OmbreRonde")) return "ombres";
            if (s.Contains("Coureur") || s.Contains("CouleursSommets")) return r.GetComponentInParent<Coureur>() != null ? "coureurs" : "modeles";
            return "autres";
        }

        void Appliquer()
        {
            foreach (var r in FindObjectsByType<Renderer>(FindObjectsInactive.Exclude, FindObjectsSortMode.None))
            {
                if (r.gameObject.layer == 30) continue;   // studio des portraits
                var cat = Categorie(r);
                if (coupe.ContainsKey(cat)) r.enabled = !Coupe(cat);
            }
            if (coupe.ContainsKey("particules"))
                foreach (var p in FindObjectsByType<ParticleSystem>(FindObjectsSortMode.None))
                {
                    if (Coupe("particules")) p.Pause(true); else if (p.isPaused) p.Play(true);
                }
            if (coupe.ContainsKey("post"))
                foreach (var p in FindObjectsByType<PostRendu>(FindObjectsInactive.Include, FindObjectsSortMode.None)) p.enabled = !Coupe("post");
            if (coupe.ContainsKey("hud"))
                foreach (var c in FindObjectsByType<Canvas>(FindObjectsInactive.Exclude, FindObjectsSortMode.None)) c.enabled = !Coupe("hud");
            if (coupe.ContainsKey("rendu"))
                foreach (var cam in FindObjectsByType<Camera>(FindObjectsSortMode.None))
                    if (cam.targetTexture == null) cam.cullingMask = Coupe("rendu") ? 0 : ~0;
            if (coupe.ContainsKey("gelee"))
                foreach (var g in FindObjectsByType<Gelee>(FindObjectsInactive.Include, FindObjectsSortMode.None)) g.enabled = !Coupe("gelee");
            if (coupe.ContainsKey("animateurs"))
                foreach (var a in FindObjectsByType<Animator>(FindObjectsInactive.Include, FindObjectsSortMode.None)) a.enabled = !Coupe("animateurs");
            if (coupe.ContainsKey("physique")) Physics.simulationMode = Coupe("physique") ? SimulationMode.Script : SimulationMode.FixedUpdate;
        }

        static void Course(int j2)
        {
            Statistiques.Adresse = "http://127.0.0.1:9/";   // mesures : on n'envoie rien au site de l'équipe
            foreach (var m in FindObjectsByType<MenuManager>(FindObjectsSortMode.None)) m.enabled = false;   // pas de retour au menu de la borne
            var course = Plouf.Course.Instance;
            if (course == null) return;
            course.Demarrer(0, j2);
            foreach (var c in course.coureurs)
            {
                c.GetComponent<PiloteIA>().enabled = true;
                c.GetComponent<PiloteJoueur>().enabled = false;
            }
        }

        string Etat()
        {
            var sb = new StringBuilder();
            sb.Append($"{1f / moyenne:0.0} images/s ({moyenne * 1000f:0.0} ms), écran {Screen.width}x{Screen.height}, scène {SceneManager.GetActiveScene().name}, qualité {(Qualite.Borne ? "borne" : "haute")} | ");
            var tris = new Dictionary<string, long>();
            var nb = new Dictionary<string, int>();
            foreach (var r in FindObjectsByType<Renderer>(FindObjectsSortMode.None))
            {
                if (!r.enabled || !r.isVisible) continue;
                var cat = Categorie(r);
                long t = 0;
                if (r is MeshRenderer && r.TryGetComponent<MeshFilter>(out var f) && f.sharedMesh != null)
                    for (int i = 0; i < f.sharedMesh.subMeshCount; i++) t += f.sharedMesh.GetIndexCount(i) / 3;
                else if (r is SkinnedMeshRenderer sk && sk.sharedMesh != null)
                    for (int i = 0; i < sk.sharedMesh.subMeshCount; i++) t += sk.sharedMesh.GetIndexCount(i) / 3;
                tris[cat] = (tris.TryGetValue(cat, out var a) ? a : 0) + t;
                nb[cat] = (nb.TryGetValue(cat, out var b) ? b : 0) + 1;
            }
            foreach (var kv in nb) sb.Append($"{kv.Key} {kv.Value} visibles {tris[kv.Key]} tri ; ");
            int particules = 0;
            foreach (var p in FindObjectsByType<ParticleSystem>(FindObjectsSortMode.None)) particules += p.particleCount;
            sb.Append($"particules vivantes {particules} ; caméras :");
            foreach (var cam in Camera.allCameras)
                sb.Append($" {cam.name} ({cam.pixelWidth}x{cam.pixelHeight}{(cam.targetTexture != null ? ", texture" : "")}{(cam.allowHDR ? ", HDR" : "")})");
            if (Profil.Actif) sb.Append(" | PROFIL ").Append(Profil.Rapport());
            return sb.ToString();
        }
    }

    /// <summary>
    /// Temps passé dans chaque étape de la boucle de Unity (Update des scripts, physique, animation, rendu…), mesuré
    /// en glissant des chronomètres entre les étapes (PlayerLoop) : marche dans un build normal, sans profileur.
    /// </summary>
    public static class Profil
    {
        public static bool Actif { get; private set; }
        static PlayerLoopSystem origine;
        static readonly Stopwatch montre = Stopwatch.StartNew();
        static readonly List<string> noms = new List<string>();
        static double[] cumul;
        static long[] debut;
        static long debutBoucle;
        static int images;
        static double cumulBoucle;

        struct Marque { }

        public static void Installer()
        {
            if (Actif) return;
            origine = PlayerLoop.GetCurrentPlayerLoop();
            var boucle = origine;
            noms.Clear();
            var haut = new List<PlayerLoopSystem>();
            for (int i = 0; i < boucle.subSystemList.Length; i++)
            {
                var sys = boucle.subSystemList[i];
                var subs = new List<PlayerLoopSystem>();
                if (i == 0) subs.Add(Chrono(() => { debutBoucle = montre.ElapsedTicks; }));
                if (sys.subSystemList != null)
                    foreach (var sub in sys.subSystemList)
                    {
                        int k = noms.Count;
                        noms.Add(sys.type.Name + "." + sub.type.Name);
                        subs.Add(Chrono(() => debut[k] = montre.ElapsedTicks));
                        subs.Add(sub);
                        subs.Add(Chrono(() => cumul[k] += montre.ElapsedTicks - debut[k]));
                    }
                if (i == boucle.subSystemList.Length - 1)
                    subs.Add(Chrono(() =>
                    {
                        cumulBoucle += montre.ElapsedTicks - debutBoucle;
                        images++;
                    }));
                sys.subSystemList = subs.ToArray();
                haut.Add(sys);
            }
            boucle.subSystemList = haut.ToArray();
            cumul = new double[noms.Count];
            debut = new long[noms.Count];
            Zero();
            PlayerLoop.SetPlayerLoop(boucle);
            Actif = true;
        }

        static PlayerLoopSystem Chrono(PlayerLoopSystem.UpdateFunction f) =>
            new PlayerLoopSystem { type = typeof(Marque), updateDelegate = f };

        public static void Retirer()
        {
            if (!Actif) return;
            PlayerLoop.SetPlayerLoop(origine);
            Actif = false;
        }

        public static void Zero()
        {
            if (cumul != null) System.Array.Clear(cumul, 0, cumul.Length);
            images = 0;
            cumulBoucle = 0;
        }

        /// <summary>Les étapes qui prennent le plus de temps, en ms par image (moyenne depuis le dernier « zero »).</summary>
        public static string Rapport()
        {
            if (!Actif || images == 0) return "rien";
            double ms = 1000.0 / Stopwatch.Frequency / images;
            var ordre = new List<int>();
            for (int i = 0; i < noms.Count; i++) ordre.Add(i);
            ordre.Sort((a, b) => cumul[b].CompareTo(cumul[a]));
            var sb = new StringBuilder($"boucle {cumulBoucle * ms:0.00} ms sur {images} images : ");
            for (int j = 0; j < Mathf.Min(18, ordre.Count); j++)
            {
                double v = cumul[ordre[j]] * ms;
                if (v < 0.05) break;
                sb.Append($"{noms[ordre[j]]} {v:0.00} ; ");
            }
            return sb.ToString();
        }
    }
}
