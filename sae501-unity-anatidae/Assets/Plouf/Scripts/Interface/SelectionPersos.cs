using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Plouf
{
    /// <summary>
    /// Écran de sélection des persos, entre l'écran titre et la course.
    /// 6 cartes avec un portrait de chaque perso sur son seabob, et pour chaque joueur un grand aperçu 3D animé
    /// (il tourne, rebondit quand on change, fait son ulti quand on valide) avec sa capacité et son ulti.
    /// Stick : choisir · B1 ou START : valider · B2 : annuler / revenir au titre · START J2 : le 2e joueur rejoint.
    /// Les aperçus sont filmés dans un « studio » loin au-dessus du niveau (couche 30), rendus dans des textures.
    /// </summary>
    public class SelectionPersos : MonoBehaviour
    {
        const int Couche = 30;
        const int Colonnes = 3;
        static readonly Vector3 Studio = new Vector3(0f, 600f, 0f);
        static readonly string[] P = { "P1_", "P2_" };
        static readonly Color[] CouleurJoueur = { Ui.Jaune, Ui.Cyan };

        public bool Ouvert { get; private set; }

        Course course;
        Canvas canevas;
        RectTransform racine, ecran;
        Carte[] cartes;
        RenderTexture[] portraits;
        RawImage[] imagesPortraits;
        readonly Joueur[] joueurs = { new Joueur(), new Joueur() };
        int nbTextesBas;
        // place prise par chaque perso (centre dans le repère du support, rayon), mesurée une fois sur ses animations
        readonly Dictionary<(int, bool), (Vector3 centre, float rayon)> encombrements = new Dictionary<(int, bool), (Vector3, float)>();
        float ouvertA, toutPretA = -1f;
        // à deux : les blocs « TON ÉCRAN » sur leur propre canevas, pour rester affichés et fondre sur la course
        const float AttenteDeux = 2.8f, Fondu = 0.8f;
        Canvas canevasMoities;
        RectTransform ecranMoities;
        CanvasGroup groupeMoities;
        float fermeA = -1f;

        class Carte
        {
            public RectTransform rt;
            public Image[] cadres = new Image[2];
            public RectTransform[] badges = new RectTransform[2];
            public TMP_Text pris;
            public float secoue;
            public bool survolee;   // passée devant les autres cartes quand un joueur la choisit
        }

        class Joueur
        {
            public bool present, valide;
            public int choix, montre = -1;
            public float axeH, axeV, pop;
            public RectTransform panneau, tampon, moitie;
            public CanvasGroup groupeMoitie;
            public RawImage image;
            public RenderTexture rt;
            public Camera camera;
            public Transform plateau, support;
            public Animator animateur;
            public Gelee gelee;
            public TMP_Text nom, capa, ulti, invite;
        }

        public static SelectionPersos Creer(Course course)
        {
            var s = new GameObject("Sélection des persos").AddComponent<SelectionPersos>();
            s.course = course;
            return s;
        }

        // -----------------------------------------------------------------
        public void Ouvrir(int choixJ1, int choixJ2)
        {
            Construire();
            Ouvert = true;
            ouvertA = Time.time;
            toutPretA = -1f;
            racine.gameObject.SetActive(true);
            fermeA = -1f;
            groupeMoities.alpha = 1f;
            canevasMoities.gameObject.SetActive(true);
            foreach (var J in joueurs) J.moitie.gameObject.SetActive(false);
            joueurs[0].present = true;
            joueurs[1].present = choixJ2 >= 0;
            joueurs[0].choix = Mathf.Clamp(choixJ1, 0, cartes.Length - 1);
            joueurs[1].choix = choixJ2 >= 0 ? choixJ2 : (joueurs[0].choix + 1) % cartes.Length;
            for (int j = 0; j < 2; j++)
            {
                var J = joueurs[j];
                J.valide = false;
                J.montre = -1;
                J.axeH = Input.GetAxisRaw(P[j] + "Horizontal");
                J.axeV = Input.GetAxisRaw(P[j] + "Vertical");
                J.camera.enabled = J.present;
            }
            // les caméras de course ne doivent pas voir le studio
            foreach (var c in course.cameras)
                if (c != null) c.Camera.cullingMask &= ~(1 << Couche);
        }

        public void Fermer()
        {
            if (!Ouvert) return;
            Ouvert = false;
            racine.gameObject.SetActive(false);
            // départ à deux : les blocs restent et fondent sur l'écran partagé (même disposition), sinon on les cache
            fermeA = joueurs[1].present && toutPretA >= 0f ? Time.time : -1f;
            if (fermeA < 0f) canevasMoities.gameObject.SetActive(false);
            foreach (var J in joueurs)
            {
                J.camera.enabled = false;   // la texture de l'aperçu garde sa dernière image pendant le fondu
                if (J.support != null) Destroy(J.support.gameObject);
                J.support = null;
                J.montre = -1;
            }
        }

        // -----------------------------------------------------------------
        // Construction (une seule fois, à la première ouverture)
        // -----------------------------------------------------------------
        void Construire()
        {
            if (canevas != null) return;
            canevas = Ui.Canevas("Sélection des persos", transform, 6);
            // le fond couvre tout l'écran ; le contenu (prévu pour 1920x1080) est mis à l'échelle pour tenir dedans
            racine = Ui.Rect("Racine", canevas.transform, Vector2.zero, Vector2.zero, Vector2.zero);
            racine.anchorMin = Vector2.zero;
            racine.anchorMax = Vector2.one;
            racine.sizeDelta = Vector2.zero;
            var fond = racine.gameObject.AddComponent<Image>();
            fond.color = Ui.Alpha(Ui.Indigo, 0.9f);
            fond.raycastTarget = false;
            ecran = Ui.Rect("Ecran", racine, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1920, 1080));
            Ui.Texte(ecran, "CHOISIS TON PERSO !", 96, Ui.Jaune, new Vector2(0.5f, 1f), new Vector2(0, -24), new Vector2(1500, 120), contour: 0.3f);

            var coureurs = course.coureurs;
            portraits = new RenderTexture[coureurs.Length];
            for (int i = 0; i < coureurs.Length; i++)
                portraits[i] = new RenderTexture(256, 256, 24, RenderTextureFormat.ARGB32) { name = "Portrait " + coureurs[i].nom };   // sans anticrénelage : la photo à la main ne le résout pas
            for (int j = 0; j < 2; j++) Studio_(j);
            StartCoroutine(Photographier());

            // les cartes : 3 colonnes, au milieu
            cartes = new Carte[coureurs.Length];
            imagesPortraits = new RawImage[coureurs.Length];
            for (int i = 0; i < coureurs.Length; i++)
            {
                var c = coureurs[i];
                var k = new Carte();
                int col = i % Colonnes, rang = i / Colonnes;
                k.rt = Ui.Rect("Carte " + c.nom, ecran, new Vector2(0.5f, 0.5f), new Vector2((col - 1) * 235f, 175f - rang * 290f), new Vector2(225, 270));
                k.rt.pivot = new Vector2(0.5f, 0.5f);
                for (int j = 1; j >= 0; j--)
                {
                    k.cadres[j] = Ui.Panneau(k.rt, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(225 + 22 + j * 22, 270 + 22 + j * 22), CouleurJoueur[j]);
                    k.cadres[j].rectTransform.pivot = new Vector2(0.5f, 0.5f);
                    k.cadres[j].rectTransform.anchoredPosition = Vector2.zero;
                }
                var carte = Ui.Panneau(k.rt, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(225, 270), Ui.Alpha(Color.Lerp(c.couleur, Ui.Indigo, 0.35f), 1f));
                carte.rectTransform.pivot = new Vector2(0.5f, 0.5f);
                carte.rectTransform.anchoredPosition = Vector2.zero;
                var portrait = Ui.Rect("Portrait", k.rt, new Vector2(0.5f, 0.5f), new Vector2(0, 22), new Vector2(205, 205)).gameObject.AddComponent<RawImage>();
                portrait.rectTransform.pivot = new Vector2(0.5f, 0.5f);
                portrait.texture = portraits[i];
                portrait.raycastTarget = false;
                imagesPortraits[i] = portrait;
                var nom = Ui.Texte(k.rt, c.nom.ToUpper(), 30, Color.white, new Vector2(0.5f, 0f), new Vector2(0, 6), new Vector2(205, 44));
                nom.enableAutoSizing = true;
                nom.fontSizeMin = 16f;
                nom.fontSizeMax = 30f;
                for (int j = 0; j < 2; j++)
                {
                    var badge = Ui.Panneau(k.rt, new Vector2(j == 0 ? 0f : 1f, 1f), new Vector2(j == 0 ? -14 : 14, 14), new Vector2(76, 44), CouleurJoueur[j]);
                    badge.rectTransform.pivot = new Vector2(0.5f, 0.5f);
                    Ui.Texte(badge.transform, j == 0 ? "J1" : "J2", 28, Ui.Indigo, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(76, 44), contour: 0f);
                    k.badges[j] = badge.rectTransform;
                }
                k.pris = Ui.Texte(k.rt, "PRIS !", 48, Ui.Rose, new Vector2(0.5f, 0.5f), new Vector2(0, 30), new Vector2(220, 70), contour: 0.3f);
                k.pris.rectTransform.localRotation = Quaternion.Euler(0, 0, 14);
                cartes[i] = k;
            }

            // un panneau par joueur : aperçu 3D, nom, capacité, ulti. Assez étroit pour que la carte choisie (agrandie, avec
            // son badge) ne passe pas dessous, et assez court pour laisser la place à l'aide des commandes en bas ;
            // dessiné avant les cartes (derrière elles), au cas où.
            for (int j = 0; j < 2; j++)
            {
                var J = joueurs[j];
                float x = j == 0 ? -695f : 695f;
                var panneau = Ui.Panneau(ecran, new Vector2(0.5f, 0.5f), new Vector2(x, -22), new Vector2(510, 800), Ui.Alpha(Ui.Indigo, 0.85f));
                panneau.rectTransform.pivot = new Vector2(0.5f, 0.5f);
                panneau.rectTransform.anchoredPosition = new Vector2(x, -22);
                panneau.rectTransform.SetSiblingIndex(1);
                var bord = panneau.gameObject.AddComponent<Outline>();
                bord.effectColor = CouleurJoueur[j];
                bord.effectDistance = new Vector2(4, -4);
                J.panneau = panneau.rectTransform;
                var p = J.panneau;
                Ui.Texte(p, j == 0 ? "JOUEUR 1" : "JOUEUR 2", 40, CouleurJoueur[j], new Vector2(0.5f, 1f), new Vector2(0, -14), new Vector2(490, 56));
                J.image = Ui.Rect("Aperçu", p, new Vector2(0.5f, 1f), new Vector2(0, -58), new Vector2(384, 384)).gameObject.AddComponent<RawImage>();
                J.image.texture = J.rt;
                J.image.raycastTarget = false;
                J.nom = Ui.Texte(p, "", 58, Color.white, new Vector2(0.5f, 1f), new Vector2(0, -440), new Vector2(490, 72), contour: 0.3f);
                J.nom.enableAutoSizing = true;
                J.nom.fontSizeMin = 32f;
                J.nom.fontSizeMax = 58f;
                // capacité et ulti : la taille du texte s'adapte pour rester dans le panneau (certains textes font 4 lignes)
                J.capa = Ui.Texte(p, "", 28, Color.white, new Vector2(0.5f, 1f), new Vector2(0, -514), new Vector2(470, 122), TextAlignmentOptions.TopLeft, 0f);
                J.ulti = Ui.Texte(p, "", 28, Color.white, new Vector2(0.5f, 1f), new Vector2(0, -642), new Vector2(470, 148), TextAlignmentOptions.TopLeft, 0f);
                foreach (var t in new[] { J.capa, J.ulti })
                {
                    t.textWrappingMode = TextWrappingModes.Normal;
                    t.fontStyle = FontStyles.Normal;
                    t.enableAutoSizing = true;
                    t.fontSizeMin = 18f;
                    t.fontSizeMax = 28f;
                    t.overflowMode = TextOverflowModes.Truncate;
                }
                var tampon = Ui.Texte(p, "PRÊT !", 120, Ui.Jaune, new Vector2(0.5f, 1f), new Vector2(0, -220), new Vector2(490, 160), contour: 0.35f);
                J.tampon = tampon.rectTransform;
                J.tampon.localRotation = Quaternion.Euler(0, 0, -12);
                J.invite = Ui.Texte(p, j == 0 ? "" : "Appuie sur START\npour jouer à deux !", 46, Ui.Cyan, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(490, 200), contour: 0.3f);
            }

            nbTextesBas = 2;   // les deux lignes d'aide ci-dessous restent les derniers enfants de l'écran
            Ui.Texte(ecran, "Stick : choisir   ·   B5 / B6 : essayer   ·   B1 ou START : valider   ·   B2 : retour   ·   START J2 : jouer à deux",
                30, Ui.CyanClair, new Vector2(0.5f, 0f), new Vector2(0, 52), new Vector2(1800, 50), contour: 0f);
            Ui.Texte(ecran, "Clavier   J1 : ZQSD, F ou X valider, G retour   ·   J2 : flèches, pavé 1 ou 0 valider, pavé 2 retour",
                24, Ui.Alpha(Color.white, 0.7f), new Vector2(0.5f, 0f), new Vector2(0, 16), new Vector2(1800, 40), contour: 0f);

            // à deux, quand tout le monde est prêt : chaque panneau grandit jusqu'à la moitié d'écran du joueur en course
            // (J1 en haut, J2 en bas, comme dans Course.Ecrans), pour savoir où regarder avant le départ
            canevasMoities = Ui.Canevas("Écrans des joueurs", transform, 7);
            groupeMoities = canevasMoities.gameObject.AddComponent<CanvasGroup>();
            groupeMoities.blocksRaycasts = false;
            ecranMoities = Ui.Rect("Ecran", canevasMoities.transform, new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1920, 1080));
            for (int j = 0; j < 2; j++)
            {
                var m = Ui.Panneau(ecranMoities,new Vector2(0.5f, 0.5f), Vector2.zero, new Vector2(1920, 540), Ui.Alpha(Ui.Indigo, 0.95f));
                var bord = m.gameObject.AddComponent<Outline>();
                bord.effectColor = CouleurJoueur[j];
                bord.effectDistance = new Vector2(10, -10);
                var apercu = Ui.Rect("Aperçu", m.transform, new Vector2(0.5f, 0.5f), new Vector2(-380, 0), new Vector2(520, 520)).gameObject.AddComponent<RawImage>();
                apercu.texture = joueurs[j].rt;
                apercu.raycastTarget = false;
                Ui.Texte(m.transform, j == 0 ? "J1" : "J2", 220, CouleurJoueur[j], new Vector2(0.5f, 0.5f), new Vector2(330, 60), new Vector2(700, 260), contour: 0.35f);
                Ui.Texte(m.transform, j == 0 ? "TON ÉCRAN : EN HAUT" : "TON ÉCRAN : EN BAS", 56, Color.white, new Vector2(0.5f, 0.5f), new Vector2(330, -120), new Vector2(900, 80), contour: 0.3f);
                joueurs[j].moitie = m.rectTransform;
                joueurs[j].groupeMoitie = m.gameObject.AddComponent<CanvasGroup>();
                m.gameObject.SetActive(false);
            }
            canevasMoities.gameObject.SetActive(false);
            racine.gameObject.SetActive(false);
        }

        /// <summary>Studio d'un joueur : un plateau tournant et une caméra qui filme dans une texture.</summary>
        void Studio_(int j)
        {
            var J = joueurs[j];
            J.plateau = new GameObject($"Studio J{j + 1}").transform;
            J.plateau.position = Studio + Vector3.right * 60f * j;
            J.rt = new RenderTexture(512, 512, 24, RenderTextureFormat.ARGB32) { name = $"Aperçu J{j + 1}", antiAliasing = 2 };
            J.camera = Camera_("Caméra studio J" + (j + 1), J.plateau, J.rt, 8.4f, 1.0f);
            J.camera.enabled = false;
        }

        Camera Camera_(string nom, Transform plateau, RenderTexture rt, float distance, float hauteurVisee)
        {
            var go = new GameObject(nom);
            go.transform.SetParent(transform, false);
            var cam = go.AddComponent<Camera>();
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0f, 0f, 0f, 0f);
            cam.cullingMask = 1 << Couche;
            cam.fieldOfView = 28f;
            cam.nearClipPlane = 0.3f;
            cam.farClipPlane = 60f;
            cam.targetTexture = rt;   // Ambiance laisse ces caméras sans ciel ni brouillard
            var vise = plateau.position + Vector3.up * hauteurVisee;
            go.transform.position = vise + Quaternion.Euler(0f, -28f, 0f) * Vector3.forward * distance + Vector3.up * 1.6f;
            go.transform.LookAt(vise);
            return cam;
        }

        /// <summary>Copie du modèle animé d'un coureur (avec son Animator), posée sur un plateau du studio, et la caméra
        /// reculée pour qu'il tienne en entier : sur Rouler pour les portraits, sur toutes ses animations pour l'aperçu
        /// (il y fait sa capacité et son ulti). Les persos n'ont pas tous la même taille : les tentacules de la pieuvre,
        /// la pince levée du crabe… sortaient du cadre à distance fixe.</summary>
        Transform Poser(int i, Transform plateau, out Animator animateur, Camera camera, bool toutesAnimations, float marge)
        {
            var source = course.coureurs[i].GetComponent<Capacite>().animateur;
            var support = new GameObject("Support").transform;
            support.SetParent(plateau, false);
            var copie = Instantiate(source.gameObject, support, false);
            copie.transform.localPosition = source.transform.localPosition;
            copie.transform.localRotation = source.transform.localRotation;
            foreach (var t in copie.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = Couche;
            foreach (var s in copie.GetComponentsInChildren<SkinnedMeshRenderer>()) s.updateWhenOffscreen = true;
            animateur = copie.GetComponent<Animator>();
            animateur.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            var place = Encombrement(i, support, animateur, toutesAnimations);
            Viser(camera, plateau, place.centre, place.rayon * marge);
            animateur.Rebind();
            animateur.Play("Rouler", 0, Random.value);
            animateur.Update(0f);
            return support;
        }

        /// <summary>Place prise par un perso : sa forme au repos (boîte de ses maillages) et ses os pendant ses animations,
        /// avec une marge pour l'épaisseur des membres autour des os. Ne lit pas les sommets (les maillages importés ne
        /// sont pas lisibles par script). En cas de problème : l'ancien cadrage, sans casser l'écran.</summary>
        (Vector3 centre, float rayon) Encombrement(int i, Transform support, Animator animateur, bool toutesAnimations)
        {
            if (encombrements.TryGetValue((i, toutesAnimations), out var deja)) return deja;
            (Vector3, float) place;
            try
            {
                var peaux = support.GetComponentsInChildren<SkinnedMeshRenderer>();
                var points = new List<Vector3>();
                animateur.Rebind();
                animateur.Update(0f);
                foreach (var peau in peaux)
                {
                    if (peau.sharedMesh == null) continue;
                    var b = peau.sharedMesh.bounds;
                    for (int k = 0; k < 8; k++)
                    {
                        var coin = b.center + Vector3.Scale(b.extents, new Vector3((k & 1) == 0 ? -1 : 1, (k & 2) == 0 ? -1 : 1, (k & 4) == 0 ? -1 : 1));
                        points.Add(support.InverseTransformPoint(peau.transform.TransformPoint(coin)));
                    }
                }
                var clips = animateur.runtimeAnimatorController != null ? animateur.runtimeAnimatorController.animationClips : new AnimationClip[0];
                foreach (var clip in clips)
                {
                    if (clip.name == "Touche" || (!toutesAnimations && clip.name != "Rouler")) continue;
                    for (int k = 0; k <= 8; k++)
                    {
                        clip.SampleAnimation(animateur.gameObject, clip.length * k / 8f);
                        foreach (var peau in peaux)
                            foreach (var os in peau.bones)
                                if (os != null) points.Add(support.InverseTransformPoint(os.position));
                    }
                }
                if (points.Count == 0) throw new System.Exception("aucun maillage");
                var boite = new Bounds(points[0], Vector3.zero);
                foreach (var q in points) boite.Encapsulate(q);
                float rayon = 0f;
                foreach (var q in points) rayon = Mathf.Max(rayon, (q - boite.center).magnitude);
                place = (boite.center, rayon + 0.35f);   // épaisseur des membres autour des os
            }
            catch (System.Exception e)
            {
                Debug.LogWarning($"Sélection : cadrage du perso {i} pas mesuré ({e.Message}), cadrage par défaut");
                place = (Vector3.up * 1f, 2.1f);
            }
            return encombrements[(i, toutesAnimations)] = place;
        }

        /// <summary>Recule la caméra (même angle qu'avant : de trois quarts, un peu au-dessus) pour qu'une boule de ce
        /// rayon autour du centre tienne dans l'image, plateau tournant compris.</summary>
        static void Viser(Camera cam, Transform plateau, Vector3 centre, float rayon)
        {
            var vise = plateau.position + centre;
            var direction = (Quaternion.Euler(0f, -28f, 0f) * Vector3.forward * 8.4f + Vector3.up * 1.6f).normalized;
            float distance = rayon / Mathf.Sin(cam.fieldOfView * 0.5f * Mathf.Deg2Rad);
            cam.transform.position = vise + direction * distance;
            cam.transform.LookAt(vise);
            cam.farClipPlane = distance + rayon * 2f + 10f;
        }

        /// <summary>
        /// Portraits des cartes : les 6 persos posés en même temps dans le studio, filmés pendant quelques images
        /// (le temps que l'animation et la peau du modèle soient prêtes), puis rangés. Les textures gardent la photo.
        /// </summary>
        System.Collections.IEnumerator Photographier()
        {
            int n = course.coureurs.Length;
            var cameras = new Camera[n];
            var plateaux = new Transform[n];
            for (int i = 0; i < n; i++)
            {
                plateaux[i] = new GameObject("Studio photo " + i).transform;
                plateaux[i].position = Studio + new Vector3(140f + 40f * i, 0f, 0f);
                cameras[i] = Camera_("Photographe " + i, plateaux[i], portraits[i], 6.6f, 1.1f);
                Poser(i, plateaux[i], out _, cameras[i], false, 1.04f);
            }
            for (int k = 0; k < 2; k++) yield return null;
            // la photo est prise à la main : sans ça, rien ne garantit qu'une image ait été dessinée entre-temps
            for (int i = 0; i < n; i++)
            {
                cameras[i].Render();
                // copie dans une image normale : le contenu d'une texture de rendu n'est pas garanti dans le temps
                var precedente = RenderTexture.active;
                RenderTexture.active = portraits[i];
                var photo = new Texture2D(portraits[i].width, portraits[i].height, TextureFormat.RGBA32, false) { name = portraits[i].name };
                photo.ReadPixels(new Rect(0, 0, photo.width, photo.height), 0, 0);
                photo.Apply();
                RenderTexture.active = precedente;
                if (imagesPortraits != null && imagesPortraits[i] != null) imagesPortraits[i].texture = photo;
                Destroy(cameras[i].gameObject);
                Destroy(plateaux[i].gameObject);
            }
            foreach (var rt in portraits) rt.Release();
        }

        // -----------------------------------------------------------------
        void Update()
        {
            Fondre();
            if (!Ouvert) return;
            bool attente = Time.time - ouvertA < 0.35f || Anatidae.HighscoreManager.IsHighscoreInputScreenShown;
            for (int j = 0; j < 2; j++)
            {
                var J = joueurs[j];
                if (!J.present)
                {
                    if (j == 1 && !attente && Input.GetButtonDown("P2_Start")) Rejoindre();
                    continue;
                }
                int dx = Front(P[j] + "Horizontal", ref J.axeH);
                int dy = Front(P[j] + "Vertical", ref J.axeV);
                if (attente) continue;
                if (!J.valide && (dx != 0 || dy != 0)) Deplacer(j, dx, dy);
                if (Input.GetButtonDown(P[j] + "B1") || Input.GetButtonDown(P[j] + "Start")) Valider(j);
                else if (Input.GetButtonDown(P[j] + "B2")) Annuler(j);
                if (!Ouvert) return;
                // essayer la capacité et l'ulti sur l'aperçu, comme en course
                if (Input.GetButtonDown(P[j] + "B5")) Montrer(J, "Capacite");
                else if (Input.GetButtonDown(P[j] + "B6")) Montrer(J, "Ulti");
            }

            // tout le monde est prêt : on plonge
            bool prets = true;
            foreach (var J in joueurs) if (J.present && !J.valide) prets = false;
            if (!prets) toutPretA = -1f;
            else if (toutPretA < 0f) toutPretA = Time.time;
            else if (Time.time - toutPretA > (joueurs[1].present ? AttenteDeux : 1.1f))
            {
                int j1 = joueurs[0].choix, j2 = joueurs[1].present ? joueurs[1].choix : -1;
                Fermer();
                course.Demarrer(j1, j2);
                return;
            }
            Animer();
        }

        /// <summary>Après le départ à deux : les blocs s'effacent sur l'écran partagé de la course, déjà disposé pareil,
        /// et grossissent un peu, comme si on plongeait dedans.</summary>
        void Fondre()
        {
            if (fermeA < 0f) return;
            float t = Mathf.Clamp01((Time.time - fermeA) / Fondu);
            float e = t * t * (3f - 2f * t);
            groupeMoities.alpha = 1f - e;
            ecranMoities.localScale = ecran.localScale * (1f + 0.08f * e);
            if (t >= 1f)
            {
                canevasMoities.gameObject.SetActive(false);
                fermeA = -1f;
            }
        }

        static int Front(string axe, ref float precedent)
        {
            float v = Input.GetAxisRaw(axe);
            int s = 0;
            if (v > 0.5f && precedent <= 0.5f) s = 1;
            else if (v < -0.5f && precedent >= -0.5f) s = -1;
            precedent = v;
            return s;
        }

        void Deplacer(int j, int dx, int dy)
        {
            var J = joueurs[j];
            int n = cartes.Length, rangs = (n + Colonnes - 1) / Colonnes;
            int col = J.choix % Colonnes, rang = J.choix / Colonnes;
            col = (col + dx + Colonnes) % Colonnes;
            rang = (rang - dy + rangs) % rangs;   // stick vers le haut : rangée du dessus
            J.choix = Mathf.Min(rang * Colonnes + col, n - 1);
            Sons.Jouer("menu_deplacer");
        }

        void Valider(int j)
        {
            var J = joueurs[j];
            if (J.valide) return;
            var autre = joueurs[1 - j];
            if (autre.present && autre.valide && autre.choix == J.choix)
            {
                cartes[J.choix].secoue = 0.4f;   // déjà pris : la carte tremble
                Sons.Jouer("menu_retour");
                return;
            }
            J.valide = true;
            J.pop = 1f;
            Sons.Jouer("menu_valider");
            if (J.animateur != null) J.animateur.CrossFadeInFixedTime("Ulti", 0.06f, 0, 0f);
            if (J.gelee != null) J.gelee.Etirer(0.8f);
        }

        static void Montrer(Joueur J, string etat)
        {
            if (J.animateur != null) J.animateur.CrossFadeInFixedTime(etat, 0.06f, 0, 0f);
            if (J.gelee != null) J.gelee.Etirer(0.6f);
        }

        void Annuler(int j)
        {
            var J = joueurs[j];
            if (J.valide)
            {
                J.valide = false;
                Sons.Jouer("menu_retour");
                if (J.animateur != null) J.animateur.CrossFadeInFixedTime("Touche", 0.06f, 0, 0f);
                return;
            }
            if (j == 1)
            {
                J.present = false;
                J.camera.enabled = false;
                return;
            }
            Fermer();
            course.AllerAuTitre();
        }

        void Rejoindre()
        {
            var J = joueurs[1];
            J.present = true;
            J.valide = false;
            J.choix = (joueurs[0].choix + 1) % cartes.Length;
            J.montre = -1;
            J.camera.enabled = true;
            J.axeH = Input.GetAxisRaw("P2_Horizontal");
            J.axeV = Input.GetAxisRaw("P2_Vertical");
        }

        // -----------------------------------------------------------------
        // Le mouvement de l'écran : cartes qui grossissent, aperçus qui tournent et rebondissent
        // -----------------------------------------------------------------
        void Animer()
        {
            float dt = Time.deltaTime;
            var taille = racine.rect.size;
            ecran.localScale = Vector3.one * Mathf.Min(taille.x / 1920f, taille.y / 1080f);
            for (int i = 0; i < cartes.Length; i++)
            {
                var k = cartes[i];
                bool survol = false, prise = false;
                for (int j = 0; j < 2; j++)
                {
                    var J = joueurs[j];
                    bool ici = J.present && J.choix == i;
                    k.cadres[j].enabled = ici;
                    k.badges[j].gameObject.SetActive(ici);
                    survol |= ici;
                    prise |= J.present && J.valide && J.choix == i;
                }
                k.pris.enabled = prise;
                if (survol && !k.survolee) k.rt.SetSiblingIndex(k.rt.parent.childCount - 1 - nbTextesBas);   // devant ses voisines
                k.survolee = survol;
                float cible = survol ? 1.1f + 0.02f * Mathf.Sin(Time.time * 6f) : 0.92f;
                float s = Mathf.Lerp(k.rt.localScale.x, cible, 1f - Mathf.Exp(-14f * dt));
                k.rt.localScale = Vector3.one * s;
                k.secoue = Mathf.Max(0f, k.secoue - dt);
                k.rt.localRotation = Quaternion.Euler(0, 0, k.secoue > 0f ? Mathf.Sin(Time.time * 60f) * 8f * k.secoue : 0f);
            }

            for (int j = 0; j < 2; j++)
            {
                var J = joueurs[j];
                J.invite.enabled = !J.present;
                if (!J.present)
                {
                    J.image.enabled = J.nom.enabled = J.capa.enabled = J.ulti.enabled = false;
                    J.tampon.gameObject.SetActive(false);
                    J.invite.transform.localScale = Vector3.one * (1f + 0.05f * Mathf.Sin(Time.time * 4f));
                    continue;
                }
                J.image.enabled = J.nom.enabled = J.capa.enabled = J.ulti.enabled = true;

                // nouveau perso : on change le modèle de l'aperçu, qui arrive en rebondissant
                if (J.montre != J.choix)
                {
                    if (J.support != null) Destroy(J.support.gameObject);
                    // la boule mesurée est large (os + épaisseur des membres, toutes les animations) : on serre un peu,
                    // tant pis si le rebond d'arrivée ou une claque de la pieuvre frôle le bord un instant
                    J.support = Poser(J.choix, J.plateau, out J.animateur, J.camera, true, 0.92f);
                    J.gelee = J.support.gameObject.AddComponent<Gelee>();
                    J.gelee.animateur = J.animateur;
                    J.gelee.Etirer(0.7f);
                    J.animateur.CrossFadeInFixedTime("Capacite", 0.05f, 0, 0f);
                    J.montre = J.choix;
                    J.pop = 1f;
                    var c = course.coureurs[J.choix];
                    var cap = c.GetComponent<Capacite>();
                    J.nom.text = c.nom.ToUpper();
                    J.nom.color = Color.Lerp(c.couleur, Color.white, 0.25f);
                    J.capa.text = $"<color=#FFE500><b>B5 · {cap.NomCapacite}</b></color>\n{cap.TexteCapacite}";
                    J.ulti.text = $"<color=#FF6F91><b>B6 · {cap.NomUlti}</b></color>\n{cap.TexteUlti}";
                }
                J.pop = Mathf.Max(0f, J.pop - dt * 2.2f);
                // le support rebondit (ressort amorti) et le plateau tourne doucement
                float rebond = 1f + 0.35f * J.pop * Mathf.Cos((1f - J.pop) * 18f);
                J.support.localScale = Vector3.one * Mathf.Max(0.2f, rebond);
                J.plateau.rotation = Quaternion.Euler(0f, 24f * Mathf.Sin(Time.time * 0.9f + j * 2f), 0f);
                J.nom.transform.localScale = Vector3.one * (1f + 0.25f * J.pop * Mathf.Cos((1f - J.pop) * 14f));

                J.tampon.gameObject.SetActive(J.valide);
                if (J.valide) J.tampon.localScale = Vector3.one * (1f + 0.6f * J.pop * Mathf.Cos((1f - J.pop) * 16f));
            }

            // à deux, tous prêts : après le tampon PRÊT, chaque bloc sort de son panneau et glisse jusqu'à sa moitié
            // d'écran (0,45 → 1,45 s), y reste jusqu'au départ (AttenteDeux), puis fond sur la course (Fondre)
            ecranMoities.localScale = ecran.localScale;
            float t = toutPretA >= 0f && joueurs[1].present ? Mathf.InverseLerp(0.45f, 1.45f, Time.time - toutPretA) : 0f;
            float e = t * t * t * (t * (6f * t - 15f) + 10f);   // départ et arrivée en douceur (smootherstep)
            for (int j = 0; j < 2; j++)
            {
                var m = joueurs[j].moitie;
                m.gameObject.SetActive(t > 0f);
                joueurs[j].groupeMoitie.alpha = Mathf.Clamp01(t * 4f);   // apparaît au lieu de surgir
                m.anchoredPosition = Vector2.Lerp(new Vector2(j == 0 ? -695f : 695f, -22f), new Vector2(0f, j == 0 ? 270f : -270f), e);
                m.localScale = Vector3.one * Mathf.Lerp(510f / 1920f, 1f, e);   // part de la largeur du panneau
            }
        }
    }
}
