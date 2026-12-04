using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Plouf.Editeur
{
    /// <summary>
    /// Export WebGL à héberger en ligne (itch.io, GitHub Pages, un VPS...) pour faire tester le jeu.
    /// Menu Plouf > Exporter la version web (en ligne). Sortie : Builds/VolcanPlouf-web/ et Builds/VolcanPlouf-web.zip.
    /// - compression gzip avec décompression de secours : ça marche sur n'importe quel hébergeur, sans réglage du serveur ;
    /// - page PloufEnLigne : le jeu en 16:9 au centre de la fenêtre, barre de chargement, aide des touches, plein écran.
    /// Les réglages WebGL du projet (ceux de la borne) sont remis comme avant à la fin.
    /// </summary>
    public static class ExportWeb
    {
        public const string Dossier = "Builds/VolcanPlouf-web";

        [MenuItem("Plouf/Exporter la version web (en ligne)")]
        public static void Exporter()
        {
            string dossier = Path.GetFullPath(Path.Combine(Application.dataPath, "..", Dossier));
            string modele = PlayerSettings.WebGL.template;
            var compression = PlayerSettings.WebGL.compressionFormat;
            bool secours = PlayerSettings.WebGL.decompressionFallback;
            try
            {
                PlayerSettings.WebGL.template = "PROJECT:PloufEnLigne";
                PlayerSettings.WebGL.compressionFormat = WebGLCompressionFormat.Gzip;
                PlayerSettings.WebGL.decompressionFallback = true;
                if (Directory.Exists(dossier)) Directory.Delete(dossier, true);

                var rapport = BuildPipeline.BuildPlayer(new BuildPlayerOptions
                {
                    scenes = ConstructeurScene.Chemins,   // tous les circuits (on en change sur l'écran titre)
                    locationPathName = dossier,
                    target = BuildTarget.WebGL,
                    options = BuildOptions.None
                });
                var r = rapport.summary;
                Debug.Log($"Plouf : export web {r.result}, {r.totalSize / 1048576f:0} Mo, {r.totalTime.TotalMinutes:0.0} min -> {dossier}");
                if (r.result != BuildResult.Succeeded) return;

                // une archive prête à envoyer (itch.io demande un .zip avec index.html à la racine)
                string zip = dossier + ".zip";
                if (File.Exists(zip)) File.Delete(zip);
                System.IO.Compression.ZipFile.CreateFromDirectory(dossier, zip);
                Debug.Log($"Plouf : archive {zip}");
            }
            finally
            {
                PlayerSettings.WebGL.template = modele;
                PlayerSettings.WebGL.compressionFormat = compression;
                PlayerSettings.WebGL.decompressionFallback = secours;
                AssetDatabase.SaveAssets();   // sinon ProjectSettings.asset garde les réglages de l'export sur le disque
            }
        }
    }
}
