using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;

#if NET8_0_OR_GREATER
using System.Text.Json;
#else
using System.Web.Script.Serialization;
#endif

namespace Pkttc.Cad
{
    internal sealed class LayerSpec
    {
        public string Name;
        public string Scope;
        public int AciColor;
        public string Linetype;
        public double LineweightMm;
        public bool Plottable;
    }

    internal sealed class TextStyleSpec
    {
        public string Name;
        public string FontFile;
        public bool Bold;
        public double WidthFactor;
        public double PaperHeightMm;
    }

    internal static class StandardConfig
    {
        private static readonly object _sync = new object();
        private static bool _loaded;
        private static string _bundleRoot = "";
        private static string _contentsDir = "";
        private static string _sharedDir = "";
        private static string _version = "1.0.0";
        private static List<LayerSpec> _layers = new List<LayerSpec>();
        private static HashSet<string> _masterLayerNames = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        private static List<TextStyleSpec> _textStyles = new List<TextStyleSpec>();

        public static string BundleRoot
        {
            get { EnsureLoaded(); return _bundleRoot; }
        }

        public static string SharedDir
        {
            get { EnsureLoaded(); return _sharedDir; }
        }

        public static string Version
        {
            get { EnsureLoaded(); return _version; }
        }

        public static IList<LayerSpec> Layers
        {
            get { EnsureLoaded(); return _layers; }
        }

        public static HashSet<string> MasterLayerNames
        {
            get { EnsureLoaded(); return _masterLayerNames; }
        }

        public static IList<TextStyleSpec> TextStyles
        {
            get { EnsureLoaded(); return _textStyles; }
        }

        public static void Reload()
        {
            lock (_sync)
            {
                _loaded = false;
                LoadInternal();
            }
        }

        public static void EnsureLoaded()
        {
            if (_loaded) return;
            lock (_sync)
            {
                if (_loaded) return;
                LoadInternal();
            }
        }

        private static void LoadInternal()
        {
            string dllPath = Assembly.GetExecutingAssembly().Location;
            string branchDir = Path.GetDirectoryName(dllPath) ?? ".";
            string contentsDir = Path.GetDirectoryName(branchDir) ?? branchDir;
            string bundleRoot = Path.GetDirectoryName(contentsDir) ?? contentsDir;

            _contentsDir = contentsDir;
            _bundleRoot = bundleRoot;
            _sharedDir = Path.Combine(contentsDir, "Shared");

            string verFile = Path.Combine(bundleRoot, "VERSION");
            if (File.Exists(verFile))
            {
                string rawVer = File.ReadAllText(verFile).Trim();
                if (!string.IsNullOrEmpty(rawVer)) _version = rawVer;
            }

            List<LayerSpec> parsedLayers = new List<LayerSpec>();
            HashSet<string> parsedLayerSet = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            List<TextStyleSpec> parsedStyles = new List<TextStyleSpec>();

            string jsonPath = Path.Combine(_sharedDir, "pkttc_standard.json");
            if (File.Exists(jsonPath))
            {
                string raw = File.ReadAllText(jsonPath, System.Text.Encoding.UTF8);
#if NET8_0_OR_GREATER
                using (JsonDocument doc = JsonDocument.Parse(raw))
                {
                    JsonElement root = doc.RootElement;
                    JsonElement layersEl;
                    if (root.TryGetProperty("layers", out layersEl) && layersEl.ValueKind == JsonValueKind.Array)
                    {
                        foreach (JsonElement item in layersEl.EnumerateArray())
                        {
                            LayerSpec ls = new LayerSpec();
                            ls.Name = GetStr(item, "name");
                            if (string.IsNullOrEmpty(ls.Name)) continue;
                            ls.Scope = GetStr(item, "scope");
                            ls.AciColor = GetInt(item, "aci_color", 7);
                            ls.Linetype = GetStr(item, "linetype");
                            if (string.IsNullOrEmpty(ls.Linetype)) ls.Linetype = "Continuous";
                            ls.LineweightMm = GetDbl(item, "lineweight_mm", 0.18);
                            ls.Plottable = GetBool(item, "plot", true);
                            parsedLayers.Add(ls);
                            parsedLayerSet.Add(ls.Name);
                        }
                    }
                    JsonElement stylesEl;
                    if (root.TryGetProperty("text_styles", out stylesEl) && stylesEl.ValueKind == JsonValueKind.Array)
                    {
                        foreach (JsonElement item in stylesEl.EnumerateArray())
                        {
                            TextStyleSpec ts = new TextStyleSpec();
                            ts.Name = GetStr(item, "name");
                            if (string.IsNullOrEmpty(ts.Name)) continue;
                            ts.FontFile = GetStr(item, "font_file");
                            ts.Bold = GetBool(item, "bold", false);
                            ts.WidthFactor = GetDbl(item, "width_factor", 0.90);
                            ts.PaperHeightMm = GetDbl(item, "paper_height_mm", 2.5);
                            parsedStyles.Add(ts);
                        }
                    }
                }
#else
                JavaScriptSerializer ser = new JavaScriptSerializer();
                ser.MaxJsonLength = 16 * 1024 * 1024;
                Dictionary<string, object> root = ser.DeserializeObject(raw) as Dictionary<string, object>;
                if (root != null)
                {
                    object layersObj;
                    if (root.TryGetValue("layers", out layersObj) && layersObj is object[])
                    {
                        foreach (object o in (object[])layersObj)
                        {
                            Dictionary<string, object> item = o as Dictionary<string, object>;
                            if (item == null) continue;
                            LayerSpec ls = new LayerSpec();
                            ls.Name = DictStr(item, "name");
                            if (string.IsNullOrEmpty(ls.Name)) continue;
                            ls.Scope = DictStr(item, "scope");
                            ls.AciColor = DictInt(item, "aci_color", 7);
                            ls.Linetype = DictStr(item, "linetype");
                            if (string.IsNullOrEmpty(ls.Linetype)) ls.Linetype = "Continuous";
                            ls.LineweightMm = DictDbl(item, "lineweight_mm", 0.18);
                            ls.Plottable = DictBool(item, "plot", true);
                            parsedLayers.Add(ls);
                            parsedLayerSet.Add(ls.Name);
                        }
                    }
                    object stylesObj;
                    if (root.TryGetValue("text_styles", out stylesObj) && stylesObj is object[])
                    {
                        foreach (object o in (object[])stylesObj)
                        {
                            Dictionary<string, object> item = o as Dictionary<string, object>;
                            if (item == null) continue;
                            TextStyleSpec ts = new TextStyleSpec();
                            ts.Name = DictStr(item, "name");
                            if (string.IsNullOrEmpty(ts.Name)) continue;
                            ts.FontFile = DictStr(item, "font_file");
                            ts.Bold = DictBool(item, "bold", false);
                            ts.WidthFactor = DictDbl(item, "width_factor", 0.90);
                            ts.PaperHeightMm = DictDbl(item, "paper_height_mm", 2.5);
                            parsedStyles.Add(ts);
                        }
                    }
                }
#endif
            }

            if (parsedStyles.Count == 0)
            {
                parsedStyles.Add(new TextStyleSpec { Name = "uv-abc", FontFile = "uv-abc.shx", Bold = false, WidthFactor = 0.75, PaperHeightMm = 2.0 });
                parsedStyles.Add(new TextStyleSpec { Name = "Arial Unicode MS-20", FontFile = "ARIALUNI.ttf", Bold = false, WidthFactor = 0.90, PaperHeightMm = 2.0 });
                parsedStyles.Add(new TextStyleSpec { Name = "Arial Unicode MS", FontFile = "ARIALUNI.ttf", Bold = false, WidthFactor = 0.90, PaperHeightMm = 2.5 });
                parsedStyles.Add(new TextStyleSpec { Name = "Arial Unicode MS-35", FontFile = "ARIALUNI.ttf", Bold = true, WidthFactor = 0.90, PaperHeightMm = 3.5 });
                parsedStyles.Add(new TextStyleSpec { Name = "Arial Unicode MS-50", FontFile = "ARIALUNI.ttf", Bold = true, WidthFactor = 0.90, PaperHeightMm = 5.0 });
            }

            _layers = parsedLayers;
            _masterLayerNames = parsedLayerSet;
            _textStyles = parsedStyles;
            _loaded = true;
        }

#if NET8_0_OR_GREATER
        private static string GetStr(JsonElement el, string key)
        {
            JsonElement v;
            if (el.TryGetProperty(key, out v) && v.ValueKind == JsonValueKind.String)
                return v.GetString() ?? "";
            return "";
        }

        private static int GetInt(JsonElement el, string key, int defVal)
        {
            JsonElement v;
            if (el.TryGetProperty(key, out v) && v.ValueKind == JsonValueKind.Number)
            {
                int i;
                if (v.TryGetInt32(out i)) return i;
            }
            return defVal;
        }

        private static double GetDbl(JsonElement el, string key, double defVal)
        {
            JsonElement v;
            if (el.TryGetProperty(key, out v) && v.ValueKind == JsonValueKind.Number)
                return v.GetDouble();
            return defVal;
        }

        private static bool GetBool(JsonElement el, string key, bool defVal)
        {
            JsonElement v;
            if (el.TryGetProperty(key, out v))
            {
                if (v.ValueKind == JsonValueKind.True) return true;
                if (v.ValueKind == JsonValueKind.False) return false;
            }
            return defVal;
        }
#else
        private static string DictStr(Dictionary<string, object> d, string key)
        {
            object v;
            return (d.TryGetValue(key, out v) && v != null) ? Convert.ToString(v, CultureInfo.InvariantCulture) : "";
        }

        private static int DictInt(Dictionary<string, object> d, string key, int defVal)
        {
            object v;
            if (!d.TryGetValue(key, out v) || v == null) return defVal;
            try { return Convert.ToInt32(v, CultureInfo.InvariantCulture); } catch { return defVal; }
        }

        private static double DictDbl(Dictionary<string, object> d, string key, double defVal)
        {
            object v;
            if (!d.TryGetValue(key, out v) || v == null) return defVal;
            try { return Convert.ToDouble(v, CultureInfo.InvariantCulture); } catch { return defVal; }
        }

        private static bool DictBool(Dictionary<string, object> d, string key, bool defVal)
        {
            object v;
            if (!d.TryGetValue(key, out v) || v == null) return defVal;
            try { return Convert.ToBoolean(v, CultureInfo.InvariantCulture); } catch { return defVal; }
        }
#endif
    }
}
