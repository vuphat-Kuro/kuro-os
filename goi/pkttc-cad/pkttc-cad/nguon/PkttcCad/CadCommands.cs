using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using Autodesk.AutoCAD.ApplicationServices;
using Autodesk.AutoCAD.Colors;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.EditorInput;
using Autodesk.AutoCAD.GraphicsInterface;
using Autodesk.AutoCAD.Runtime;
using AcadApp = Autodesk.AutoCAD.ApplicationServices.Core.Application;
using DbViewport = Autodesk.AutoCAD.DatabaseServices.Viewport;

namespace Pkttc.Cad
{
    public class CadCommands
    {
        private static LineWeight MapLineWeight(double mm)
        {
            if (mm <= 0.09) return LineWeight.LineWeight009;
            if (mm <= 0.13) return LineWeight.LineWeight013;
            if (mm <= 0.15) return LineWeight.LineWeight015;
            if (mm <= 0.18) return LineWeight.LineWeight018;
            if (mm <= 0.20) return LineWeight.LineWeight020;
            if (mm <= 0.25) return LineWeight.LineWeight025;
            if (mm <= 0.30) return LineWeight.LineWeight030;
            if (mm <= 0.35) return LineWeight.LineWeight035;
            if (mm <= 0.40) return LineWeight.LineWeight040;
            if (mm <= 0.50) return LineWeight.LineWeight050;
            if (mm <= 0.60) return LineWeight.LineWeight060;
            if (mm <= 0.70) return LineWeight.LineWeight070;
            return LineWeight.ByLineWeightDefault;
        }

        private static string GetRuntimeTag()
        {
#if NET8_0_OR_GREATER
            return "Win_net8 (.NET 8.0)";
#else
            return "Win_net48 (.NET Framework 4.8)";
#endif
        }

        private static ObjectId EnsureLinetype(Database db, Transaction tr, LinetypeTable ltt, string ltName)
        {
            if (string.IsNullOrEmpty(ltName) || string.Equals(ltName, "Continuous", StringComparison.OrdinalIgnoreCase))
            {
                return ltt["Continuous"];
            }
            if (ltt.Has(ltName))
            {
                return ltt[ltName];
            }

            string linPath = Path.Combine(StandardConfig.SharedDir, "Templates", "PT-LINETYPES.lin");
            if (File.Exists(linPath))
            {
                try
                {
                    db.LoadLineTypeFile(ltName, linPath);
                }
                catch
                {
                }
            }
            if (!ltt.Has(ltName))
            {
                try
                {
                    db.LoadLineTypeFile(ltName, "acadiso.lin");
                }
                catch
                {
                }
            }
            return ltt.Has(ltName) ? ltt[ltName] : ltt["Continuous"];
        }

        private static ObjectId EnsureSingleLayer(Database db, Transaction tr, LayerTable lt, LinetypeTable ltt, LayerSpec spec)
        {
            ObjectId ltId = EnsureLinetype(db, tr, ltt, spec.Linetype);
            LayerTableRecord ltr;
            if (lt.Has(spec.Name))
            {
                ltr = (LayerTableRecord)tr.GetObject(lt[spec.Name], OpenMode.ForWrite);
            }
            else
            {
                if (!lt.IsWriteEnabled) lt.UpgradeOpen();
                ltr = new LayerTableRecord();
                ltr.Name = spec.Name;
                lt.Add(ltr);
                tr.AddNewlyCreatedDBObject(ltr, true);
            }
            short aci = (short)((spec.AciColor >= 1 && spec.AciColor <= 255) ? spec.AciColor : 7);
            ltr.Color = Color.FromColorIndex(ColorMethod.ByAci, aci);
            ltr.LinetypeObjectId = ltId;
            ltr.LineWeight = MapLineWeight(spec.LineweightMm);
            ltr.IsPlottable = spec.Plottable;
            return ltr.ObjectId;
        }

        private static ObjectId EnsureTextStyle(Transaction tr, TextStyleTable tst, TextStyleSpec ts)
        {
            TextStyleTableRecord tstr;
            // Chuan cu dung "Arial Unicode MS*": doi TEN style cu sang ten Arial (doi tuong dung style do tu theo), roi chinh font ben duoi
            string legacy = ts.Name.StartsWith("Arial", StringComparison.OrdinalIgnoreCase)
                ? "Arial Unicode MS" + ts.Name.Substring(5) : null;
            if (!tst.Has(ts.Name) && legacy != null && tst.Has(legacy))
            {
                TextStyleTableRecord old = (TextStyleTableRecord)tr.GetObject(tst[legacy], OpenMode.ForWrite);
                old.Name = ts.Name;
            }
            if (tst.Has(ts.Name))
            {
                tstr = (TextStyleTableRecord)tr.GetObject(tst[ts.Name], OpenMode.ForWrite);
            }
            else
            {
                if (!tst.IsWriteEnabled) tst.UpgradeOpen();
                tstr = new TextStyleTableRecord();
                tstr.Name = ts.Name;
                tst.Add(tstr);
                tr.AddNewlyCreatedDBObject(tstr, true);
            }

            tstr.TextSize = 0.0;
            tstr.ObliquingAngle = 0.0;
            tstr.XScale = ts.WidthFactor > 0.01 ? ts.WidthFactor : 0.90;

            if (!string.IsNullOrEmpty(ts.FontFile) && ts.FontFile.EndsWith(".shx", StringComparison.OrdinalIgnoreCase))
            {
                tstr.FileName = ts.FontFile;
                tstr.BigFontFileName = "";
            }
            else
            {
                tstr.FileName = string.IsNullOrEmpty(ts.FontFile) ? (ts.Bold ? "arialbd.ttf" : "arial.ttf") : ts.FontFile;
                tstr.BigFontFileName = "";
                tstr.Font = new FontDescriptor("Arial", ts.Bold, false, 0, 0);
            }
            return tstr.ObjectId;
        }

        private static ObjectId EnsureDimStyle(Transaction tr, DimStyleTable dst, ObjectId txStyleId, string name, double scaleVal, double txtMm, int decVal)
        {
            DimStyleTableRecord dsr;
            if (dst.Has(name))
            {
                dsr = (DimStyleTableRecord)tr.GetObject(dst[name], OpenMode.ForWrite);
            }
            else
            {
                if (!dst.IsWriteEnabled) dst.UpgradeOpen();
                dsr = new DimStyleTableRecord();
                dsr.Name = name;
                dst.Add(dsr);
                tr.AddNewlyCreatedDBObject(dsr, true);
            }

            bool isCompact = Math.Abs(txtMm - 2.0) < 0.05;
            dsr.Dimscale = scaleVal;
            dsr.Dimlfac = 1.0;
            dsr.Dimdec = decVal;
            dsr.Dimtxt = txtMm;
            dsr.Dimasz = isCompact ? 1.25 : 1.5;
            dsr.Dimexe = isCompact ? 0.6 : 0.8;
            dsr.Dimexo = 0.8;
            dsr.Dimgap = isCompact ? 0.5 : 0.6;
            dsr.Dimtad = 1;
            dsr.Dimtih = false;
            dsr.Dimtoh = false;
            if (!txStyleId.IsNull) dsr.Dimtxsty = txStyleId;
            dsr.Dimclrd = Color.FromColorIndex(ColorMethod.ByLayer, 256);
            dsr.Dimclre = Color.FromColorIndex(ColorMethod.ByLayer, 256);
            dsr.Dimclrt = Color.FromColorIndex(ColorMethod.ByAci, 3);
            dsr.Dimlunit = 2;
            dsr.Dimdsep = '.';
            return dsr.ObjectId;
        }

        private static bool IsWildcardMatch(string input, string[] prefixes)
        {
            foreach (string p in prefixes)
            {
                if (input.StartsWith(p, StringComparison.OrdinalIgnoreCase)) return true;
            }
            return false;
        }

        private static string GetAcadXDataFont(TextStyleTableRecord tstr)
        {
            try
            {
                ResultBuffer rb = tstr.GetXDataForApplication("ACAD");
                if (rb != null)
                {
                    foreach (TypedValue tv in rb)
                    {
                        if (tv.TypeCode == (int)DxfCode.ExtendedDataAsciiString && tv.Value != null)
                        {
                            return tv.Value.ToString();
                        }
                    }
                }
            }
            catch
            {
            }
            return "";
        }

        private static bool IsLegacyStyle(string styleName, string fontFile, string typeFace, string xdataFont)
        {
            string s = (styleName ?? "").Trim().ToUpperInvariant();
            string f = (fontFile ?? "").Trim().ToUpperInvariant();
            string tf = (typeFace ?? "").Trim().ToUpperInvariant();
            string xd = (xdataFont ?? "").Trim().ToUpperInvariant();
            string primary = !string.IsNullOrEmpty(f) ? f : (!string.IsNullOrEmpty(tf) ? tf : xd);

            if (primary.Contains("UNICODE") || primary.Contains("ARIALUNI") || primary.Contains("UV-ABC") ||
                primary.Contains("VN_UNI") || primary.Contains("3T-UNICODE") || primary.Contains("VNSIMPLEU") ||
                primary.Contains("VNROMANDU") || primary.Contains("VNTXTU") || primary.Contains("VNITALICU") ||
                primary.Contains("BE VIETNAM") || primary.Contains("SEGOE UI") ||
                primary == "ARIAL" || primary == "ARIAL.TTF" || primary == "ARIALBD.TTF" || primary == "ARIALI.TTF" || primary == "ARIALBI.TTF")
            {
                return false;
            }

            string[] legacyFontPrefixes = new string[] { ".VN", "VN", "VNI", "VH", "VAH", "3TU", "VK", "TCVN" };
            if (IsWildcardMatch(primary, legacyFontPrefixes) ||
                string.Equals(primary, "KT.SHX", StringComparison.OrdinalIgnoreCase) ||
                string.Equals(primary, "KT", StringComparison.OrdinalIgnoreCase))
            {
                return true;
            }

            if (string.IsNullOrEmpty(primary))
            {
                string[] legacyStylePrefixes = new string[] { ".VN", "VN", "VNI", "VH", "VAH", "2_VN", "KT" };
                if (IsWildcardMatch(s, legacyStylePrefixes) || s.Contains("VNARIAL") || s.Contains("VNAVAN") || s.Contains("HELVETIN") ||
                    s == "AIN" || s == "T" || s == "H" || s == "TH" || s == "IN")
                {
                    return true;
                }
            }

            return false;
        }

        private static bool IsStandardDimStyle(string name)
        {
            if (string.IsNullOrEmpty(name)) return false;
            string u = name.Trim().ToUpperInvariant();
            if (u.StartsWith("DA3-") || u.StartsWith("DM") || u.StartsWith("D-ANG-")) return true;
            if (u.Length >= 2 && u[0] == 'D' && char.IsDigit(u[1])) return true;
            return false;
        }

        [CommandMethod("PKCAD_ABOUT")]
        [CommandMethod("PTCAD_ABOUT")]
        public void CmdAbout()
        {
            Document doc = AcadApp.DocumentManager.MdiActiveDocument;
            if (doc == null) return;
            Editor ed = doc.Editor;
            StandardConfig.EnsureLoaded();

            string appData = Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData);
            string texthubBundle = Path.Combine(appData, "Autodesk", "ApplicationPlugins", "PKTTC.TextHub.bundle");
            bool hasTextHub = Directory.Exists(texthubBundle);
            string acadVer = Convert.ToString(AcadApp.GetSystemVariable("ACADVER"), CultureInfo.InvariantCulture);

            ed.WriteMessage("\n======================================================================");
            ed.WriteMessage(string.Format("\n PKTTC CAD STANDARD PLUGIN | Phien ban: {0}", StandardConfig.Version));
            ed.WriteMessage(string.Format("\n Nhanh .NET dang nap : {0}", GetRuntimeTag()));
            ed.WriteMessage(string.Format("\n AutoCAD ACADVER      : {0}", acadVer));
            ed.WriteMessage(string.Format("\n Thu muc Bundle       : {0}", StandardConfig.BundleRoot));
            ed.WriteMessage(string.Format("\n Cau hinh PT-CAD      : {0} Master Layers | {1} TextStyles Unicode",
                StandardConfig.Layers.Count, StandardConfig.TextStyles.Count));
            ed.WriteMessage(string.Format("\n PKTTC.TextHub.bundle : {0}", hasTextHub ? "Da cai (tuong thich song song)" : "Chua cai"));
            ed.WriteMessage("\n Lenh .NET chinh      : PKCAD_INIT, PKCAD_AUDIT, PKCAD_FIX_VPORT, PKCAD_DIM_OVERRIDES, PKCAD_RELOAD, PKCAD_CHECK_UPDATE");
            ed.WriteMessage("\n Bo LISP (83 tep)     : 111, ??, SDS, DF, DFF, UP, SUP, SL, CLL, CLEL, STT, STT2, VFC, RTL...");
            ed.WriteMessage("\n======================================================================\n");
        }

        [CommandMethod("PKCAD_INIT")]
        [CommandMethod("PTCAD_INIT")]
        public void CmdInit()
        {
            Document doc = AcadApp.DocumentManager.MdiActiveDocument;
            if (doc == null) return;
            Editor ed = doc.Editor;
            StandardConfig.EnsureLoaded();

            // Doc chuoi thay vi tu khoa: "mm" va "m" trung tien to nen GetKeywords tu choi "m" (Invalid option keyword)
            PromptStringOptions pso = new PromptStringOptions("\nChon don vi ban ve [mm/m] <mm>: ");
            pso.AllowSpaces = false;
            PromptResult pr = ed.GetString(pso);
            if (pr.Status != PromptStatus.OK) return;
            string unit = (pr.StringResult ?? "").Trim().ToLowerInvariant();
            if (unit.Length > 0 && unit != "mm" && unit != "m")
            {
                ed.WriteMessage("\n[PKTTC] Don vi khong hop le: chi nhan mm hoac m. Chua khoi tao.");
                return;
            }
            bool isMeters = unit == "m";

            Database db = doc.Database;
            int layCount = 0;
            int styCount = 0;

            using (DocumentLock dlock = doc.LockDocument())
            using (Transaction tr = db.TransactionManager.StartTransaction())
            {
                LayerTable lt = (LayerTable)tr.GetObject(db.LayerTableId, OpenMode.ForRead);
                LinetypeTable ltt = (LinetypeTable)tr.GetObject(db.LinetypeTableId, OpenMode.ForRead);
                foreach (LayerSpec ls in StandardConfig.Layers)
                {
                    EnsureSingleLayer(db, tr, lt, ltt, ls);
                    layCount++;
                }

                TextStyleTable tst = (TextStyleTable)tr.GetObject(db.TextStyleTableId, OpenMode.ForRead);
                ObjectId arialId = ObjectId.Null, arial20Id = ObjectId.Null;
                foreach (TextStyleSpec ts in StandardConfig.TextStyles)
                {
                    ObjectId sid = EnsureTextStyle(tr, tst, ts);
                    if (string.Equals(ts.Name, "Arial", StringComparison.OrdinalIgnoreCase)) arialId = sid;
                    else if (string.Equals(ts.Name, "Arial-20", StringComparison.OrdinalIgnoreCase)) arial20Id = sid;
                    styCount++;
                }

                DimStyleTable dst = (DimStyleTable)tr.GetObject(db.DimStyleTableId, OpenMode.ForRead);
                ObjectId d50Id = EnsureDimStyle(tr, dst, arialId, "D50", 50.0, 2.5, 0);
                EnsureDimStyle(tr, dst, arial20Id, "DA3-50", 50.0, 2.0, 0);
                ObjectId dm500Id = EnsureDimStyle(tr, dst, arialId, "DM500", 0.50, 2.5, 2);

                db.Dimstyle = isMeters ? dm500Id : d50Id;
                if (!arialId.IsNull) db.Textstyle = arialId;
                db.Ltscale = 1.0;
                db.Psltscale = true;
                db.Celtscale = 1.0;
                db.Insunits = isMeters ? UnitsValue.Meters : UnitsValue.Millimeters;

                tr.Commit();
            }

            try
            {
                AcadApp.SetSystemVariable("CECOLOR", "BYLAYER");
                AcadApp.SetSystemVariable("CELTYPE", "BYLAYER");
                AcadApp.SetSystemVariable("CELWEIGHT", -1);
                AcadApp.SetSystemVariable("LTSCALE", 1.0);
                AcadApp.SetSystemVariable("PSLTSCALE", 1);
                AcadApp.SetSystemVariable("MSLTSCALE", 1);
                AcadApp.SetSystemVariable("DIMSCALE", isMeters ? 0.5 : 50.0);
            }
            catch
            {
            }

            ed.WriteMessage(string.Format("\nPKCAD_INIT|LAY={0}|STY={1}|UNIT={2}|LTS=1.0,1,1\n",
                layCount, styCount, isMeters ? "m(6)" : "mm(4)"));
        }

        [CommandMethod("PKCAD_AUDIT")]
        [CommandMethod("PTCAD_AUDIT")]
        public void CmdAudit()
        {
            Document doc = AcadApp.DocumentManager.MdiActiveDocument;
            if (doc == null) return;
            Editor ed = doc.Editor;
            StandardConfig.EnsureLoaded();
            Database db = doc.Database;

            int layTotal = 0;
            int ptLayersReady = 0;
            int styPt5 = 0;
            int entTotal = 0;
            int byColor = 0;
            int byLw = 0;
            int textTotal = 0;
            int textLegacy = 0;
            int dimTotal = 0;
            int dimStd = 0;
            int dimOverride = 0;
            int vpTotal = 0;
            int vpLocked = 0;
            int vpNoplot = 0;
            int vpOnPtLayer = 0;
            int xrefTotal = 0;
            int xrefAbs = 0;

            HashSet<string> usedLayers = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            HashSet<string> std5Set = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (TextStyleSpec ts in StandardConfig.TextStyles) std5Set.Add(ts.Name);

            Dictionary<ObjectId, bool> styleIsStd5 = new Dictionary<ObjectId, bool>();
            Dictionary<ObjectId, bool> styleIsLegacy = new Dictionary<ObjectId, bool>();
            Dictionary<ObjectId, bool> layerIsNoPlot = new Dictionary<ObjectId, bool>();
            Dictionary<ObjectId, string> layerNameById = new Dictionary<ObjectId, string>();

            using (Transaction tr = db.TransactionManager.StartTransaction())
            {
                LayerTable lt = (LayerTable)tr.GetObject(db.LayerTableId, OpenMode.ForRead);
                foreach (ObjectId lid in lt)
                {
                    LayerTableRecord ltr = (LayerTableRecord)tr.GetObject(lid, OpenMode.ForRead);
                    if (!string.Equals(ltr.Name, "0", StringComparison.OrdinalIgnoreCase))
                    {
                        layTotal++;
                    }
                    if (StandardConfig.MasterLayerNames.Contains(ltr.Name))
                    {
                        ptLayersReady++;
                    }
                    bool np = !ltr.IsPlottable ||
                              string.Equals(ltr.Name, "GN-VPORT-NP", StringComparison.OrdinalIgnoreCase) ||
                              string.Equals(ltr.Name, "DEFPOINTS", StringComparison.OrdinalIgnoreCase);
                    layerIsNoPlot[lid] = np;
                    layerNameById[lid] = ltr.Name;
                }

                TextStyleTable tst = (TextStyleTable)tr.GetObject(db.TextStyleTableId, OpenMode.ForRead);
                foreach (ObjectId sid in tst)
                {
                    TextStyleTableRecord tstr = (TextStyleTableRecord)tr.GetObject(sid, OpenMode.ForRead);
                    bool isS5 = std5Set.Contains(tstr.Name);
                    styleIsStd5[sid] = isS5;
                    if (isS5) styPt5++;
                    string tf = "";
                    try { tf = tstr.Font.TypeFace ?? ""; } catch { }
                    string xd = GetAcadXDataFont(tstr);
                    styleIsLegacy[sid] = !isS5 && IsLegacyStyle(tstr.Name, tstr.FileName, tf, xd);
                }

                BlockTable bt = (BlockTable)tr.GetObject(db.BlockTableId, OpenMode.ForRead);
                foreach (ObjectId btrId in bt)
                {
                    BlockTableRecord btr = (BlockTableRecord)tr.GetObject(btrId, OpenMode.ForRead);
                    if (btr.IsFromExternalReference)
                    {
                        xrefTotal++;
                        if (!string.IsNullOrEmpty(btr.PathName) && Path.IsPathRooted(btr.PathName))
                        {
                            xrefAbs++;
                        }
                        continue;
                    }
                    if (!btr.IsLayout) continue;

                    bool isPaperLayout = !string.Equals(btr.Name, BlockTableRecord.ModelSpace, StringComparison.OrdinalIgnoreCase);
                    int vpInLayoutIdx = 0;

                    foreach (ObjectId entId in btr)
                    {
                        Entity ent = tr.GetObject(entId, OpenMode.ForRead) as Entity;
                        if (ent == null) continue;

                        entTotal++;
                        if (ent.ColorIndex == 256) byColor++;
                        if (ent.LineWeight == LineWeight.ByLayer) byLw++;

                        string lname;
                        if (!layerNameById.TryGetValue(ent.LayerId, out lname)) lname = ent.Layer;
                        usedLayers.Add(lname);

                        if (ent is DBText)
                        {
                            textTotal++;
                            DBText t = (DBText)ent;
                            bool leg;
                            if (styleIsLegacy.TryGetValue(t.TextStyleId, out leg) && leg) textLegacy++;
                        }
                        else if (ent is MText)
                        {
                            textTotal++;
                            MText mt = (MText)ent;
                            bool leg;
                            if (styleIsLegacy.TryGetValue(mt.TextStyleId, out leg) && leg) textLegacy++;
                        }
                        else if (ent is Dimension)
                        {
                            dimTotal++;
                            Dimension d = (Dimension)ent;
                            if (IsStandardDimStyle(d.DimensionStyleName)) dimStd++;
                            string dt = d.DimensionText ?? "";
                            if (dt.Length > 0 && dt.IndexOf("<>", StringComparison.Ordinal) < 0) dimOverride++;
                        }
                        else if (ent is DbViewport)
                        {
                            DbViewport vp = (DbViewport)ent;
                            bool isOverallVp = (vp.Number == 1) || (isPaperLayout && vpInLayoutIdx == 0);
                            vpInLayoutIdx++;
                            if (isPaperLayout && !isOverallVp)
                            {
                                vpTotal++;
                                if (vp.Locked) vpLocked++;
                                bool np;
                                if (layerIsNoPlot.TryGetValue(vp.LayerId, out np) && np) vpNoplot++;
                                if (string.Equals(lname, "GN-VPORT-NP", StringComparison.OrdinalIgnoreCase)) vpOnPtLayer++;
                            }
                        }
                    }
                }
                tr.Commit();
            }

            int layPtUsed = 0;
            foreach (string u in usedLayers)
            {
                if (StandardConfig.MasterLayerNames.Contains(u)) layPtUsed++;
            }
            int mslt = 0;
            try { mslt = Convert.ToInt32(AcadApp.GetSystemVariable("MSLTSCALE"), CultureInfo.InvariantCulture); } catch { }

            ed.WriteMessage(string.Format(CultureInfo.InvariantCulture,
                "\nPKCAD_AUDIT_SUMMARY|ENT={0}|BYCOL={1}|BYLW={2}|LAY_USED={3}/{4}|PT_LAY_USED={5}|PT_LAY_TBL={6}|STY5={7}/5|TXT={8}|TXT_LEG={9}|DIM={10}|DIM_STD={11}|DIM_OVR={12}|VP={13}|VP_LOCK={14}|VP_NP={15}|VP_GN={16}|XREF={17}|XREF_ABS={18}|INS={19}|LTS={20:0.##},{21},{22}\n",
                entTotal, byColor, byLw, usedLayers.Count, layTotal, layPtUsed, ptLayersReady,
                styPt5, textTotal, textLegacy, dimTotal, dimStd, dimOverride,
                vpTotal, vpLocked, vpNoplot, vpOnPtLayer, xrefTotal, xrefAbs,
                (int)db.Insunits, db.Ltscale, db.Psltscale ? 1 : 0, mslt));
        }

        [CommandMethod("PKCAD_FIX_VPORT")]
        [CommandMethod("PTCAD_FIX_VPORT")]
        public void CmdFixVport()
        {
            Document doc = AcadApp.DocumentManager.MdiActiveDocument;
            if (doc == null) return;
            Editor ed = doc.Editor;
            StandardConfig.EnsureLoaded();
            Database db = doc.Database;

            int vpTotal = 0;
            int vpFixed = 0;
            int vpLocked = 0;

            LayerSpec targetSpec = null;
            foreach (LayerSpec ls in StandardConfig.Layers)
            {
                if (string.Equals(ls.Name, "GN-VPORT-NP", StringComparison.OrdinalIgnoreCase))
                {
                    targetSpec = ls;
                    break;
                }
            }
            if (targetSpec == null)
            {
                targetSpec = new LayerSpec
                {
                    Name = "GN-VPORT-NP",
                    AciColor = 6,
                    Linetype = "Continuous",
                    LineweightMm = 0.13,
                    Plottable = false
                };
            }

            using (DocumentLock dlock = doc.LockDocument())
            using (Transaction tr = db.TransactionManager.StartTransaction())
            {
                LayerTable lt = (LayerTable)tr.GetObject(db.LayerTableId, OpenMode.ForRead);
                LinetypeTable ltt = (LinetypeTable)tr.GetObject(db.LinetypeTableId, OpenMode.ForRead);
                ObjectId targetLayerId = EnsureSingleLayer(db, tr, lt, ltt, targetSpec);

                LayerTableRecord targetLtr = (LayerTableRecord)tr.GetObject(targetLayerId, OpenMode.ForWrite);
                bool targetWasLocked = targetLtr.IsLocked;
                if (targetWasLocked) targetLtr.IsLocked = false;

                List<ObjectId> relockLayers = new List<ObjectId>();
                HashSet<ObjectId> unlockedSet = new HashSet<ObjectId>();

                BlockTable bt = (BlockTable)tr.GetObject(db.BlockTableId, OpenMode.ForRead);
                foreach (ObjectId btrId in bt)
                {
                    BlockTableRecord btr = (BlockTableRecord)tr.GetObject(btrId, OpenMode.ForRead);
                    if (!btr.IsLayout || btr.IsFromExternalReference) continue;
                    bool isPaperLayout = !string.Equals(btr.Name, BlockTableRecord.ModelSpace, StringComparison.OrdinalIgnoreCase);
                    if (!isPaperLayout) continue;

                    int vpInLayoutIdx = 0;
                    foreach (ObjectId entId in btr)
                    {
                        Entity ent = tr.GetObject(entId, OpenMode.ForRead) as Entity;
                        DbViewport vp = ent as DbViewport;
                        if (vp == null) continue;
                        bool isOverallVp = (vp.Number == 1) || (vpInLayoutIdx == 0);
                        vpInLayoutIdx++;
                        if (isOverallVp) continue;

                        vpTotal++;
                        LayerTableRecord srcLtr = (LayerTableRecord)tr.GetObject(vp.LayerId, OpenMode.ForRead);
                        if (srcLtr.IsLocked && !unlockedSet.Contains(vp.LayerId))
                        {
                            srcLtr.UpgradeOpen();
                            srcLtr.IsLocked = false;
                            unlockedSet.Add(vp.LayerId);
                            relockLayers.Add(vp.LayerId);
                        }

                        vp.UpgradeOpen();
                        vp.LayerId = targetLayerId;
                        vp.Color = Color.FromColorIndex(ColorMethod.ByLayer, 256);
                        vp.LineWeight = LineWeight.ByLayer;
                        vp.Locked = true;
                        vpFixed++;
                        if (vp.Locked) vpLocked++;
                    }
                }

                foreach (ObjectId lid in relockLayers)
                {
                    LayerTableRecord rLtr = (LayerTableRecord)tr.GetObject(lid, OpenMode.ForWrite);
                    rLtr.IsLocked = true;
                }
                if (targetWasLocked)
                {
                    targetLtr.IsLocked = true;
                }

                tr.Commit();
            }

            ed.WriteMessage(string.Format("\nPKCAD_FIX_VPORT|TOTAL={0}|FIXED={1}|LOCKED={2}|LAYER=GN-VPORT-NP\n",
                vpTotal, vpFixed, vpLocked));
        }

        [CommandMethod("PKCAD_DIM_OVERRIDES")]
        [CommandMethod("PTCAD_DIM_OVERRIDES")]
        public void CmdDimOverrides()
        {
            Document doc = AcadApp.DocumentManager.MdiActiveDocument;
            if (doc == null) return;
            Editor ed = doc.Editor;
            Database db = doc.Database;

            int dimTotal = 0;
            int ovrTotal = 0;
            List<string> samples = new List<string>();

            using (Transaction tr = db.TransactionManager.StartTransaction())
            {
                BlockTable bt = (BlockTable)tr.GetObject(db.BlockTableId, OpenMode.ForRead);
                foreach (ObjectId btrId in bt)
                {
                    BlockTableRecord btr = (BlockTableRecord)tr.GetObject(btrId, OpenMode.ForRead);
                    if (!btr.IsLayout || btr.IsFromExternalReference) continue;

                    foreach (ObjectId entId in btr)
                    {
                        Dimension dim = tr.GetObject(entId, OpenMode.ForRead) as Dimension;
                        if (dim == null) continue;

                        dimTotal++;
                        string dt = dim.DimensionText ?? "";
                        if (dt.Length > 0 && dt.IndexOf("<>", StringComparison.Ordinal) < 0)
                        {
                            ovrTotal++;
                            if (samples.Count < 20)
                            {
                                samples.Add(string.Format("  - Handle={0} | Lay={1} | Do={2:0.##} | GhiDe=\"{3}\"",
                                    dim.Handle, dim.Layer, dim.Measurement, dt.Replace("\r", " ").Replace("\n", " ")));
                            }
                        }
                    }
                }
                tr.Commit();
            }

            ed.WriteMessage(string.Format("\nPKCAD_DIM_OVERRIDES|TOTAL_DIM={0}|OVERRIDE_COUNT={1}|POLICY=CHI_BAO_CAO_KHONG_TU_XOA\n",
                dimTotal, ovrTotal));
            foreach (string line in samples)
            {
                ed.WriteMessage("\n" + line);
            }
            if (ovrTotal > samples.Count)
            {
                ed.WriteMessage(string.Format("\n  ... va {0} Dimension Override khac.\n", ovrTotal - samples.Count));
            }
        }

        [CommandMethod("PKCAD_RELOAD")]
        [CommandMethod("PTCAD_RELOAD")]
        public void CmdReload()
        {
            Document doc = AcadApp.DocumentManager.MdiActiveDocument;
            if (doc == null) return;
            Editor ed = doc.Editor;

            StandardConfig.Reload();
            ed.WriteMessage(string.Format("\nPKCAD_RELOAD|VER={0}|LAY={1}|STY={2}|STATUS=JSON_RELOADED\n",
                StandardConfig.Version, StandardConfig.Layers.Count, StandardConfig.TextStyles.Count));

            try
            {
                doc.SendStringToExecute("(if pk:reload-lisp (pk:reload-lisp)) ", true, false, false);
            }
            catch
            {
            }
        }

        private static string FindPayloadVersionPath()
        {
            List<string> candidates = new List<string>();
            try
            {
                string localApp = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
                string srcMarker = Path.Combine(localApp, "PKTTC", "pkttc_cad_source.txt");
                if (File.Exists(srcMarker))
                {
                    string srcDir = File.ReadAllText(srcMarker).Trim();
                    if (!string.IsNullOrEmpty(srcDir))
                    {
                        candidates.Add(Path.Combine(srcDir, "VERSION"));
                    }
                }
            }
            catch
            {
            }

            string kuroRoot = Environment.GetEnvironmentVariable("KURO_ROOT");
            if (!string.IsNullOrEmpty(kuroRoot))
            {
                candidates.Add(Path.Combine(kuroRoot, "goi", "pkttc-cad", "pkttc-cad", "payload", "VERSION"));
                candidates.Add(Path.Combine(kuroRoot, "state", "plugins", "pkttc-cad", "pkttc-cad", "payload", "VERSION"));
            }

            foreach (string c in candidates)
            {
                if (!string.IsNullOrEmpty(c) && File.Exists(c)) return c;
            }
            return null;
        }

        [CommandMethod("PKCAD_CHECK_UPDATE")]
        [CommandMethod("PTCAD_CHECK_UPDATE")]
        public void CmdCheckUpdate()
        {
            Document doc = AcadApp.DocumentManager.MdiActiveDocument;
            if (doc == null) return;
            Editor ed = doc.Editor;
            StandardConfig.EnsureLoaded();

            string installedVer = StandardConfig.Version;
            string kuroVerPath = FindPayloadVersionPath();
            string pkgVer = "(khong tim thay kho nguon Kuro)";
            string state = "UNKNOWN";

            if (!string.IsNullOrEmpty(kuroVerPath) && File.Exists(kuroVerPath))
            {
                pkgVer = File.ReadAllText(kuroVerPath).Trim();
                try
                {
                    Version vInst = new Version(installedVer);
                    Version vPkg = new Version(pkgVer);
                    int cmp = vInst.CompareTo(vPkg);
                    state = cmp < 0 ? "CO_BAN_MOI" : (cmp == 0 ? "MOI_NHAT" : "BAN_CAI_MOI_HON");
                }
                catch
                {
                    state = string.Equals(installedVer, pkgVer, StringComparison.OrdinalIgnoreCase) ? "MOI_NHAT" : "KHAC_PHIEN_BAN";
                }
            }

            ed.WriteMessage(string.Format("\nPKCAD_CHECK_UPDATE|INSTALLED={0}|KURO_PKG={1}|STATE={2}\n",
                installedVer, pkgVer, state));
        }
    }
}
