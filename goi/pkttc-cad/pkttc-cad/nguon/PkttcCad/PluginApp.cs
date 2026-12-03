using System;
using System.IO;
using Autodesk.AutoCAD.ApplicationServices;
using Autodesk.AutoCAD.Runtime;
using AcadApp = Autodesk.AutoCAD.ApplicationServices.Core.Application;

[assembly: ExtensionApplication(typeof(Pkttc.Cad.PluginApp))]
[assembly: CommandClass(typeof(Pkttc.Cad.CadCommands))]

namespace Pkttc.Cad
{
    public class PluginApp : IExtensionApplication
    {
        private static void EnqueueBundleLispLoader(Document doc)
        {
            if (doc == null) return;
            try
            {
                string loader = Path.Combine(StandardConfig.SharedDir, "Lisp", "PKTTC_Loader.lsp");
                if (!File.Exists(loader)) return;
                string loaderLisp = loader.Replace("\\", "/");
                string cmd = string.Format(
                    "(if (not (boundp '*PKTTC_BUNDLE_SHARED*)) (load \"{0}\")) ",
                    loaderLisp);
                doc.SendStringToExecute(cmd, false, false, false);
            }
            catch
            {
            }
        }

        private static void OnDocumentCreated(object sender, DocumentCollectionEventArgs e)
        {
            if (e != null && e.Document != null)
            {
                EnqueueBundleLispLoader(e.Document);
            }
        }

        public void Initialize()
        {
            try
            {
                StandardConfig.EnsureLoaded();
                AcadApp.DocumentManager.DocumentCreated += OnDocumentCreated;
                MenuKttc.Schedule();
                var doc = AcadApp.DocumentManager.MdiActiveDocument;
                if (doc != null)
                {
                    EnqueueBundleLispLoader(doc);
                    if (doc.Editor != null)
                    {
#if NET8_0_OR_GREATER
                        string rt = ".NET 8.0";
#else
                        string rt = ".NET 4.8";
#endif
                        doc.Editor.WriteMessage(
                            string.Format("\n[PKTTC.CAD v{0} | {1}] San sang ({2} Master Layers, {3} TextStyles). Go PKCAD_ABOUT hoac ?? de xem lenh.\n",
                                StandardConfig.Version, rt, StandardConfig.Layers.Count, StandardConfig.TextStyles.Count));
                    }
                }
            }
            catch
            {
                // Bo qua trong moi truong khoi dong chua co Document
            }
        }

        public void Terminate()
        {
            try
            {
                AcadApp.DocumentManager.DocumentCreated -= OnDocumentCreated;
            }
            catch
            {
            }
        }
    }
}
