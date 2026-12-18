using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.Rendering;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;

namespace Plouf.Editeur
{
    /// <summary>
    /// Éclairage précalculé des niveaux qui ont une section « eclairage » dans leur JSON (Tout à l'égout pour commencer) :
    /// matériau Plouf/Decor (textures des matières), soleil et lampes cuits dans des lightmaps, sondes de lumière pour les
    /// coureurs, sondes de reflets. Sur la borne (pas de carte graphique), toute la lumière du décor est lue dans une texture.
    /// Appelé par ConstructeurScene ; la cuisson (Plouf > Cuire l'éclairage) prend quelques minutes avec la carte graphique.
    /// </summary>
    public static class ConstructeurEclairage
    {
        const string Racine = "Assets/Plouf";

        // --- réglages du projet -------------------------------------------------------------------------------

        /// <summary>Espace de couleurs linéaire (lumières et reflets justes), HDR léger, sondes de reflets projetées sur des boîtes.</summary>
        [MenuItem("Plouf/Régler le projet pour le rendu")]
        public static void ReglerProjet()
        {
            if (PlayerSettings.colorSpace != ColorSpace.Linear) PlayerSettings.colorSpace = ColorSpace.Linear;
            // coordonnées de texture en vrais flottants : les tuyaux et le canal font des centaines de mètres
            var reglages = new SerializedObject(Unsupported.GetSerializedAssetInterfaceSingleton("PlayerSettings"));
            var compression = reglages.FindProperty("VertexChannelCompressionMask");
            int masque = compression.intValue & ~((int)VertexChannelCompressionFlags.TexCoord0 | (int)VertexChannelCompressionFlags.TexCoord2);
            if (masque != compression.intValue)
            {
                compression.intValue = masque;
                reglages.ApplyModifiedProperties();
            }
            foreach (var groupe in new[] { BuildTargetGroup.WebGL, BuildTargetGroup.Standalone })
                foreach (GraphicsTier palier in System.Enum.GetValues(typeof(GraphicsTier)))
                {
                    var t = EditorGraphicsSettings.GetTierSettings(groupe, palier);
                    t.hdr = true;
                    t.hdrMode = CameraHDRMode.R11G11B10;   // moitié moins lourd que FP16
                    t.reflectionProbeBoxProjection = true;
                    t.reflectionProbeBlending = false;     // une seule sonde par objet : une lecture de moins
                    EditorGraphicsSettings.SetTierSettings(groupe, palier, t);
                }
            ReglerTextures();
        }

        /// <summary>Atlas des matières (4 colonnes de cases carrées, autant de rangées qu'il faut : outils/textures.py) lus
        /// comme des tableaux de textures (une case = une tranche).</summary>
        public static void ReglerTextures()
        {
            foreach (var nom in new[] { "Matieres_Couleur", "Matieres_Relief", "Caustiques", "Vagues", "Ecume" })
            {
                string chemin = $"{Racine}/Textures/{nom}.png";
                if (!(AssetImporter.GetAtPath(chemin) is TextureImporter imp)) continue;
                bool tableau = nom.StartsWith("Matieres");
                var r = new TextureImporterSettings();
                imp.ReadTextureSettings(r);
                r.textureShape = tableau ? TextureImporterShape.Texture2DArray : TextureImporterShape.Texture2D;
                int rangees = 1;
                if (tableau)
                {
                    imp.GetSourceTextureWidthAndHeight(out int largeur, out int hauteur);
                    rangees = Mathf.Max(1, Mathf.RoundToInt(hauteur / (largeur / 4f)));
                }
                r.flipbookRows = rangees;
                r.flipbookColumns = tableau ? 4 : 1;
                r.sRGBTexture = false;
                r.mipmapEnabled = true;
                r.alphaSource = TextureImporterAlphaSource.FromInput;
                r.alphaIsTransparency = false;
                r.wrapMode = TextureWrapMode.Repeat;
                r.filterMode = FilterMode.Trilinear;
                r.aniso = tableau ? 4 : 2;
                imp.SetTextureSettings(r);
                imp.maxTextureSize = tableau ? 4096 : 2048;   // l'atlas fait 2048 de large et 512 par rangée de matières
                imp.textureCompression = TextureImporterCompression.Compressed;
                // DXT5 : la normale x dans l'alpha et y dans le vert (les deux canaux les mieux gardés)
                var web = imp.GetPlatformTextureSettings("WebGL");
                web.overridden = true;
                web.maxTextureSize = tableau ? 4096 : 2048;
                web.format = nom == "Caustiques" || nom == "Ecume" ? TextureImporterFormat.DXT1 : TextureImporterFormat.DXT5;
                imp.SetPlatformTextureSettings(web);
                imp.SaveAndReimport();
            }
        }

        static T Charger<T>(string chemin) where T : Object => AssetDatabase.LoadAssetAtPath<T>(chemin);

        /// <summary>Matériau du décor éclairé (créé ou mis à jour).</summary>
        public static Material MateriauDecor(string nom, bool fondu)
        {
            string chemin = $"{Racine}/Materiaux/{nom}.mat";
            var m = Charger<Material>(chemin);
            var shader = Shader.Find("Plouf/Decor");
            if (m == null)
            {
                m = new Material(shader);
                AssetDatabase.CreateAsset(m, chemin);
            }
            m.shader = shader;
            m.SetTexture("_Couleurs", Charger<Texture2DArray>($"{Racine}/Textures/Matieres_Couleur.png"));
            m.SetTexture("_Reliefs", Charger<Texture2DArray>($"{Racine}/Textures/Matieres_Relief.png"));
            m.SetTexture("_Caustiques", Charger<Texture2D>($"{Racine}/Textures/Caustiques.png"));
            m.SetFloat("_FonduProche", fondu ? 1f : 0f);
            if (fondu) m.EnableKeyword("FONDU_PROCHE"); else m.DisableKeyword("FONDU_PROCHE");
            // les faces qui brillent (lampes, néons, ciel derrière la fenêtre) éclairent la pièce dans les lightmaps
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.BakedEmissive;
            EditorUtility.SetDirty(m);
            return m;
        }

        /// <summary>Décor dont le dos compte comme une face pour la cuisson (murs à une seule face vus des deux côtés).</summary>
        static Material MateriauDecorDouble()
        {
            var m = MateriauDecor("DecorDouble", false);
            m.doubleSidedGI = true;
            EditorUtility.SetDirty(m);
            return m;
        }

        /// <summary>Eau vive (reflets des sondes, vaguelettes) ; couleur et opacité dans les sommets.</summary>
        public static Material MateriauEau(string nom, Color dessous, float force, float echelle)
        {
            string chemin = $"{Racine}/Materiaux/{nom}.mat";
            var m = Charger<Material>(chemin);
            var shader = Shader.Find("Plouf/EauVive");
            if (m == null)
            {
                m = new Material(shader);
                AssetDatabase.CreateAsset(m, chemin);
            }
            m.shader = shader;
            m.SetTexture("_Vagues", Charger<Texture2D>($"{Racine}/Textures/Vagues.png"));
            m.SetColor("_Dessous", dessous);
            m.SetFloat("_Force", force);
            m.SetFloat("_Echelle", echelle);
            EditorUtility.SetDirty(m);
            return m;
        }

        /// <summary>
        /// Eaux de L'aquarium englouti (bassins, lagon, bandes d'eau des tunnels) : eau vive comme dans Tout à l'égout. La
        /// couleur de chaque bassin est dans les sommets ; vue d'en dessous, une surface claire qui ondule.
        /// </summary>
        public static Material MateriauEauAquarium()
        {
            var m = MateriauEau("EauAquariumVive", new Color(0.6f, 0.88f, 0.98f, 0.6f), 0.5f, 7f);
            m.SetFloat("_MaxReflet", 0.6f);
            m.SetFloat("_TeinteReflet", 0.5f);
            EditorUtility.SetDirty(m);
            return m;
        }

        // --- la scène ------------------------------------------------------------------------------------------

        static Color Couleur(string hexa, Color defaut) =>
            !string.IsNullOrEmpty(hexa) && ColorUtility.TryParseHtmlString("#" + hexa, out var c) ? c : defaut;

        /// <summary>Taille des texels de lightmap selon l'objet (les murs immenses de la salle de bain : gros texels).</summary>
        static float Echelle(string nom)
        {
            if (nom == "Murs") return 0.1f;
            if (nom == "Sol") return 0.3f;
            if (nom == "Salle de bain") return 0.35f;
            if (nom == "Cuvette" || nom == "Ile de mousse" || nom == "Abattant" || nom == "Lunette") return 0.55f;
            if (nom.EndsWith(" fleches")) return 0.4f;
            // L'aquarium englouti : le bâtiment et le hall sont immenses et sombres, le sable des bassins aussi
            if (nom == "Murs du batiment" || nom == "Plafond" || nom == "Linteaux") return 0.12f;
            if (nom == "Sol du hall" || nom == "Mobilier du hall" || nom == "Gradins") return 0.25f;
            if (nom == "Terrain" || nom == "Visiteurs") return 0.3f;
            if (nom == "Socles" || nom == "Montants" || nom == "Piste" || nom == "Decor des bassins" || nom == "Rocaille") return 0.6f;
            return 1f;
        }

        /// <summary>
        /// Décor du niveau : matériau Plouf/Decor, statique (cuit), ombres cuites. Objets à part :
        /// le ciel derrière la fenêtre (il éclaire mais ne fait pas d'ombre), ce qui bouge (éclairé par les sondes).
        /// </summary>
        public static void PreparerDecor(MeshRenderer rendu, string nom, Material decor, Material decorFondu)
        {
            bool bouge = nom == "Tourbillon";
            // petits objets en grand nombre (bouées, gerbe d'eau) : éclairés par les sondes, pas de place dans les lightmaps
            bool sondes = nom.StartsWith("Bouees") || nom == "Cascade" || nom.StartsWith("Anneaux") || nom.StartsWith("Cerceau")
                          // aquarium : les bancs de poissons (des centaines de petits morceaux) et les enseignes en lettres
                          || nom == "Poissons" || nom == "Meduses" || EstEnseigne(nom);
            bool proche = nom.StartsWith("Cerceau") || nom == "Panneau" || nom.StartsWith("Bouees") || nom.StartsWith("Anneaux");
            rendu.sharedMaterial = proche ? decorFondu : decor;
            // aquarium : les linteaux (murs noirs au-dessus des vitres, jusqu'au toit) n'ont qu'une face, tournée vers le hall.
            // Depuis l'intérieur des bassins, la cuisson voyait leur dos (jusqu'à 22 % des rayons) et jetait les texels : la
            // piste du bassin de la baleine sortait presque toute en « remplissage » (grande bande sombre, 2026-12-18).
            // Avec la lumière globale double face, leur dos compte comme une vraie face.
            if (nom == "Linteaux") rendu.sharedMaterial = MateriauDecorDouble();
            if (nom == "Ligne de depart") Damier(rendu.GetComponent<MeshFilter>());
            rendu.receiveShadows = false;
            rendu.reflectionProbeUsage = ReflectionProbeUsage.BlendProbes;
            rendu.lightProbeUsage = LightProbeUsage.BlendProbes;
            if (bouge)
            {
                rendu.shadowCastingMode = ShadowCastingMode.Off;
                return;
            }
            var drapeaux = StaticEditorFlags.ContributeGI | StaticEditorFlags.BatchingStatic | StaticEditorFlags.ReflectionProbeStatic
                           | StaticEditorFlags.OccludeeStatic | StaticEditorFlags.OccluderStatic;
            GameObjectUtility.SetStaticEditorFlags(rendu.gameObject, drapeaux);
            if (nom == "Ciel fenetre")
            {
                rendu.shadowCastingMode = ShadowCastingMode.Off;
                rendu.receiveGI = ReceiveGI.LightProbes;
                return;
            }
            // murs à une seule face : ils doivent arrêter le soleil des deux côtés
            rendu.shadowCastingMode = ShadowCastingMode.TwoSided;
            rendu.receiveGI = sondes ? ReceiveGI.LightProbes : ReceiveGI.Lightmaps;
            rendu.scaleInLightmap = Echelle(nom);
        }

        /// <summary>Texte en 3D (« LES REQUINS », « BOUTIQUE ») : son nom est en majuscules.</summary>
        static bool EstEnseigne(string nom)
        {
            bool lettre = false;
            foreach (char ch in nom)
            {
                if (char.IsLower(ch)) return false;
                lettre |= char.IsLetter(ch);
            }
            return lettre;
        }

        /// <summary>Animal qui bouge (aquarium) : matière du décor, éclairé par les sondes de lumière (pas de lightmap).</summary>
        public static void PreparerNageur(MeshRenderer rendu, Material decor)
        {
            rendu.sharedMaterial = decor;
            rendu.shadowCastingMode = ShadowCastingMode.Off;
            rendu.receiveShadows = false;
            rendu.lightProbeUsage = LightProbeUsage.BlendProbes;
            rendu.reflectionProbeUsage = ReflectionProbeUsage.BlendProbes;
        }

        /// <summary>
        /// Damier de la ligne de départ. Dans Blender c'est un seul quadrilatère avec une texture en damier, mais l'export cuit
        /// les couleurs dans les 4 sommets : le damier disparaissait et il restait une bande toute blanche sur l'eau, qui
        /// éblouissait au passage. On le redécoupe en cases (couleurs par case, coordonnées et lightmap interpolées depuis
        /// les 4 coins : pas besoin de recuire). Sans effet si le maillage n'est pas un quadrilatère.
        /// </summary>
        public static void Damier(MeshFilter filtre)
        {
            var q = filtre != null ? filtre.sharedMesh : null;
            if (q == null || q.vertexCount != 4) return;
            var pos = q.vertices;
            var nor = q.normals;
            var uv = new List<Vector2>[3];
            for (int k = 0; k < 3; k++)
            {
                uv[k] = new List<Vector2>();
                q.GetUVs(k, uv[k]);
            }
            // 0-1 : en travers du canal, 1-2 : dans le sens de la course (les 4 coins se suivent)
            float travers = Vector3.Distance(pos[0], pos[1]), long_ = Vector3.Distance(pos[1], pos[2]);
            bool inverse = travers < long_;
            int nl = 3, nt = Mathf.Max(1, Mathf.RoundToInt(Mathf.Max(travers, long_) / (Mathf.Min(travers, long_) / nl)));
            int na = inverse ? nl : nt, nb = inverse ? nt : nl;
            var clair = new Color(0.93f, 0.93f, 0.96f, 0f);
            var fonce = new Color(0.102f, 0.043f, 0.298f, 0f);   // 1A0B4C
            var v = new List<Vector3>();
            var n = new List<Vector3>();
            var c = new List<Color>();
            var u = new[] { new List<Vector2>(), new List<Vector2>(), new List<Vector2>() };
            var tri = new List<int>();
            Vector3 P(Vector3[] t, float a, float b) => Vector3.Lerp(Vector3.Lerp(t[0], t[1], a), Vector3.Lerp(t[3], t[2], a), b);
            Vector2 U(List<Vector2> t, float a, float b) => t.Count < 4 ? Vector2.zero : Vector2.Lerp(Vector2.Lerp(t[0], t[1], a), Vector2.Lerp(t[3], t[2], a), b);
            for (int i = 0; i < na; i++)
                for (int j = 0; j < nb; j++)
                {
                    int b0 = v.Count;
                    var coul = (i + j) % 2 == 0 ? clair : fonce;
                    foreach (var (a, b) in new[] { (i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1) })
                    {
                        float fa = (float)a / na, fb = (float)b / nb;
                        v.Add(P(pos, fa, fb));
                        n.Add(nor.Length == 4 ? P(nor, fa, fb).normalized : Vector3.up);
                        c.Add(coul);
                        for (int k = 0; k < 3; k++) u[k].Add(U(uv[k], fa, fb));
                    }
                    // même sens de rotation que le quadrilatère d'origine
                    var t0 = q.triangles;
                    bool direct = Vector3.Dot(Vector3.Cross(pos[t0[1]] - pos[t0[0]], pos[t0[2]] - pos[t0[0]]), Vector3.Cross(pos[1] - pos[0], pos[3] - pos[0])) > 0;
                    if (direct) tri.AddRange(new[] { b0, b0 + 1, b0 + 2, b0, b0 + 2, b0 + 3 });
                    else tri.AddRange(new[] { b0, b0 + 2, b0 + 1, b0, b0 + 3, b0 + 2 });
                }
            // un damier par niveau (nommé d'après le FBX) : avec un seul fichier pour tous, construire l'aquarium écrasait la
            // ligne de l'égout, qui se retrouvait ailleurs (2026-12-18)
            string niveau = Path.GetFileNameWithoutExtension(AssetDatabase.GetAssetPath(q));
            var m = new Mesh { name = string.IsNullOrEmpty(niveau) ? "Ligne de depart damier" : $"{niveau} ligne de depart damier" };
            m.SetVertices(v);
            m.SetNormals(n);
            m.SetColors(c);
            for (int k = 0; k < 3; k++) if (uv[k].Count == 4) m.SetUVs(k, u[k]);
            m.SetTriangles(tri, 0);
            m.RecalculateBounds();
            filtre.sharedMesh = SauverMaillage(m);
        }

        /// <summary>Soleil, lampes, sondes de lumière le long de la piste, sondes de reflets, réglages de la cuisson.</summary>
        public static void Eclairer(DonneesPiste d, Light soleil, string cheminScene)
        {
            var e = d.eclairage;
            var conteneur = new GameObject("Eclairage").transform;

            soleil.lightmapBakeType = LightmapBakeType.Baked;
            soleil.transform.rotation = Quaternion.LookRotation(Piste.Convertir(e.soleil.direction));
            soleil.color = Couleur(e.soleil.couleur, Color.white);
            soleil.intensity = e.soleil.intensite;
            soleil.shadows = LightShadows.Soft;
            soleil.shadowAngle = 1.2f;
            soleil.transform.SetParent(conteneur);

            int k = 0;
            foreach (var l in e.lampes)
            {
                var go = new GameObject($"Lampe {++k}");
                go.transform.SetParent(conteneur);
                go.transform.position = Piste.Convertir(l.position);
                var li = go.AddComponent<Light>();
                li.type = LightType.Point;
                li.lightmapBakeType = LightmapBakeType.Baked;
                li.color = Couleur(l.couleur, Color.white);
                li.intensity = l.intensite;
                li.range = l.portee;
                li.shadows = LightShadows.Soft;
                li.shadowRadius = 0.6f;
            }

            // lumière des coureurs : les sondes (cuites) le long de la piste, sur 3 largeurs et 3 hauteurs
            var sondes = new List<Vector3>();
            var points = new Vector3[d.points.Length / 3];
            for (int i = 0; i < points.Length; i++) points[i] = Piste.Convertir(d.points, i * 3);
            float parcouru = 999f;
            for (int i = 0; i < points.Length; i++)
            {
                var suivant = points[(i + 1) % points.Length];
                parcouru += Vector3.Distance(points[i], suivant);
                if (parcouru < 5f) continue;
                parcouru = 0f;
                var t = (suivant - points[(i + points.Length - 1) % points.Length]);
                t.y = 0f;
                var droite = Vector3.Cross(Vector3.up, t.normalized).normalized;
                foreach (float u in new[] { -4.5f, 0f, 4.5f })
                    foreach (float h in new[] { 0.8f, 3.6f, 6.8f })
                        sondes.Add(points[i] + droite * u + Vector3.up * h);
            }
            var groupe = new GameObject("Sondes de lumiere").AddComponent<LightProbeGroup>();
            groupe.transform.SetParent(conteneur);
            groupe.probePositions = sondes.ToArray();

            // reflets : une sonde par pièce / tronçon de canal / tronçon de tuyau
            if (e.sondes != null)
            {
                k = 0;
                foreach (var s in e.sondes)
                {
                    var go = new GameObject($"Reflets {++k}");
                    go.transform.SetParent(conteneur);
                    var centre = Piste.Convertir(s.centre);
                    go.transform.position = centre;
                    var a = Piste.Convertir(s.min);
                    var b = Piste.Convertir(s.max);
                    var bornes = new Bounds((a + b) * 0.5f, Vector3.zero);
                    bornes.Encapsulate(a);
                    bornes.Encapsulate(b);
                    var rp = go.AddComponent<ReflectionProbe>();
                    rp.mode = ReflectionProbeMode.Baked;
                    rp.boxProjection = s.boite;
                    rp.size = bornes.size;
                    rp.center = bornes.center - centre;
                    rp.importance = s.importance;
                    rp.resolution = 128;
                    rp.hdr = true;
                    rp.nearClipPlane = 0.3f;
                    rp.farClipPlane = 1000f;
                    rp.blendDistance = 2f;
                }
            }

            // couleur de la lumière sous l'eau (shaders du décor)
            var reglages = conteneur.gameObject.AddComponent<EclairageNiveau>();
            if (e.absorption != null && e.absorption.bas != null && e.absorption.bas.Length == 3 && e.absorption.haut != null && e.absorption.haut.Length == 3)
            {
                reglages.absorptionBas = new Color(e.absorption.bas[0], e.absorption.bas[1], e.absorption.bas[2]);
                reglages.absorptionHaut = new Color(e.absorption.haut[0], e.absorption.haut[1], e.absorption.haut[2]);
                reglages.separation = e.absorption.separation;   // z de Blender = y de Unity
            }
            reglages.Appliquer();

            // ambiance : seulement ce qui entre par la fenêtre (le reste est fermé)
            var ciel = Couleur(e.ciel, new Color(0.6f, 0.78f, 0.95f));
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = ciel;
            RenderSettings.ambientEquatorColor = Color.Lerp(ciel, Color.white, 0.3f) * 0.8f;
            RenderSettings.ambientGroundColor = ciel * 0.35f;
            RenderSettings.defaultReflectionMode = DefaultReflectionMode.Skybox;

            Lightmapping.lightingSettings = Reglages(Path.ChangeExtension(cheminScene, null) + " - Lumiere.lighting");
        }

        static LightingSettings Reglages(string chemin)
        {
            var r = Charger<LightingSettings>(chemin);
            if (r == null)
            {
                r = new LightingSettings { name = Path.GetFileNameWithoutExtension(chemin) };
                AssetDatabase.CreateAsset(r, chemin);
            }
            r.bakedGI = true;
            r.realtimeGI = false;
            r.mixedBakeMode = MixedLightingMode.IndirectOnly;
            r.lightmapper = LightingSettings.Lightmapper.ProgressiveGPU;
            r.directionalityMode = LightmapsMode.CombinedDirectional;
            r.lightmapResolution = 3f;      // texels par mètre (avant l'échelle de chaque objet)
            r.lightmapPadding = 4;
            r.lightmapMaxSize = 2048;
            r.lightmapCompression = LightmapCompression.NormalQuality;
            r.ao = true;
            r.aoMaxDistance = 3f;
            r.aoExponentIndirect = 1f;
            r.aoExponentDirect = 0f;
            r.directSampleCount = 64;
            r.indirectSampleCount = 512;
            r.environmentSampleCount = 256;
            r.maxBounces = 3;
            r.filteringMode = LightingSettings.FilterMode.Auto;
            r.prioritizeView = false;
            EditorUtility.SetDirty(r);
            return r;
        }

        // --- cuisson -----------------------------------------------------------------------------------------

        static string sceneEnCuisson;

        // --- gerbes : les tuyaux pleins qui touchent une eau plate ---------------------------------------------

        const float Gravite = 9.81f, Etalement = 0.12f;   // mêmes valeurs que niveau_egouts.py (haut_du_jet)
        const float EchelleEcume = 7f;                     // m par répétition de l'écume sur la gerbe (matériau Gerbe)

        /// <summary>
        /// Les tuyaux pleins qui débouchent à l'air crachent toute leur eau, comme une buse d'égout : une gerbe (maillage
        /// calculé : chaque point du cercle de la bouche part dans l'axe du tuyau et tombe, la gerbe s'élargit un peu), un
        /// bouillon d'écume sur l'eau où elle plonge, des embruns, des paquets d'écume, de la brume et des gouttes qui se
        /// détachent. Le niveau de l'eau du jeu suit le dessus de la gerbe (niveau_egouts.py) : on sort du tuyau porté par
        /// l'eau, et on plonge dans la gerbe pour entrer dans un tuyau qui crache vers nous.
        /// </summary>
        public static void Gerbes(DonneesPiste d, string fichier, Material particules, Transform parent)
        {
            var ecume = Charger<Texture2D>($"{Racine}/Textures/Ecume.png");
            var vagues = Charger<Texture2D>($"{Racine}/Textures/Vagues.png");
            var matJet = MateriauEffet("Gerbe", "Plouf/Jet", m =>
            {
                m.SetTexture("_Ecume", ecume);
                m.SetTexture("_Vagues", vagues);
                m.SetFloat("_Echelle", EchelleEcume);
                m.SetFloat("_Vitesse", 9f);
                m.SetVector("_Couverture", new Vector4(0.1f, 0.82f, 0f, 0f));
            });
            var matRemous = MateriauEffet("Remous", "Plouf/Remous", m =>
            {
                m.SetTexture("_Ecume", ecume);
                m.SetFloat("_Echelle", 3.5f);
            });
            // à la racine de la scène : les maillages et les émetteurs sont calculés dans le repère du monde
            var groupe = new GameObject("Gerbes").transform;
            foreach (var j in d.jets) Gerbe(j, fichier, matJet, matRemous, particules, groupe);
        }

        /// <summary>Repère d'une bouche (dans Unity) : centre, sens de l'eau, haut et côté du cercle.</summary>
        static void Repere(JetDonnees j, out Vector3 centre, out Vector3 sens, out Vector3 haut, out Vector3 cote)
        {
            centre = Piste.Convertir(j.bouche);
            sens = Piste.Convertir(j.direction).normalized;
            haut = Vector3.ProjectOnPlane(Piste.Convertir(j.haut), sens).normalized;
            cote = Vector3.Cross(haut, sens).normalized;   // = x local de Quaternion.LookRotation(sens, haut)
        }

        static void Gerbe(JetDonnees j, string fichier, Material matJet, Material matRemous, Material particules, Transform groupe)
        {
            Repere(j, out var M, out var D, out var H, out var L);
            float R = j.rayon, v = j.vitesse, eau = j.eau;
            var teinte = Couleur(j.couleur, new Color(0.45f, 0.75f, 0.8f));

            Vector3 Point(float a, float tau) =>
                M + (L * Mathf.Cos(a) + H * Mathf.Sin(a)) * (R * (1f + Etalement * tau)) + D * (v * tau) + Vector3.down * (0.5f * Gravite * tau * tau);
            // la gerbe s'arrête quand son dessus est passé sous l'eau
            float tauMax = 0f;
            while (Point(Mathf.PI / 2, tauMax).y > eau - 1.2f && tauMax < 6f) tauMax += 0.01f;

            // --- la gerbe ---
            const int nT = 30, nA = 40;
            const float tau0 = 0.02f;
            int tours = Mathf.Max(1, Mathf.RoundToInt(2 * Mathf.PI * R / EchelleEcume));
            var sommets = new List<Vector3>();
            var normales = new List<Vector3>();
            var tangentes = new List<Vector4>();
            var uv = new List<Vector2>();
            var donnees = new List<Vector2>();
            var couleurs = new List<Color>();
            float le_long = 0f;
            var precedent = Point(0f, tau0) - L * Mathf.Cos(0f) * R;
            for (int k = 0; k <= nT; k++)
            {
                float tau = Mathf.Lerp(tau0, tauMax, k / (float)nT);
                var axe = M + D * (v * tau) + Vector3.down * (0.5f * Gravite * tau * tau);
                if (k > 0) le_long += Vector3.Distance(axe, precedent);
                precedent = axe;
                var vitesse = D * v + Vector3.down * (Gravite * tau);
                float r = R * (1f + Etalement * tau);
                for (int i = 0; i <= nA; i++)
                {
                    float a = 2 * Mathf.PI * i / nA;
                    var radial = L * Mathf.Cos(a) + H * Mathf.Sin(a);
                    var p = axe + radial * r;
                    var dTau = radial * (R * Etalement) + vitesse;
                    var dA = (-L * Mathf.Sin(a) + H * Mathf.Cos(a)) * r;
                    var n = Vector3.Cross(dTau, dA).normalized;
                    if (Vector3.Dot(n, radial) < 0f) n = -n;
                    sommets.Add(p);
                    normales.Add(n);
                    var t = dTau.normalized;
                    tangentes.Add(new Vector4(t.x, t.y, t.z, 1f));
                    uv.Add(new Vector2(le_long, i / (float)nA * tours * EchelleEcume));
                    // l'eau se charge d'air en tombant, et blanchit tout à fait en arrivant sur l'eau
                    float chute = 0.5f * Gravite * tau * tau;
                    float air = Mathf.Max(Mathf.Clamp01(chute / 14f), 0.85f * Mathf.Clamp01(1f - (p.y - eau) / 2f));
                    float fondu = Mathf.Clamp01((p.y - (eau - 0.3f)) / 1.1f);
                    donnees.Add(new Vector2(air, fondu));
                    couleurs.Add(new Color(teinte.r, teinte.g, teinte.b, 0.5f));
                }
            }
            var triangles = Grille(nT, nA, sommets, normales[0]);
            var maillage = new Mesh { name = $"{fichier} gerbe {j.nom}" };
            maillage.SetVertices(sommets);
            maillage.SetNormals(normales);
            maillage.SetTangents(tangentes);
            maillage.SetUVs(0, uv);
            maillage.SetUVs(1, donnees);
            maillage.SetColors(couleurs);
            maillage.SetTriangles(triangles, 0);
            maillage.RecalculateBounds();
            Objet($"Gerbe {j.nom}", SauverMaillage(maillage), matJet, groupe);

            // --- là où elle plonge : la ligne de chute de chaque point du cercle ---
            var chutes = new List<Vector3>();
            for (int i = 0; i < nA; i++)
            {
                float a = 2 * Mathf.PI * i / nA;
                if (Point(a, 0f).y < eau + 0.2f) continue;
                float tau = 0f;
                while (Point(a, tau).y > eau && tau < 6f) tau += 0.01f;
                var q = Point(a, tau);
                q.y = eau;
                chutes.Add(q);
            }
            var Dh = Vector3.ProjectOnPlane(D, Vector3.up).normalized;
            var Lh = Vector3.Cross(Vector3.up, Dh);
            Remous($"{fichier} remous {j.nom}", $"Remous {j.nom}", M, Dh, Lh, eau, chutes, R, matRemous, groupe);

            // --- particules : embruns, paquets d'écume, brume (depuis la ligne de chute), gouttes (depuis la bouche) ---
            var ligne = SauverMaillage(Ruban($"{fichier} chute {j.nom}", chutes, Dh, eau + 0.2f));
            var embruns = Particules($"Embruns {j.nom}", groupe, Vector3.zero, Quaternion.identity, particules);
            Emettre(embruns, ligne, 150f, 400);
            var main = embruns.main;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.6f, 1.2f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.35f, 0.9f);
            main.startColor = new ParticleSystem.MinMaxGradient(new Color(1f, 1f, 1f, 0.8f), new Color(0.85f, 0.97f, 1f, 0.6f));
            main.gravityModifier = 1.3f;
            Vitesse(embruns, 3f, 4f, 10f);
            Grossir(embruns, 1f, 1.4f);
            Etirer(embruns, 0.07f);
            Plan(embruns, eau);

            // grosses particules (bouillon jusqu'à 8 m, brume jusqu'à 18 m) : effacées plus loin de la caméra, sinon une
            // seule couvre l'écran quand on traverse la gerbe (voile laiteux à la sortie du bec)
            var bouillon = Particules($"Bouillon {j.nom}", groupe, Vector3.zero, Quaternion.identity, Variante(particules, "ParticulesBouillon", 3f));
            Emettre(bouillon, ligne, 70f, 160);
            main = bouillon.main;
            main.startLifetime = new ParticleSystem.MinMaxCurve(0.9f, 1.5f);
            main.startSize = new ParticleSystem.MinMaxCurve(2.5f, 5f);
            main.startColor = new ParticleSystem.MinMaxGradient(new Color(1f, 1f, 1f, 0.6f), new Color(0.9f, 0.98f, 1f, 0.45f));
            main.gravityModifier = 0.25f;
            Vitesse(bouillon, 1.5f, 0.5f, 2.5f);
            Grossir(bouillon, 0.6f, 1.6f);

            var brume = Particules($"Brume {j.nom}", groupe, Vector3.zero, Quaternion.identity, Variante(particules, "ParticulesBrume", 5f));
            Emettre(brume, ligne, 10f, 50);
            main = brume.main;
            main.startLifetime = new ParticleSystem.MinMaxCurve(2.5f, 3.5f);
            main.startSize = new ParticleSystem.MinMaxCurve(6f, 10f);
            main.startColor = new ParticleSystem.MinMaxGradient(new Color(1f, 1f, 1f, 0.2f), new Color(0.9f, 0.97f, 1f, 0.12f));
            main.gravityModifier = -0.02f;
            Vitesse(brume, 1f, 0.6f, 1.6f);
            Grossir(brume, 0.5f, 1.8f);

            // gouttes qui se détachent du bord de la gerbe : depuis la partie de la bouche qui est hors de l'eau
            var gouttes = Particules($"Gouttes {j.nom}", groupe, M, Quaternion.LookRotation(D, H), particules);
            main = gouttes.main;
            main.startLifetime = tauMax * 1.1f;
            main.startSpeed = new ParticleSystem.MinMaxCurve(v * 0.9f, v * 1.08f);
            main.startSize = new ParticleSystem.MinMaxCurve(0.4f, 0.9f);
            main.startColor = new ParticleSystem.MinMaxGradient(new Color(1f, 1f, 1f, 0.75f), new Color(0.8f, 0.95f, 1f, 0.55f));
            main.gravityModifier = 1f;
            main.maxParticles = 400;
            float sinMin = Mathf.Clamp((eau + 0.4f - M.y) / (R * Mathf.Max(H.y, 0.1f)), -1f, 1f);
            float angMin = Mathf.Asin(sinMin) * Mathf.Rad2Deg;
            var forme = gouttes.shape;
            forme.shapeType = ParticleSystemShapeType.Cone;
            forme.angle = 4f;
            forme.radius = R * 1.02f;
            forme.radiusThickness = 0f;
            forme.rotation = new Vector3(0f, 0f, angMin);
            forme.arc = Mathf.Max(10f, 180f - 2f * angMin);
            var em = gouttes.emission;
            em.rateOverTime = 160f;
            Grossir(gouttes, 0.8f, 1.3f);
            Etirer(gouttes, 0.035f);
            Plan(gouttes, eau);
        }

        /// <summary>
        /// Bouillon d'écume posé sur l'eau : une grille autour de la ligne de chute d'une gerbe, plus forte près de la ligne
        /// et tout blanc sous la gerbe ; l'écume s'éloigne de la chute et descend le courant. La grille ne passe pas
        /// derrière la bouche (dans le tuyau).
        /// </summary>
        static void Remous(string nomMaillage, string nom, Vector3 bouche, Vector3 Dh, Vector3 Lh, float eau, List<Vector3> ligne,
                           float R, Material materiau, Transform groupe)
        {
            if (ligne.Count == 0) return;
            var o = new Vector3(bouche.x, eau, bouche.z);
            float loin = 0f;
            foreach (var q in ligne) loin = Mathf.Max(loin, Vector3.Dot(q - o, Dh));
            float longueur = loin + 12f, largeur = R * 1.4f + 4f;
            const int nL = 26, nW = 18;
            var sommets = new List<Vector3>();
            var flux = new List<Vector2>();
            var couleurs = new List<Color>();
            for (int k = 0; k <= nL; k++)
                for (int i = 0; i <= nW; i++)
                {
                    var p = o + Dh * (longueur * k / nL) + Lh * (largeur * (2f * i / nW - 1f));
                    p.y = eau + 0.04f;
                    var proche = ligne[0];
                    float d = float.MaxValue;
                    foreach (var q in ligne)
                    {
                        float e = (new Vector3(p.x - q.x, 0f, p.z - q.z)).sqrMagnitude;
                        if (e < d) { d = e; proche = q; }
                    }
                    d = Mathf.Sqrt(d);
                    var ecart = new Vector3(p.x - proche.x, 0f, p.z - proche.z);
                    var dir = ecart.sqrMagnitude > 1e-4f ? ecart.normalized : Dh;
                    // le bouillon fuit la chute et descend le courant
                    var courant = dir * 2.2f + Dh * 1.8f;
                    float force = Mathf.Pow(Mathf.Clamp01(1.05f - d / 11f), 1.3f);
                    // sous la gerbe (entre la bouche et la chute) : tout blanc
                    if (Vector3.Dot(p - o, Dh) < loin && Mathf.Abs(Vector3.Dot(p - o, Lh)) < R) force = Mathf.Max(force, 0.85f);
                    // bords de la grille : rien
                    float bordL = Mathf.Min(k, nL - k) / 3f, bordW = Mathf.Min(i, nW - i) / 3f;
                    force *= Mathf.Clamp01(Mathf.Min(bordL, bordW));
                    sommets.Add(p);
                    flux.Add(new Vector2(courant.x, courant.z));
                    couleurs.Add(new Color(0.94f, 0.98f, 1f, force));
                }
            var triangles = new List<int>();
            for (int k = 0; k < nL; k++)
                for (int i = 0; i < nW; i++)
                {
                    int a = k * (nW + 1) + i, b = a + 1, c = a + nW + 1, e = c + 1;
                    triangles.AddRange(new[] { a, c, b, b, c, e });
                }
            var maillage = new Mesh { name = nomMaillage };
            maillage.SetVertices(sommets);
            maillage.SetUVs(0, flux);
            maillage.SetColors(couleurs);
            maillage.SetTriangles(triangles, 0);
            maillage.RecalculateNormals();
            maillage.RecalculateBounds();
            Objet(nom, SauverMaillage(maillage), materiau, groupe);
        }

        /// <summary>Triangles d'une grille (n1 + 1) x (n2 + 1), tournés pour que leur face avant regarde « dehors ».</summary>
        static List<int> Grille(int n1, int n2, List<Vector3> sommets, Vector3 dehors)
        {
            var t = new List<int>();
            int a0 = 0, b0 = 1, c0 = n2 + 1;
            bool inverse = Vector3.Dot(Vector3.Cross(sommets[c0] - sommets[a0], sommets[b0] - sommets[a0]), dehors) < 0f;
            for (int k = 0; k < n1; k++)
                for (int i = 0; i < n2; i++)
                {
                    int a = k * (n2 + 1) + i, b = a + 1, c = a + n2 + 1, e = c + 1;
                    if (inverse) t.AddRange(new[] { a, b, c, b, e, c });
                    else t.AddRange(new[] { a, c, b, b, c, e });
                }
            return t;
        }

        /// <summary>Ruban le long d'une ligne (sur l'eau) : la forme d'où partent les particules d'une chute.</summary>
        static Mesh Ruban(string nom, List<Vector3> ligne, Vector3 Dh, float y)
        {
            var sommets = new List<Vector3>();
            var triangles = new List<int>();
            for (int i = 0; i < ligne.Count; i++)
            {
                var q = new Vector3(ligne[i].x, y, ligne[i].z);
                sommets.Add(q - Dh * 0.8f);
                sommets.Add(q + Dh * 0.8f);
                if (i > 0)
                {
                    int a = 2 * (i - 1);
                    triangles.AddRange(new[] { a, a + 2, a + 1, a + 1, a + 2, a + 3 });
                }
            }
            var m = new Mesh { name = nom };
            m.SetVertices(sommets);
            m.SetTriangles(triangles, 0);
            m.RecalculateNormals();
            m.RecalculateBounds();
            return m;
        }

        static void Objet(string nom, Mesh maillage, Material materiau, Transform groupe)
        {
            var go = new GameObject(nom);
            go.transform.SetParent(groupe, false);
            go.AddComponent<MeshFilter>().sharedMesh = maillage;
            var rendu = go.AddComponent<MeshRenderer>();
            rendu.sharedMaterial = materiau;
            rendu.shadowCastingMode = ShadowCastingMode.Off;
            rendu.receiveShadows = false;
            rendu.lightProbeUsage = LightProbeUsage.BlendProbes;
            rendu.reflectionProbeUsage = ReflectionProbeUsage.BlendProbes;
        }

        static Mesh SauverMaillage(Mesh m)
        {
            string dossier = $"{Racine}/Modeles/Niveaux/Effets";
            if (!AssetDatabase.IsValidFolder(dossier)) AssetDatabase.CreateFolder($"{Racine}/Modeles/Niveaux", "Effets");
            string chemin = $"{dossier}/{m.name}.asset";
            var ancien = Charger<Mesh>(chemin);
            if (ancien == null)
            {
                AssetDatabase.CreateAsset(m, chemin);
                return m;
            }
            EditorUtility.CopySerialized(m, ancien);
            Object.DestroyImmediate(m);
            EditorUtility.SetDirty(ancien);
            return ancien;
        }

        static Material MateriauEffet(string nom, string shader, System.Action<Material> regler)
        {
            string chemin = $"{Racine}/Materiaux/{nom}.mat";
            var m = Charger<Material>(chemin);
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

        // particules qui partent d'un maillage (dans le repère du monde)
        static void Emettre(ParticleSystem ps, Mesh forme, float debit, int max)
        {
            var s = ps.shape;
            s.shapeType = ParticleSystemShapeType.Mesh;
            s.meshShapeType = ParticleSystemMeshShapeType.Triangle;
            s.mesh = forme;
            var main = ps.main;
            main.startSpeed = 0f;
            main.maxParticles = max;
            var em = ps.emission;
            em.rateOverTime = debit;
        }

        // vitesse au hasard : de côté (x, z) et vers le haut (y), dans le repère du monde
        static void Vitesse(ParticleSystem ps, float cote, float hautMin, float hautMax)
        {
            var v = ps.velocityOverLifetime;
            v.enabled = true;
            v.space = ParticleSystemSimulationSpace.World;
            v.x = new ParticleSystem.MinMaxCurve(-cote, cote);
            v.y = new ParticleSystem.MinMaxCurve(hautMin, hautMax);
            v.z = new ParticleSystem.MinMaxCurve(-cote, cote);
        }

        // les gouttes meurent en retombant dans l'eau (plan de collision à la surface)
        static void Plan(ParticleSystem ps, float eau)
        {
            var plan = new GameObject("Surface de l'eau").transform;
            plan.SetParent(ps.transform, false);
            plan.SetPositionAndRotation(new Vector3(0f, eau, 0f), Quaternion.identity);
            var c = ps.collision;
            c.enabled = true;
            c.type = ParticleSystemCollisionType.Planes;
            c.mode = ParticleSystemCollisionMode.Collision3D;
            c.SetPlane(0, plan);
            c.dampen = 0f;
            c.bounce = 0f;
            c.lifetimeLoss = 1f;
            c.radiusScale = 0.05f;
        }

        // Gouttes étirées dans le sens de leur vitesse : une giclée, pas des boules de neige.
        static void Etirer(ParticleSystem ps, float parVitesse)
        {
            var rendu = ps.GetComponent<ParticleSystemRenderer>();
            rendu.renderMode = ParticleSystemRenderMode.Stretch;
            rendu.velocityScale = parVitesse;
            rendu.lengthScale = 1f;
            var main = ps.main;
            main.startRotation = 0f;
        }

        /// <summary>Copie du matériau des particules qui s'efface à une autre distance de la caméra (_Proche).</summary>
        public static Material Variante(Material modele, string nom, float proche)
        {
            string chemin = $"{Racine}/Materiaux/{nom}.mat";
            var m = Charger<Material>(chemin);
            if (m == null)
            {
                m = new Material(modele);
                AssetDatabase.CreateAsset(m, chemin);
            }
            m.CopyPropertiesFromMaterial(modele);
            m.SetFloat("_Proche", proche);
            EditorUtility.SetDirty(m);
            return m;
        }

        static ParticleSystem Particules(string nom, Transform parent, Vector3 position, Quaternion rotation, Material materiau)
        {
            var go = new GameObject(nom);
            go.transform.SetParent(parent);
            go.transform.SetPositionAndRotation(position, rotation);
            var ps = go.AddComponent<ParticleSystem>();
            var main = ps.main;
            main.loop = true;
            main.prewarm = true;
            main.duration = 2f;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.startRotation = new ParticleSystem.MinMaxCurve(0f, Mathf.PI * 2f);
            var rendu = go.GetComponent<ParticleSystemRenderer>();
            rendu.sharedMaterial = materiau;
            rendu.shadowCastingMode = ShadowCastingMode.Off;
            rendu.receiveShadows = false;
            rendu.lightProbeUsage = LightProbeUsage.BlendProbes;
            return ps;
        }

        // grossit en tombant, apparaît et s'efface en douceur
        static void Grossir(ParticleSystem ps, float debut, float fin)
        {
            var taille = ps.sizeOverLifetime;
            taille.enabled = true;
            taille.size = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.Linear(0f, debut, 1f, fin));
            var couleur = ps.colorOverLifetime;
            couleur.enabled = true;
            var g = new Gradient();
            g.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                      new[] { new GradientAlphaKey(0f, 0f), new GradientAlphaKey(1f, 0.1f), new GradientAlphaKey(0.9f, 0.75f), new GradientAlphaKey(0f, 1f) });
            couleur.color = new ParticleSystem.MinMaxGradient(g);
        }

        /// <summary>Lance la cuisson de la scène ouverte (lightmaps, sondes) ; la scène est enregistrée à la fin.</summary>
        public static bool Cuire()
        {
            var scene = EditorSceneManager.GetActiveScene();
            if (string.IsNullOrEmpty(scene.path)) return false;
            sceneEnCuisson = scene.path;
            Lightmapping.bakeCompleted -= Fini;
            Lightmapping.bakeCompleted += Fini;
            return Lightmapping.BakeAsync();
        }

        static void Fini()
        {
            Lightmapping.bakeCompleted -= Fini;
            var scene = EditorSceneManager.GetActiveScene();
            if (scene.path != sceneEnCuisson) return;
            RebondSondes.Ajouter();   // la cuisson ne met que la lumière directe dans les sondes
            EditorSceneManager.SaveScene(scene);
            Debug.Log($"Plouf : éclairage cuit ({sceneEnCuisson}), {LightmapSettings.lightmaps.Length} lightmap(s)");
        }

        [MenuItem("Plouf/Cuire l'éclairage de Tout à l'égout")]
        public static void CuireEgouts()
        {
            EditorSceneManager.OpenScene($"{Racine}/Scenes/Course_ToutALEgout.unity");
            Cuire();
        }

        [MenuItem("Plouf/Cuire l'éclairage de L'aquarium englouti")]
        public static void CuireAquarium()
        {
            EditorSceneManager.OpenScene($"{Racine}/Scenes/Course_Aquarium.unity");
            Cuire();
        }
    }
}
