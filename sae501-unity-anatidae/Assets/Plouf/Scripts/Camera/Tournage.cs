using System.Collections;
using System.IO;
using System.Reflection;
using UnityEngine;

namespace Plouf
{
    /// <summary>
    /// Outil de tournage (vidéo attract de la borne) : filme la course des IA de l'écran titre, image par image,
    /// avec des mouvements de caméra. À lancer à la main en Play, par exemple :
    ///   Tournage.Lancer(@"D:\tournage", "revele:Pieuvre:90:u40;passage:Crabe:75:f2;orbite:Poisson-globe:90:x2");
    /// Un plan = mode:coureur:images[:options]. Images = nombre d'images de la vidéo finale (30 i/s).
    /// Modes suivis par la caméra du jeu : poursuite, face, bas, drone.
    /// Modes en mouvement : revele (part collée devant le perso, recule en montant), orbite (tourne autour, de l'avant vers l'arrière),
    /// portrait (de face, un peu au-dessus), passage (posée sur la piste devant, le peloton passe), fouet (part de côté, se rabat derrière), plongee (descend du ciel).
    /// Options : x2 = ralenti x2, f2 / f3 = flou de mouvement (2 ou 3 images mélangées au montage),
    /// c40 / u40 = capacité / ulti du coureur à l'image 40.
    /// Pendant le tournage : rendu 1,5x plus grand (lissé au montage), ombres et halo poussés. Tout est remis après.
    /// </summary>
    public class Tournage : MonoBehaviour
    {
        public static bool EnCours { get; private set; }
        public static int Images { get; private set; }
        const int Largeur = 2880, Hauteur = 1620;

        public static void Lancer(string dossier, string plans)
        {
            var t = new GameObject("Tournage").AddComponent<Tournage>();
            t.StartCoroutine(t.Tourner(dossier, plans));
        }

        IEnumerator Tourner(string dossier, string plans)
        {
            EnCours = true;
            Images = 0;
            var course = Course.Instance;
            course.menus.Cacher();
            // sur l'écran titre, la caméra change de coureur toutes les 10 s : on bloque ce minuteur pendant le tournage
            var minuteur = typeof(Course).GetField("changeCamera", BindingFlags.NonPublic | BindingFlags.Instance);
            var suivi = course.cameras[0];
            var camera = suivi.Camera;
            var rt = new RenderTexture(Largeur, Hauteur, 24) { antiAliasing = 8 };
            var ancienneCible = camera.targetTexture;
            var ancienRect = camera.rect;
            camera.targetTexture = rt;
            camera.rect = new Rect(0, 0, 1, 1);
            var image = new Texture2D(Largeur, Hauteur, TextureFormat.RGB24, false);
            float d0 = suivi.distance, h0 = suivi.hauteur, r0 = suivi.regardDevant, c0 = suivi.champ, ca0 = suivi.champArret, ct0 = suivi.champTurbo;
            // la caméra du jeu efface les coureurs proches d'elle, et elle ne reconnaît pas le perso filmé comme le joueur : tout le monde reste visible
            float visible0 = suivi.visibiliteDevant;
            suivi.visibiliteDevant = 1f;

            // on triche un peu pour la vidéo : ombres plus fines et plus loin, image un peu plus pétillante
            float ombres = QualitySettings.shadowDistance, lod = QualitySettings.lodBias;
            var resolution = QualitySettings.shadowResolution;
            var aniso = QualitySettings.anisotropicFiltering;
            QualitySettings.shadowDistance = Mathf.Max(ombres, 90f);
            QualitySettings.shadowResolution = ShadowResolution.VeryHigh;
            QualitySettings.lodBias = Mathf.Max(lod, 3f);
            QualitySettings.anisotropicFiltering = AnisotropicFiltering.ForceEnable;
            var post = camera.GetComponent<PostRendu>();
            float halo = 0f, saturation = 0f, contraste = 0f;
            if (post != null)
            {
                halo = post.halo; saturation = post.saturation; contraste = post.contraste;
                post.halo = Mathf.Max(halo, 0.55f); post.saturation = Mathf.Max(saturation, 1.05f); post.contraste = Mathf.Max(contraste, 1.02f);
            }

            int numero = 0;
            foreach (var morceau in plans.Split(';'))
            {
                var p = morceau.Split(':');
                string mode = p[0];
                int nb = int.Parse(p[2]);
                int ralenti = 1, flou = 1, capaciteA = -1, ultiA = -1;
                for (int o = 3; o < p.Length; o++)
                {
                    int v = int.Parse(p[o].Substring(1));
                    switch (p[o][0]) { case 'x': ralenti = v; break; case 'f': flou = v; break; case 'c': capaciteA = v; break; case 'u': ultiA = v; break; }
                }
                Coureur cible = null;
                foreach (var c in course.coureurs) if (c.nom == p[1]) cible = c;
                if (cible == null) { Debug.LogError("Tournage : coureur inconnu " + p[1]); continue; }
                var sortie = Path.Combine(dossier, $"{++numero:00}_{mode}_{p[1]}");
                Directory.CreateDirectory(sortie);
                File.WriteAllText(Path.Combine(sortie, "flou.txt"), flou.ToString());
                Time.captureFramerate = 30 * ralenti * flou;

                suivi.distance = d0; suivi.hauteur = h0; suivi.regardDevant = r0; suivi.champ = c0; suivi.champArret = ca0; suivi.champTurbo = ct0;
                bool jeu = mode == "poursuite" || mode == "face" || mode == "bas" || mode == "drone";
                suivi.enabled = jeu;
                switch (mode)
                {
                    case "face": suivi.distance = -6.5f; suivi.hauteur = 1.3f; suivi.regardDevant = -8f; suivi.champ = suivi.champArret = suivi.champTurbo = 58f; break;
                    case "bas": suivi.distance = 4.5f; suivi.hauteur = 0.7f; suivi.regardDevant = 12f; suivi.champ = suivi.champArret = 68f; suivi.champTurbo = 80f; break;
                    case "drone": suivi.distance = 13f; suivi.hauteur = 12f; suivi.regardDevant = 6f; suivi.champ = suivi.champArret = suivi.champTurbo = 55f; break;
                }
                suivi.Suivre(cible.transform);
                var capacite = cible.GetComponent<Capacite>();
                Vector3 pointFixe = Vector3.zero;

                int total = nb * flou;
                for (int i = 0; i < total; i++)
                {
                    minuteur?.SetValue(course, 999f);
                    if (suivi.cible != cible.transform) suivi.Suivre(cible.transform, false);
                    int sortieI = i / flou;   // image de la vidéo finale
                    if (capacite != null && i % flou == 0)
                    {
                        if (sortieI == capaciteA) capacite.Utiliser();
                        if (sortieI == ultiA) { capacite.AjouterUlti(1f); capacite.UtiliserUlti(); }
                    }
                    if (!jeu)
                    {
                        if (i == 0 && mode == "passage")
                        {
                            var piste = Piste.Instance;
                            float s = piste.Boucler(cible.S + 24f);
                            pointFixe = piste.Position(s, piste.Largeur * 0.32f, 1.1f);
                        }
                        Bouger(mode, camera, cible, (float)i / Mathf.Max(1, total - 1), i == 0, pointFixe);
                    }
                    yield return new WaitForEndOfFrame();
                    RenderTexture.active = rt;
                    image.ReadPixels(new Rect(0, 0, Largeur, Hauteur), 0, 0);
                    image.Apply(false);
                    RenderTexture.active = null;
                    File.WriteAllBytes(Path.Combine(sortie, $"{i:0000}.jpg"), image.EncodeToJPG(93));
                    Images++;
                }
            }

            Time.captureFramerate = 0;
            QualitySettings.shadowDistance = ombres; QualitySettings.shadowResolution = resolution;
            QualitySettings.lodBias = lod; QualitySettings.anisotropicFiltering = aniso;
            if (post != null) { post.halo = halo; post.saturation = saturation; post.contraste = contraste; }
            suivi.distance = d0; suivi.hauteur = h0; suivi.regardDevant = r0; suivi.champ = c0; suivi.champArret = ca0; suivi.champTurbo = ct0;
            suivi.enabled = true;
            suivi.visibiliteDevant = visible0;
            camera.targetTexture = ancienneCible;
            camera.rect = ancienRect;
            rt.Release();
            EnCours = false;
            Debug.Log($"Tournage : {Images} images dans {dossier}");
            Destroy(gameObject);
        }

        static float Doux(float u) => u * u * (3f - 2f * u);

        /// <summary>Caméra en mouvement autour du coureur ; u va de 0 à 1 sur la durée du plan.</summary>
        static void Bouger(string mode, Camera camera, Coureur cible, float u, bool immediat, Vector3 pointFixe)
        {
            var seabob = cible.GetComponent<Seabob>();
            float lacet = seabob != null ? seabob.Lacet : cible.transform.eulerAngles.y;
            var cap = Quaternion.Euler(0f, lacet, 0f);
            var c = cible.transform.position;
            float e = Doux(u);
            Vector3 voulu, regard;
            float champ;
            // angle 0 = devant le coureur, 180 = derrière
            Vector3 Autour(float angle, float distance, float hauteur) =>
                c + cap * (Quaternion.Euler(0f, angle, 0f) * Vector3.forward) * distance + Vector3.up * hauteur;
            switch (mode)
            {
                case "revele":
                    // part de 4,6 m : plus près, le perso remplit l'image
                    voulu = Autour(Mathf.Lerp(-12f, 22f, e), Mathf.Lerp(4.6f, 9f, e), Mathf.Lerp(1f, 2.4f, e));
                    regard = c + Vector3.up * Mathf.Lerp(1f, 0.7f, e);
                    champ = 50f;
                    break;
                case "portrait":   // de face, un peu au-dessus (les tentacules de la pieuvre cachent ses yeux vus d'en bas), glisse de côté
                    voulu = Autour(Mathf.Lerp(-18f, 18f, e), Mathf.Lerp(6f, 5.2f, e), 2f);
                    regard = c + Vector3.up * 1f;
                    champ = 40f;
                    break;
                case "orbite":
                    voulu = Autour(Mathf.Lerp(35f, 215f, e), 6f, 1.4f);
                    regard = c + Vector3.up * 0.8f;
                    champ = 52f;
                    break;
                case "passage":
                    voulu = pointFixe;
                    regard = c + Vector3.up * 0.6f;
                    champ = 46f;
                    break;
                case "fouet":
                    float f = 1f - Mathf.Pow(1f - Mathf.Clamp01(u * 3.5f), 3f);
                    voulu = Autour(Mathf.Lerp(95f, 180f, f), Mathf.Lerp(4.5f, 7f, f), Mathf.Lerp(1.2f, 2.4f, f));
                    regard = c + cap * Vector3.forward * Mathf.Lerp(0f, 6f, f) + Vector3.up * 1.1f;
                    champ = Mathf.Lerp(50f, 64f, f);
                    break;
                default: // plongee
                    voulu = Autour(180f, Mathf.Lerp(2f, 7f, e), Mathf.Lerp(17f, 2.4f, e));
                    regard = c + cap * Vector3.forward * Mathf.Lerp(0f, 6f, e) + Vector3.up;
                    champ = 60f;
                    break;
            }
            // pas à travers les parois (même règle que la caméra du jeu), sauf pour la caméra posée
            if (mode != "passage")
            {
                var depuis = c + Vector3.up * 1.2f;
                var trajet = voulu - depuis;
                if (Physics.SphereCast(depuis, 0.45f, trajet.normalized, out var touche, trajet.magnitude, 1, QueryTriggerInteraction.Ignore))
                    voulu = depuis + trajet.normalized * Mathf.Max(0.3f, touche.distance - 0.05f);
            }
            var t = camera.transform;
            float k = immediat || mode == "passage" ? 1f : 0.35f;
            t.position = Vector3.Lerp(t.position, voulu, k);
            var rotation = Quaternion.LookRotation(regard - t.position);
            t.rotation = immediat ? rotation : Quaternion.Slerp(t.rotation, rotation, 0.5f);
            camera.fieldOfView = champ;
        }
    }
}
