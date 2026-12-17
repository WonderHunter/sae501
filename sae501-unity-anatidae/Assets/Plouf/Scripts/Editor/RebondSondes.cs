using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEditor;

namespace Plouf.Editeur
{
    /// <summary>
    /// Lumière rebondie des sondes de lumière, recalculée depuis les lightmaps juste après la cuisson.
    /// La cuisson (Progressive) ne met dans les sondes que la lumière directe : dans la moitié de la cuvette à l'ombre, une
    /// sonde recevait 0,17 alors que la porcelaine autour est à 2-9 dans les lightmaps ; coureurs, perles, bulles et bouées
    /// sortaient presque noirs devant un décor clair. Pour chaque sonde, des rayons vers le décor cuit lisent la lightmap
    /// (et l'émission) à l'endroit touché, multipliée par la couleur de la face, et ajoutent cette lumière à la sonde.
    /// À ne lancer qu'une fois par cuisson (ça s'ajoute) : ConstructeurEclairage l'appelle à la fin de la cuisson.
    /// </summary>
    public static class RebondSondes
    {
        const int Rayons = 384;
        const int Calque = 31;   // calque des collisionneurs de travail (aucun autre objet n'y est)

        public static void Ajouter()
        {
            var sondes = LightmapSettings.lightProbes;
            if (sondes == null || sondes.count == 0 || LightmapSettings.lightmaps.Length == 0) return;

            // collisionneurs de travail : une copie de chaque objet cuit, sur un calque à part
            var faces = new Dictionary<Collider, (MeshRenderer rendu, Color[] couleurs, int[] triangles, float emission)>();
            var temporaires = new List<GameObject>();
            foreach (var r in Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None))
            {
                if (!r.enabled || r.lightmapIndex < 0 || r.lightmapIndex >= LightmapSettings.lightmaps.Length) continue;
                var mesh = r.GetComponent<MeshFilter>()?.sharedMesh;
                if (mesh == null) continue;
                var go = new GameObject("rebond") { hideFlags = HideFlags.HideAndDontSave, layer = Calque };
                go.transform.SetPositionAndRotation(r.transform.position, r.transform.rotation);
                go.transform.localScale = r.transform.lossyScale;
                var c = go.AddComponent<MeshCollider>();
                c.sharedMesh = mesh;
                temporaires.Add(go);
                var m = r.sharedMaterial;
                float em = m != null && m.HasProperty("_Emission") ? m.GetFloat("_Emission") : 0f;
                faces[c] = (r, mesh.colors, mesh.triangles, em);
            }
            Physics.SyncTransforms();

            var lightmaps = new Texture2D[LightmapSettings.lightmaps.Length];
            try
            {
                var positions = sondes.positions;
                var cuites = sondes.bakedProbes;
                float dw = 4f * Mathf.PI / Rayons;
                var dirs = new Vector3[Rayons];
                for (int k = 0; k < Rayons; k++)
                {
                    float y = 1f - 2f * (k + 0.5f) / Rayons, rr = Mathf.Sqrt(1f - y * y), a = k * 2.39996f;
                    dirs[k] = new Vector3(Mathf.Cos(a) * rr, y, Mathf.Sin(a) * rr);
                }
                for (int i = 0; i < positions.Length; i++)
                {
                    if (i % 100 == 0 && EditorUtility.DisplayCancelableProgressBar("Plouf", "Lumière rebondie des sondes", (float)i / positions.Length)) break;
                    var rebond = new SphericalHarmonicsL2();
                    foreach (var d in dirs)
                    {
                        if (!Physics.Raycast(positions[i], d, out var h, 600f, 1 << Calque, QueryTriggerInteraction.Ignore)) continue;
                        if (!faces.TryGetValue(h.collider, out var f)) continue;
                        var b = h.barycentricCoordinate;
                        int t = h.triangleIndex * 3;
                        var vc = f.couleurs.Length > 0
                            ? f.couleurs[f.triangles[t]] * b.x + f.couleurs[f.triangles[t + 1]] * b.y + f.couleurs[f.triangles[t + 2]] * b.z
                            : Color.white;
                        var lm = Lire(lightmaps, f.rendu.lightmapIndex).GetPixelBilinear(h.lightmapCoord.x, h.lightmapCoord.y);
                        var albedo = vc.linear;
                        float e = vc.a * f.emission;
                        var lumiere = new Color(albedo.r * (lm.r + e), albedo.g * (lm.g + e), albedo.b * (lm.b + e));
                        // AddDirectionalLight(vers la lumière, ...) donne 2 x intensité face à elle : d'où le 0,5
                        rebond.AddDirectionalLight(-d, lumiere, dw / Mathf.PI * 0.5f);
                    }
                    // seulement ce qui manque : là où la sonde est déjà bien éclairée (canal, lampes), le rebond ajouté
                    // aplatissait et délavait les coureurs ; dans l'ombre de la cuvette (0,2 contre 3,6), il passe presque entier
                    float lr = Luminance(rebond), lc = Luminance(cuites[i]);
                    if (lr > 1e-4f) cuites[i] += rebond * Mathf.Clamp01((lr - lc) / lr);
                }
                sondes.bakedProbes = cuites;
                EditorUtility.SetDirty(sondes);
                AssetDatabase.SaveAssets();
                Debug.Log($"Plouf : lumière rebondie ajoutée à {positions.Length} sondes");
            }
            finally
            {
                EditorUtility.ClearProgressBar();
                foreach (var go in temporaires) Object.DestroyImmediate(go);
                foreach (var t in lightmaps) if (t != null) Object.DestroyImmediate(t);
            }
        }

        // luminance moyenne d'une sonde (terme constant)
        static float Luminance(SphericalHarmonicsL2 sh) => 0.2126f * sh[0, 0] + 0.7152f * sh[1, 0] + 0.0722f * sh[2, 0];

        // lightmap lue en mémoire (linéaire, HDR) : passe par une texture de rendu, les lightmaps ne sont pas lisibles
        static Texture2D Lire(Texture2D[] cache, int index)
        {
            if (cache[index] != null) return cache[index];
            var src = LightmapSettings.lightmaps[index].lightmapColor;
            var rt = RenderTexture.GetTemporary(src.width, src.height, 0, RenderTextureFormat.ARGBFloat, RenderTextureReadWrite.Linear);
            Graphics.Blit(src, rt);
            var avant = RenderTexture.active;
            RenderTexture.active = rt;
            var t = new Texture2D(src.width, src.height, TextureFormat.RGBAFloat, false, true);
            t.ReadPixels(new Rect(0, 0, src.width, src.height), 0, 0);
            t.Apply();
            RenderTexture.active = avant;
            RenderTexture.ReleaseTemporary(rt);
            return cache[index] = t;
        }
    }
}
