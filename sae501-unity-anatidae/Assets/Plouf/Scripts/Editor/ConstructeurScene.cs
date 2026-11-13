using System.Collections.Generic;
using System.IO;
using UnityEditor;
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
            foreach (var f in d.fleches)
            {
                var fleche = Declencheur<FlecheTurbo>("Flèches turbo", bonus, Piste.Convertir(f.centre), Piste.Convertir(f.direction), 0f);
                Boite(fleche, new Vector3(6f, 5f, f.longueur), new Vector3(0f, 1.5f, 0f));
            }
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
                coureurs.Add(Coureur(fiche, conteneur, matModeles, glisse));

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

        static Coureur Coureur(Fiche fiche, Transform parent, Material materiau, PhysicsMaterial glisse)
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
            foreach (var r in modele.GetComponentsInChildren<MeshRenderer>()) r.sharedMaterial = materiau;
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
            racine.AddComponent<PiloteIA>().talent = fiche.talent;
            racine.AddComponent<PiloteJoueur>().enabled = false;
            return coureur;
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

        /// <summary>Les FBX exportés par crea/ portent leurs couleurs dans les sommets : pas de matériaux, pas d'animation.</summary>
        static void ReglerImports()
        {
            foreach (var guid in AssetDatabase.FindAssets("t:Model", new[] { Racine + "/Modeles" }))
            {
                var imp = (ModelImporter)AssetImporter.GetAtPath(AssetDatabase.GUIDToAssetPath(guid));
                bool change = imp.materialImportMode != ModelImporterMaterialImportMode.None || imp.importAnimation || imp.meshCompression != ModelImporterMeshCompression.Off;
                imp.materialImportMode = ModelImporterMaterialImportMode.None;
                imp.importAnimation = false;
                imp.animationType = ModelImporterAnimationType.None;
                imp.importCameras = false;
                imp.importLights = false;
                imp.meshCompression = ModelImporterMeshCompression.Off;
                if (change) imp.SaveAndReimport();
            }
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
