using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace Plouf.Editeur
{
    /// <summary>
    /// Monte la scène de course à partir de ce qu'exporte crea/ (FBX des coureurs et du niveau, JSON du tracé).
    /// Menu Plouf > Construire la scène de course. À relancer après chaque export depuis Blender.
    /// </summary>
    public static class ConstructeurScene
    {
        const string Racine = "Assets/Plouf";
        public const string CheminScene = Racine + "/Scenes/Course_VolcanPlouf.unity";
        const int CoucheCoureurs = 2;  // "Ignore Raycast" : la caméra ne se cogne pas contre les coureurs

        struct Fiche
        {
            public string fichier, nom, couleur;
            public Vector3 place;    // position du seabob par rapport au perso, en coordonnées Blender (seabob.py, PLACES)
            public float talent;
        }

        static readonly Fiche[] Fiches =
        {
            new Fiche { fichier = "poisson-globe", nom = "Poisson-globe", couleur = "FFE500", place = new Vector3(0, 0.2f, -1.13f), talent = 0.93f },
            new Fiche { fichier = "poisson-clown", nom = "Poisson-clown", couleur = "FF9400", place = new Vector3(0, 0f, -1.1f), talent = 0.95f },
            new Fiche { fichier = "pieuvre", nom = "Pieuvre", couleur = "884AEB", place = new Vector3(0, 0.12f, -1.0f), talent = 0.91f },
            new Fiche { fichier = "crabe", nom = "Crabe", couleur = "FF4B4B", place = new Vector3(0, -0.6f, -1.4f), talent = 0.9f },
            new Fiche { fichier = "blobfish", nom = "Blobfish", couleur = "FF9AC8", place = new Vector3(0, -0.1f, -1.5f), talent = 0.86f },
            new Fiche { fichier = "huitre", nom = "Huître", couleur = "C9B6FF", place = new Vector3(0, -0.3f, -1.67f), talent = 0.88f },
        };

        [MenuItem("Plouf/Construire la scène de course")]
        public static void Construire()
        {
            foreach (var dossier in new[] { "Materiaux", "Scenes" }) Directory.CreateDirectory(Path.Combine(Racine, dossier));
            ReglerImports();

            var matModeles = Materiau("CouleursSommets", "Plouf/CouleursSommets", m => m.SetFloat("_Brillance", 0.55f));
            var matSol = Materiau("Sol", "Plouf/CouleursSommets", m => m.SetFloat("_Brillance", 0.08f));
            var matEau = Materiau("Eau", "Plouf/Eau", null);
            var matPerle = Materiau("Perle", "Standard", m =>
            {
                m.color = new Color(1f, 0.95f, 0.98f);
                m.SetFloat("_Glossiness", 0.95f);
                m.EnableKeyword("_EMISSION");
                m.SetColor("_EmissionColor", new Color(0.35f, 0.3f, 0.35f));
            });
            var matCiel = Materiau("Ciel", "Skybox/Procedural", m =>
            {
                m.SetColor("_SkyTint", new Color(0.35f, 0.62f, 1f));
                m.SetColor("_GroundColor", new Color(0.08f, 0.38f, 0.62f));
                m.SetFloat("_AtmosphereThickness", 0.75f);
                m.SetFloat("_Exposure", 1.2f);
                m.SetFloat("_SunSize", 0.04f);
            });
            var matFantome = Materiau("Fantome", "Plouf/Fantome", m => m.SetFloat("_Opacite", 0.15f));
            var glisse = Glisse();
            var matParticules = AssetDatabase.GetBuiltinExtraResource<Material>("Default-ParticleSystem.mat");

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            // --- lumière et ciel ---------------------------------------------------
            var soleil = new GameObject("Soleil").AddComponent<Light>();
            soleil.type = LightType.Directional;
            soleil.color = new Color(1f, 0.95f, 0.86f);
            soleil.intensity = 1.25f;
            soleil.shadows = LightShadows.Soft;
            soleil.transform.rotation = Quaternion.Euler(50f, 150f, 0f);
            RenderSettings.skybox = matCiel;
            RenderSettings.sun = soleil;
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(0.62f, 0.8f, 1f);
            RenderSettings.ambientEquatorColor = new Color(0.55f, 0.74f, 0.85f);
            RenderSettings.ambientGroundColor = new Color(0.3f, 0.4f, 0.5f);

            // --- le niveau ------------------------------------------------------------
            var fbxNiveau = AssetDatabase.LoadAssetAtPath<GameObject>(Racine + "/Modeles/Niveaux/volcan_plouf.fbx");
            var niveau = (GameObject)PrefabUtility.InstantiatePrefab(fbxNiveau);
            niveau.name = "Niveau - Volcan Plouf";
            foreach (var rendu in niveau.GetComponentsInChildren<MeshRenderer>())
            {
                string nom = rendu.name;
                bool eau = nom == "Eau" || nom == "Ocean";
                bool sol = nom == "Terrain" || nom == "Fond lointain";
                rendu.sharedMaterial = eau ? matEau : sol ? matSol : matModeles;
                if (eau)
                {
                    rendu.shadowCastingMode = ShadowCastingMode.Off;
                    rendu.receiveShadows = false;
                }
                else GameObjectUtility.SetStaticEditorFlags(rendu.gameObject, StaticEditorFlags.BatchingStatic | StaticEditorFlags.OccluderStatic | StaticEditorFlags.OccludeeStatic);
                if (sol) rendu.gameObject.AddComponent<MeshCollider>();
            }

            // --- la piste et les bonus ----------------------------------------------------
            var json = AssetDatabase.LoadAssetAtPath<TextAsset>(Racine + "/Donnees/volcan_plouf.json");
            var piste = new GameObject("Piste").AddComponent<Piste>();
            piste.fichier = json;
            var d = JsonUtility.FromJson<DonneesPiste>(json.text);
            var bonus = new GameObject("Bonus").transform;

            foreach (var a in d.anneaux)
                Declencheur<AnneauTurbo>("Anneau turbo", bonus, Piste.Convertir(a.centre), Piste.Convertir(a.direction), a.rayon * 0.95f);
            Declencheur<CerceauSaut>("Cerceau du grand saut", bonus, Piste.Convertir(d.cerceau.centre), Piste.Convertir(d.cerceau.direction), d.cerceau.rayon);
            var crete = Piste.Convertir(d.cerceau.centre) - Vector3.up * 7.5f;
            var tremplin = Declencheur<Tremplin>("Tremplin", bonus, crete - Piste.Convertir(d.cerceau.direction) * 3f, Piste.Convertir(d.cerceau.direction), 0f);
            Boite(tremplin, new Vector3(18f, 6f, 8f), new Vector3(0f, 1.5f, 0f));
            for (int i = 0; i < d.perles.Length / 3; i++)
            {
                var perle = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                perle.name = "Perle";
                perle.layer = CoucheCoureurs;
                perle.transform.SetParent(bonus);
                perle.transform.position = Piste.Convertir(d.perles, i * 3);
                perle.transform.localScale = Vector3.one * 1.1f;
                perle.GetComponent<MeshRenderer>().sharedMaterial = matPerle;
                var zone = perle.GetComponent<SphereCollider>();
                zone.isTrigger = true;
                zone.radius = 1.1f;  // plus large que la perle : plus facile à attraper
                perle.AddComponent<Perle>();
            }
            var geyser = Declencheur<Geyser>("Geyser", bonus, Piste.Convertir(d.geyser.pied), Vector3.forward, 0f);
            geyser.GetComponent<Geyser>().hauteur = d.geyser.hauteur;
            Boite(geyser, new Vector3(5f, d.geyser.hauteur, 5f), new Vector3(0f, d.geyser.hauteur / 2f, 0f));

            // --- les coureurs ---------------------------------------------------------------
            var conteneur = new GameObject("Coureurs").transform;
            var coureurs = new List<Coureur>();
            foreach (var fiche in Fiches)
                coureurs.Add(Coureur(fiche, conteneur, matModeles, matFantome, glisse));

            // --- caméras, HUD, menus ----------------------------------------------------------
            var cameras = new CameraPoursuite[2];
            var huds = new Hud[2];
            for (int j = 0; j < 2; j++)
            {
                var go = new GameObject($"Camera J{j + 1}");
                var cam = go.AddComponent<Camera>();
                cam.fieldOfView = 62f;
                cam.nearClipPlane = 0.3f;
                cam.farClipPlane = 1600f;
                if (j == 0)
                {
                    go.tag = "MainCamera";
                    go.AddComponent<AudioListener>();
                }
                cameras[j] = go.AddComponent<CameraPoursuite>();
                huds[j] = new GameObject($"HUD J{j + 1}").AddComponent<Hud>();
            }
            var menus = new GameObject("Menus").AddComponent<Menus>();

            var goCourse = new GameObject("Course");
            var course = goCourse.AddComponent<Course>();
            course.coureurs = coureurs.ToArray();
            course.cameras = cameras;
            course.huds = huds;
            course.menus = menus;
            course.materiauParticules = matParticules;
            goCourse.AddComponent<Ambiance>().ciel = matCiel;

            // --- interface de la borne Anatidae (highscores, retour au menu) ---------------------
            var anatidae = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Anatidae/Prefabs/AnatidaeInterface.prefab");
            if (anatidae != null) PrefabUtility.InstantiatePrefab(anatidae);

            EditorSceneManager.SaveScene(scene, CheminScene);
            AjouterAuBuild();
            Debug.Log($"Plouf : scène construite ({CheminScene})");
        }

        static Coureur Coureur(Fiche fiche, Transform parent, Material materiau, Material fantome, PhysicsMaterial glisse)
        {
            var racine = new GameObject($"Coureur - {fiche.nom}") { layer = CoucheCoureurs };
            racine.transform.SetParent(parent);
            var corps = racine.AddComponent<Rigidbody>();
            corps.mass = 1f;
            var sphere = racine.AddComponent<SphereCollider>();
            sphere.radius = 0.85f;
            sphere.center = new Vector3(0f, 0.3f, 0f);
            sphere.sharedMaterial = glisse;

            // le pivot sert au roulis ; le modèle est décalé pour que la racine soit au centre de la coque
            var pivot = new GameObject("Pivot").transform;
            pivot.SetParent(racine.transform, false);
            var fbx = AssetDatabase.LoadAssetAtPath<GameObject>($"{Racine}/Modeles/Coureurs/{fiche.fichier}.fbx");
            var modele = (GameObject)PrefabUtility.InstantiatePrefab(fbx);
            modele.transform.SetParent(pivot, false);
            modele.transform.localPosition = new Vector3(0f, -fiche.place.z, fiche.place.y);
            // le FBX animé (squelette, conversion d'axes faite par Unity) arrive tourné vers l'arrière : on le remet face à la route
            modele.transform.localRotation = Quaternion.Euler(0f, 180f, 0f);
            foreach (var r in modele.GetComponentsInChildren<Renderer>()) r.sharedMaterial = materiau;
            foreach (var s in modele.GetComponentsInChildren<SkinnedMeshRenderer>()) s.quality = SkinQuality.Bone2;

            // animations (animer.py) : Rouler en boucle, Capacite, Ulti, Touche
            var animateur = modele.GetComponent<Animator>();
            if (animateur == null) animateur = modele.AddComponent<Animator>();
            if (animateur.avatar == null)
                animateur.avatar = AssetDatabase.LoadAllAssetsAtPath($"{Racine}/Modeles/Coureurs/{fiche.fichier}.fbx").OfType<Avatar>().FirstOrDefault();
            animateur.runtimeAnimatorController = Controleur(fiche.fichier);
            animateur.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            animateur.applyRootMotion = false;
            var jet = new GameObject("Jet").transform;
            jet.SetParent(racine.transform, false);
            jet.localPosition = new Vector3(0f, 0f, -1.25f);

            var seabob = racine.AddComponent<Seabob>();
            seabob.modele = pivot;
            seabob.jet = jet;
            var coureur = racine.AddComponent<Coureur>();
            coureur.nom = fiche.nom;
            ColorUtility.TryParseHtmlString("#" + fiche.couleur, out var couleur);
            coureur.couleur = couleur;
            racine.AddComponent<Statut>();
            racine.AddComponent<Gelee>().animateur = animateur;   // le juice : corps en gelée, membres mous, yeux vivants
            var capacite = AjouterCapacite(racine, fiche.fichier, fantome);
            capacite.animateur = animateur;
            capacite.materiau = materiau;
            racine.AddComponent<PiloteIA>().talent = fiche.talent;
            racine.AddComponent<PiloteJoueur>().enabled = false;
            return coureur;
        }

        /// <summary>La capacité et l'ulti de chaque perso, avec le modèle de son projectile.</summary>
        static Capacite AjouterCapacite(GameObject go, string fichier, Material fantome)
        {
            switch (fichier)
            {
                case "poisson-globe":
                    var globe = go.AddComponent<CapaciteGlobe>();
                    globe.pic = Projectile("pic");
                    return globe;
                case "poisson-clown":
                    var clown = go.AddComponent<CapaciteClown>();
                    return clown;
                case "pieuvre":
                    var pieuvre = go.AddComponent<CapacitePieuvre>();
                    pieuvre.fantome = fantome;
                    return pieuvre;
                case "blobfish":
                    var blob = go.AddComponent<CapaciteBlobfish>();
                    blob.bisou = Projectile("bisou");
                    return blob;
                case "crabe":
                    var crabe = go.AddComponent<CapaciteCrabe>();
                    crabe.pince = Projectile("pince");
                    return crabe;
                default:
                    var huitre = go.AddComponent<CapaciteHuitre>();
                    huitre.perle = Projectile("perle");
                    return huitre;
            }
        }

        static Mesh Projectile(string nom)
        {
            var mesh = AssetDatabase.LoadAllAssetsAtPath($"{Racine}/Modeles/Projectiles/{nom}.fbx").OfType<Mesh>().FirstOrDefault();
            if (mesh == null) Debug.LogWarning($"Plouf : projectile {nom}.fbx introuvable (exporter avec crea/outils/animer.py)");
            return mesh;
        }

        /// <summary>Un Animator Controller par perso : Rouler (boucle, par défaut), puis Capacite, Ulti et Touche qui reviennent à Rouler.</summary>
        static AnimatorController Controleur(string fichier)
        {
            Directory.CreateDirectory(Path.Combine(Racine, "Animations"));
            string chemin = $"{Racine}/Animations/{fichier}.controller";
            AssetDatabase.DeleteAsset(chemin);
            var controleur = AnimatorController.CreateAnimatorControllerAtPath(chemin);
            var clips = AssetDatabase.LoadAllAssetsAtPath($"{Racine}/Modeles/Coureurs/{fichier}.fbx").OfType<AnimationClip>()
                .Where(c => !c.name.StartsWith("__preview__")).GroupBy(c => c.name).ToDictionary(g => g.Key, g => g.First());
            var machine = controleur.layers[0].stateMachine;
            AnimatorState rouler = null;
            var autres = new List<AnimatorState>();
            foreach (var nom in new[] { "Rouler", "Capacite", "Ulti", "Touche" })
            {
                if (!clips.TryGetValue(nom, out var clip))
                {
                    Debug.LogWarning($"Plouf : animation {nom} absente de {fichier}.fbx");
                    continue;
                }
                var etat = machine.AddState(nom);
                etat.motion = clip;
                if (nom == "Rouler")
                {
                    rouler = etat;
                    machine.defaultState = etat;
                }
                else autres.Add(etat);
            }
            if (rouler != null)
                foreach (var etat in autres)
                {
                    var t = etat.AddTransition(rouler);
                    t.hasExitTime = true;
                    t.exitTime = 1f;
                    t.hasFixedDuration = true;
                    t.duration = 0.12f;
                }
            return controleur;
        }

        static GameObject Declencheur<T>(string nom, Transform parent, Vector3 position, Vector3 direction, float rayon) where T : Component
        {
            var go = new GameObject(nom) { layer = CoucheCoureurs };
            go.transform.SetParent(parent);
            go.transform.SetPositionAndRotation(position, Quaternion.LookRotation(direction.sqrMagnitude > 0 ? direction : Vector3.forward));
            if (rayon > 0f)
            {
                var sphere = go.AddComponent<SphereCollider>();
                sphere.radius = rayon;
                sphere.isTrigger = true;
            }
            else go.AddComponent<BoxCollider>().isTrigger = true;  // réglée ensuite par Boite()
            go.AddComponent<T>();
            return go;
        }

        static void Boite(GameObject go, Vector3 taille, Vector3 centre)
        {
            var boite = go.GetComponent<BoxCollider>();
            boite.size = taille;
            boite.center = centre;
            boite.isTrigger = true;
        }

        static Material Materiau(string nom, string shader, System.Action<Material> regler)
        {
            string chemin = $"{Racine}/Materiaux/{nom}.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(chemin);
            if (m == null)
            {
                m = new Material(Shader.Find(shader));
                AssetDatabase.CreateAsset(m, chemin);
            }
            m.shader = Shader.Find(shader);
            regler?.Invoke(m);
            EditorUtility.SetDirty(m);
            return m;
        }

        static PhysicsMaterial Glisse()
        {
            string chemin = $"{Racine}/Materiaux/Glisse.physicMaterial";
            var p = AssetDatabase.LoadAssetAtPath<PhysicsMaterial>(chemin);
            if (p == null)
            {
                p = new PhysicsMaterial("Glisse");
                AssetDatabase.CreateAsset(p, chemin);
            }
            p.dynamicFriction = 0f;
            p.staticFriction = 0f;
            p.bounciness = 0.25f;
            p.frictionCombine = PhysicsMaterialCombine.Minimum;
            p.bounceCombine = PhysicsMaterialCombine.Average;
            EditorUtility.SetDirty(p);
            return p;
        }

        /// <summary>
        /// Les FBX exportés par crea/ portent leurs couleurs dans les sommets : pas de matériaux.
        /// Les coureurs (animer.py) ont un squelette et 4 animations ; le niveau et les projectiles n'en ont pas.
        /// </summary>
        static void ReglerImports()
        {
            foreach (var guid in AssetDatabase.FindAssets("t:Model", new[] { Racine + "/Modeles" }))
            {
                string chemin = AssetDatabase.GUIDToAssetPath(guid);
                var imp = (ModelImporter)AssetImporter.GetAtPath(chemin);
                bool anime = chemin.Contains("/Coureurs/");
                bool change = imp.materialImportMode != ModelImporterMaterialImportMode.None || imp.importAnimation != anime
                              || imp.meshCompression != ModelImporterMeshCompression.Off;
                imp.materialImportMode = ModelImporterMaterialImportMode.None;
                imp.importCameras = false;
                imp.importLights = false;
                imp.meshCompression = ModelImporterMeshCompression.Off;
                if (anime)
                {
                    change |= imp.animationType != ModelImporterAnimationType.Generic || !imp.bakeAxisConversion || imp.optimizeGameObjects;
                    imp.importAnimation = true;
                    imp.animationType = ModelImporterAnimationType.Generic;
                    imp.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
                    imp.optimizeGameObjects = false;   // les capacités ont besoin des os (bouche, pince, langue)
                    imp.bakeAxisConversion = true;      // Blender : Z en haut ; Unity : Y en haut
                }
                else
                {
                    imp.importAnimation = false;
                    imp.animationType = ModelImporterAnimationType.None;
                }
                if (change) imp.SaveAndReimport();
                if (anime) NommerClips(imp);
            }
        }

        /// <summary>Blender nomme les prises « Squelette|Rouler » : on garde « Rouler », qui boucle.</summary>
        static void NommerClips(ModelImporter imp)
        {
            var prises = imp.defaultClipAnimations;
            bool squelette = prises.Any(p => p.takeName.StartsWith("Squelette|"));
            var clips = new List<ModelImporterClipAnimation>();
            foreach (var p in prises)
            {
                if (squelette && !p.takeName.StartsWith("Squelette|")) continue;
                string nom = p.takeName.Substring(p.takeName.LastIndexOf('|') + 1);
                if (clips.Any(c => c.name == nom)) continue;
                p.name = nom;
                p.loopTime = nom == "Rouler";
                clips.Add(p);
            }
            // on compare aussi les images de début et de fin : une animation rallongée dans Blender doit l'être aussi ici
            string Cle(ModelImporterClipAnimation c) => $"{c.name}|{c.loopTime}|{c.firstFrame}|{c.lastFrame}";
            if (imp.clipAnimations.Select(Cle).SequenceEqual(clips.Select(Cle))) return;
            imp.clipAnimations = clips.ToArray();
            imp.SaveAndReimport();
        }

        static void AjouterAuBuild()
        {
            var scenes = new List<EditorBuildSettingsScene> { new EditorBuildSettingsScene(CheminScene, true) };
            foreach (var s in EditorBuildSettings.scenes)
                if (s.path != CheminScene) scenes.Add(new EditorBuildSettingsScene(s.path, false));
            EditorBuildSettings.scenes = scenes.ToArray();
        }
    }
}
