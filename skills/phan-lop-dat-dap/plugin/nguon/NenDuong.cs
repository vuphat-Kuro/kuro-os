// PKTTC.NenDuong - plugin AutoCAD phan lop dap nen duong (Phong KT-TC Phuong Thanh).
// Vo .NET chi lam 3 viec: thu doi tuong ban ve dang mo, goi loi Python pldd (skill phan-lop-dat-dap), ve ket qua.
// Moi quy tac nghiep vu nam trong loi Python; khong viet lai o day (mot loi, hai vo - GD2-18, DH-90).
// Viet theo C# 5 de bien dich duoc bang csc cua .NET Framework 4.8 (AutoCAD 2020-2024) va dotnet (AutoCAD 2025+).
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Text;
using Autodesk.AutoCAD.ApplicationServices;
using Autodesk.AutoCAD.DatabaseServices;
using Autodesk.AutoCAD.EditorInput;
using Autodesk.AutoCAD.Geometry;
using Autodesk.AutoCAD.Runtime;
using AcApp = Autodesk.AutoCAD.ApplicationServices.Core.Application;

[assembly: CommandClass(typeof(Pkttc.NenDuong.Lenh))]
[assembly: ExtensionApplication(typeof(Pkttc.NenDuong.UngDung))]

namespace Pkttc.NenDuong
{
    public class UngDung : IExtensionApplication
    {
        public const string PHIEN_BAN = "0.1.0";

        public void Initialize()
        {
            try
            {
                Document d = AcApp.DocumentManager.MdiActiveDocument;
                if (d != null)
                    d.Editor.WriteMessage("\nPKTTC Nen duong " + PHIEN_BAN + " da nap. Lenh: PKPL_THIETLAP, PKPL_KIEM, PKPL_TINH, PKPL_XOA, PKPL_XUAT, PKPL_HANGLOAT, PKPL_NHANDANG.");
            }
            catch { }
        }

        public void Terminate() { }
    }

    /// Duong dan Python va loi pldd: Contents/pldd.cfg do cai_plugin.py ghi (python=..., cli=...).
    internal static class CauHinhMay
    {
        public static string Python;
        public static string Cli;

        public static bool Nap(Editor ed)
        {
            string dll = typeof(UngDung).Assembly.Location;
            string cfg = Path.Combine(Path.GetDirectoryName(Path.GetDirectoryName(dll)), "pldd.cfg");
            Python = null; Cli = null;
            if (File.Exists(cfg))
            {
                foreach (string dong in File.ReadAllLines(cfg, Encoding.UTF8))
                {
                    int i = dong.IndexOf('=');
                    if (i <= 0) continue;
                    string k = dong.Substring(0, i).Trim(), v = dong.Substring(i + 1).Trim();
                    if (k == "python") Python = v;
                    if (k == "cli") Cli = v;
                }
            }
            if (string.IsNullOrEmpty(Python) || !File.Exists(Python) || string.IsNullOrEmpty(Cli) || !File.Exists(Cli))
            {
                ed.WriteMessage("\n[PKPL] Chua tim thay Python hoac loi pldd (" + cfg + "). Chay lai: python cai_plugin.py install trong skill phan-lop-dat-dap.");
                return false;
            }
            return true;
        }
    }

    internal static class LoiPython
    {
        /// Chay pldd_cli.py voi doi so; tra ma thoat, gom stdout va stderr.
        public static int Chay(string doiSo, out string ra, out string loi)
        {
            ProcessStartInfo si = new ProcessStartInfo(CauHinhMay.Python, "-X utf8 \"" + CauHinhMay.Cli + "\" " + doiSo);
            si.UseShellExecute = false;
            si.CreateNoWindow = true;
            si.RedirectStandardOutput = true;
            si.RedirectStandardError = true;
            si.StandardOutputEncoding = Encoding.UTF8;
            si.StandardErrorEncoding = Encoding.UTF8;
            si.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
            using (Process p = Process.Start(si))
            {
                System.Threading.Tasks.Task<string> tLoi = p.StandardError.ReadToEndAsync();
                ra = p.StandardOutput.ReadToEnd();
                p.WaitForExit();
                loi = tLoi.Result;
                return p.ExitCode;
            }
        }

        public static string Q(string s) { return "\"" + s + "\""; }
    }

    internal static class CaiDatBanVe
    {
        const string KHOA = "PKTTC_PLDD";

        /// Cau hinh du an va ma nguon gan voi ban ve, luu trong Named Object Dictionary (khong ghi tep canh ban ve).
        public static bool Doc(Database db, out string cauHinh, out string nguon)
        {
            cauHinh = null; nguon = "";
            using (Transaction tr = db.TransactionManager.StartTransaction())
            {
                DBDictionary nod = (DBDictionary)tr.GetObject(db.NamedObjectsDictionaryId, OpenMode.ForRead);
                if (nod.Contains(KHOA))
                {
                    Xrecord x = (Xrecord)tr.GetObject(nod.GetAt(KHOA), OpenMode.ForRead);
                    TypedValue[] v = x.Data.AsArray();
                    if (v.Length > 0) cauHinh = (string)v[0].Value;
                    if (v.Length > 1) nguon = (string)v[1].Value;
                }
                tr.Commit();
            }
            return !string.IsNullOrEmpty(cauHinh);
        }

        public static void Ghi(Database db, string cauHinh, string nguon)
        {
            using (Transaction tr = db.TransactionManager.StartTransaction())
            {
                DBDictionary nod = (DBDictionary)tr.GetObject(db.NamedObjectsDictionaryId, OpenMode.ForWrite);
                Xrecord x;
                if (nod.Contains(KHOA)) x = (Xrecord)tr.GetObject(nod.GetAt(KHOA), OpenMode.ForWrite);
                else { x = new Xrecord(); nod.SetAt(KHOA, x); tr.AddNewlyCreatedDBObject(x, true); }
                x.Data = new ResultBuffer(new TypedValue((int)DxfCode.Text, cauHinh), new TypedValue((int)DxfCode.Text, nguon ?? ""));
                tr.Commit();
            }
        }
    }

    internal static class BanVe
    {
        public const string APP = "PKTTC_PLDD";
        static readonly CultureInfo IC = CultureInfo.InvariantCulture;

        static string So(double d) { return d.ToString("R", IC); }
        static string Sach(string t) { return (t ?? "").Replace('\t', ' ').Replace('\r', ' ').Replace('\n', ' '); }

        /// Xuat doi tuong Model tren cac layer can doc ra tep theo dinh dang pldd/nguon_txt.py. Tra so doi tuong.
        public static int XuatDoiTuong(Database db, HashSet<string> layers, string tep)
        {
            int n = 0;
            using (StreamWriter w = new StreamWriter(tep, false, new UTF8Encoding(false)))
            using (Transaction tr = db.TransactionManager.StartTransaction())
            {
                w.Write("PLDD_DOI_TUONG 1\t" + db.Filename + "\n");
                BlockTable bt = (BlockTable)tr.GetObject(db.BlockTableId, OpenMode.ForRead);
                BlockTableRecord ms = (BlockTableRecord)tr.GetObject(bt[BlockTableRecord.ModelSpace], OpenMode.ForRead);
                foreach (ObjectId id in ms)
                {
                    Entity e = tr.GetObject(id, OpenMode.ForRead) as Entity;
                    if (e == null || !layers.Contains(e.Layer)) continue;
                    if (e is AttributeDefinition) continue;
                    DBText t = e as DBText;
                    MText m = e as MText;
                    Polyline pl = e as Polyline;
                    Line ln = e as Line;
                    Circle ci = e as Circle;
                    if (t != null)
                        w.Write("T\t" + e.Layer + "\t" + So(t.Position.X) + "\t" + So(t.Position.Y) + "\t" + Sach(t.TextString) + "\n");
                    else if (m != null)
                        w.Write("M\t" + e.Layer + "\t" + So(m.Location.X) + "\t" + So(m.Location.Y) + "\t" + Sach(m.Contents) + "\n");
                    else if (pl != null)
                    {
                        StringBuilder sb = new StringBuilder();
                        for (int i = 0; i < pl.NumberOfVertices; i++)
                        {
                            Point2d p = pl.GetPoint2dAt(i);
                            if (i > 0) sb.Append(';');
                            sb.Append(So(p.X)).Append(',').Append(So(p.Y));
                        }
                        w.Write("P\t" + e.Layer + "\t" + (pl.Closed ? "1" : "0") + "\t" + e.ColorIndex.ToString(IC) + "\t" + sb.ToString() + "\n");
                    }
                    else if (ln != null)
                        w.Write("L\t" + e.Layer + "\t" + So(ln.StartPoint.X) + "\t" + So(ln.StartPoint.Y) + "\t" + So(ln.EndPoint.X) + "\t" + So(ln.EndPoint.Y) + "\n");
                    else if (ci != null)
                        w.Write("C\t" + e.Layer + "\t" + So(ci.Center.X) + "\t" + So(ci.Center.Y) + "\n");
                    else continue;
                    n++;
                }
                tr.Commit();
            }
            return n;
        }

        static ObjectId KieuChuArial(Transaction tr, Database db)
        {
            TextStyleTable tst = (TextStyleTable)tr.GetObject(db.TextStyleTableId, OpenMode.ForRead);
            if (tst.Has("Arial")) return tst["Arial"];
            tst.UpgradeOpen();
            TextStyleTableRecord r = new TextStyleTableRecord();
            r.Name = "Arial";
            r.FileName = "arial.ttf";
            r.XScale = 1.0;
            ObjectId id = tst.Add(r);
            tr.AddNewlyCreatedDBObject(r, true);
            return id;
        }

        static void DamBaoRegApp(Transaction tr, Database db)
        {
            RegAppTable rat = (RegAppTable)tr.GetObject(db.RegAppTableId, OpenMode.ForRead);
            if (rat.Has(APP)) return;
            rat.UpgradeOpen();
            RegAppTableRecord r = new RegAppTableRecord();
            r.Name = APP;
            rat.Add(r);
            tr.AddNewlyCreatedDBObject(r, true);
        }

        static void DamBaoLayer(Transaction tr, Database db, string ten, short mau, int net, bool inAn)
        {
            LayerTable lt = (LayerTable)tr.GetObject(db.LayerTableId, OpenMode.ForRead);
            if (lt.Has(ten)) return;
            lt.UpgradeOpen();
            LayerTableRecord r = new LayerTableRecord();
            r.Name = ten;
            r.Color = Autodesk.AutoCAD.Colors.Color.FromColorIndex(Autodesk.AutoCAD.Colors.ColorMethod.ByAci, mau);
            r.LineWeight = (LineWeight)net;
            r.IsPlottable = inAn;
            lt.Add(r);
            tr.AddNewlyCreatedDBObject(r, true);
        }

        /// Khoa trac ngang (coc@ly trinh) cua doi tuong do plugin ve; null neu khong phai.
        public static string Khoa(Entity e)
        {
            ResultBuffer rb = e.GetXDataForApplication(APP);
            if (rb == null) return null;
            TypedValue[] v = rb.AsArray();
            return v.Length > 1 ? (string)v[1].Value : "";
        }

        static Point2d Diem(string s)
        {
            string[] xy = s.Split(',');
            return new Point2d(double.Parse(xy[0], IC), double.Parse(xy[1], IC));
        }

        /// Ve tep lenh (L|P|T) do loi Python ghi. Xoa truoc doi tuong cu cua plugin cung khoa TN va cung layer (ve lai khong chong).
        public static int VeTuTep(Database db, string tep, string hangMuc, out int daXoa)
        {
            string[] dong = File.ReadAllLines(tep, Encoding.ASCII);
            HashSet<string> khoaMoi = new HashSet<string>(), layerMoi = new HashSet<string>();
            foreach (string s in dong)
            {
                string[] a = s.Split('|');
                if (a[0] == "L") layerMoi.Add(a[1]);
                else if (a[0] == "P" && a.Length > 4) khoaMoi.Add(a[4]);
                else if (a[0] == "T" && a.Length > 5) khoaMoi.Add(a[5]);
            }
            int n = 0; daXoa = 0;
            using (Transaction tr = db.TransactionManager.StartTransaction())
            {
                BlockTable bt = (BlockTable)tr.GetObject(db.BlockTableId, OpenMode.ForRead);
                BlockTableRecord ms = (BlockTableRecord)tr.GetObject(bt[BlockTableRecord.ModelSpace], OpenMode.ForWrite);
                foreach (ObjectId id in ms)
                {
                    Entity e = tr.GetObject(id, OpenMode.ForRead) as Entity;
                    if (e == null || !layerMoi.Contains(e.Layer)) continue;
                    string k = Khoa(e);
                    if (k != null && khoaMoi.Contains(k)) { e.UpgradeOpen(); e.Erase(); daXoa++; }
                }
                DamBaoRegApp(tr, db);
                ObjectId arial = KieuChuArial(tr, db);
                foreach (string s in dong)
                {
                    string[] a = s.Split('|');
                    Entity e = null;
                    string khoa = "";
                    if (a[0] == "L")
                    {
                        DamBaoLayer(tr, db, a[1], short.Parse(a[2], IC), int.Parse(a[3], IC), a[4] == "1");
                        continue;
                    }
                    if (a[0] == "P")
                    {
                        Polyline pl = new Polyline();
                        string[] ds = a[3].Split(';');
                        for (int i = 0; i < ds.Length; i++) pl.AddVertexAt(i, Diem(ds[i]), 0, 0, 0);
                        pl.Closed = a[2] == "1";
                        e = pl;
                        if (a.Length > 4) khoa = a[4];
                    }
                    else if (a[0] == "T")
                    {
                        DBText t = new DBText();
                        Point2d p = Diem(a[3]);
                        t.Position = new Point3d(p.X, p.Y, 0);
                        t.Height = double.Parse(a[2], IC);
                        t.TextString = a[4];
                        t.TextStyleId = arial;
                        e = t;
                        if (a.Length > 5) khoa = a[5];
                    }
                    if (e == null) continue;
                    e.SetDatabaseDefaults(db);
                    e.Layer = a[1];
                    e.ColorIndex = 256;
                    ms.AppendEntity(e);
                    tr.AddNewlyCreatedDBObject(e, true);
                    e.XData = new ResultBuffer(new TypedValue((int)DxfCode.ExtendedDataRegAppName, APP),
                        new TypedValue((int)DxfCode.ExtendedDataAsciiString, khoa),
                        new TypedValue((int)DxfCode.ExtendedDataAsciiString, hangMuc),
                        new TypedValue((int)DxfCode.ExtendedDataAsciiString, UngDung.PHIEN_BAN),
                        new TypedValue((int)DxfCode.ExtendedDataAsciiString, DateTime.Now.ToString("yyyy-MM-dd HH:mm", IC)));
                    n++;
                }
                tr.Commit();
            }
            return n;
        }
    }

    public class Lenh
    {
        static Document Doc { get { return AcApp.DocumentManager.MdiActiveDocument; } }

        static void InDong(Editor ed, string ra)
        {
            foreach (string s in ra.Replace("\r", "").Split('\n'))
                if (s.Trim().Length > 0) ed.WriteMessage("\n  " + s);
        }

        static string ThuMucTam()
        {
            string d = Path.Combine(Path.GetTempPath(), "PKTTC_PLDD");
            Directory.CreateDirectory(d);
            return d;
        }

        /// Chuan bi: doc cai dat ban ve, nap Python, xuat doi tuong tren cac layer can. Tra doi so chung cho lenh chay.
        static bool ChuanBi(Editor ed, Database db, out string doiSo)
        {
            doiSo = null;
            string cauHinh, nguon;
            if (!CauHinhMay.Nap(ed)) return false;
            if (!CaiDatBanVe.Doc(db, out cauHinh, out nguon))
            {
                ed.WriteMessage("\n[PKPL] Ban ve chua thiet lap. Chay PKPL_THIETLAP truoc.");
                return false;
            }
            string ra, loi;
            if (LoiPython.Chay("lop-can --cau-hinh " + LoiPython.Q(cauHinh), out ra, out loi) != 0)
            {
                ed.WriteMessage("\n[PKPL] Loi doc cau hinh:"); InDong(ed, loi); return false;
            }
            HashSet<string> layers = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (string s in ra.Replace("\r", "").Split('\n'))
                if (s.StartsWith("LAYER|")) layers.Add(s.Substring(6));
            string tep = Path.Combine(ThuMucTam(), "doi_tuong_" + DateTime.Now.ToString("yyyyMMdd_HHmmss") + ".txt");
            int n = BanVe.XuatDoiTuong(db, layers, tep);
            ed.WriteMessage("\n[PKPL] Da doc " + n + " doi tuong tren " + layers.Count + " layer cua ban ve.");
            doiSo = "chay --cau-hinh " + LoiPython.Q(cauHinh) + " --doi-tuong " + LoiPython.Q(tep) + (nguon.Length > 0 ? " --nguon " + LoiPython.Q(nguon) : "");
            return true;
        }

        static string HoiChuoi(Editor ed, string nhac, string macDinh)
        {
            PromptStringOptions o = new PromptStringOptions("\n" + nhac + (string.IsNullOrEmpty(macDinh) ? "" : " <" + macDinh + ">") + ": ");
            o.AllowSpaces = true;
            PromptResult r = ed.GetString(o);
            if (r.Status != PromptStatus.OK) return null;
            return r.StringResult.Length == 0 ? (macDinh ?? "") : r.StringResult.Trim().Trim('"');
        }

        [CommandMethod("PKPL_THIETLAP")]
        public void ThietLap()
        {
            Document d = Doc; Editor ed = d.Editor;
            string cu, nguonCu;
            CaiDatBanVe.Doc(d.Database, out cu, out nguonCu);
            PromptOpenFileOptions o = new PromptOpenFileOptions("Chon tep cau hinh du an phan lop (.json)");
            o.Filter = "Cau hinh phan lop (*.json)|*.json";
            if (!string.IsNullOrEmpty(cu)) o.InitialFileName = cu;
            PromptFileNameResult r = ed.GetFileNameForOpen(o);
            if (r.Status != PromptStatus.OK) return;
            if (!CauHinhMay.Nap(ed)) return;
            string ra, loi;
            if (LoiPython.Chay("lop-can --cau-hinh " + LoiPython.Q(r.StringResult), out ra, out loi) != 0)
            {
                ed.WriteMessage("\n[PKPL] Tep cau hinh khong hop le:"); InDong(ed, loi); return;
            }
            string nguon = HoiChuoi(ed, "Ma nguon cua ban ve nay trong cau hinh (Enter neu cau hinh chi co 1 nguon)", nguonCu);
            if (nguon == null) return;
            CaiDatBanVe.Ghi(d.Database, r.StringResult, nguon);
            ed.WriteMessage("\n[PKPL] Da gan cau hinh " + r.StringResult + (nguon.Length > 0 ? ", nguon " + nguon : "") + " cho ban ve. Luu ban ve de giu thiet lap.");
        }

        [CommandMethod("PKPL_KIEM")]
        public void Kiem()
        {
            Document d = Doc; Editor ed = d.Editor;
            string doiSo;
            if (!ChuanBi(ed, d.Database, out doiSo)) return;
            ed.WriteMessage("\n[PKPL] Dang tinh kiem (chi doc, khong ve)...");
            string ra, loi;
            int ma = LoiPython.Chay(doiSo + " --khong-xuat", out ra, out loi);
            InDong(ed, ra);
            if (ma != 0) { ed.WriteMessage("\n[PKPL] KHONG DAT:"); InDong(ed, loi); }
        }

        [CommandMethod("PKPL_TINH", CommandFlags.Modal)]
        public void Tinh()
        {
            Document d = Doc; Editor ed = d.Editor; Database db = d.Database;
            string ten = Path.GetFileNameWithoutExtension(db.Filename);
            if (!ten.EndsWith("_PL", StringComparison.OrdinalIgnoreCase))
            {
                PromptKeywordOptions k = new PromptKeywordOptions("\nBan ve chua phai ban phan lop. Luu ban sao " + ten + "_PL.dwg truoc khi ve? [Co/Khong]", "Co Khong");
                k.Keywords.Default = "Co";
                PromptResult kr = ed.GetKeywords(k);
                if (kr.Status != PromptStatus.OK) return;
                if (kr.StringResult == "Co")
                {
                    string moi = Path.Combine(Path.GetDirectoryName(db.Filename), ten + "_PL.dwg");
                    if (File.Exists(moi)) moi = Path.Combine(Path.GetDirectoryName(db.Filename), ten + "_PL_" + DateTime.Now.ToString("yyyyMMdd_HHmm") + ".dwg");
                    db.SaveAs(moi, true, DwgVersion.Current, db.SecurityParameters);
                    ed.WriteMessage("\n[PKPL] Da luu ban sao: " + moi + " (ban goc khong doi).");
                }
            }
            PromptKeywordOptions pk = new PromptKeywordOptions("\nPham vi ve [TatCa/ChonVung/Mau]", "TatCa ChonVung Mau");
            pk.Keywords.Default = "TatCa";
            PromptResult pr = ed.GetKeywords(pk);
            if (pr.Status != PromptStatus.OK) return;
            string them = "";
            if (pr.StringResult == "ChonVung")
            {
                PromptPointResult p1 = ed.GetPoint("\nGoc thu nhat vung chua nhan coc: ");
                if (p1.Status != PromptStatus.OK) return;
                PromptCornerOptions co = new PromptCornerOptions("\nGoc doi dien: ", p1.Value);
                PromptPointResult p2 = ed.GetCorner(co);
                if (p2.Status != PromptStatus.OK) return;
                them = " --khung " + string.Format(CultureInfo.InvariantCulture, "{0},{1},{2},{3}", p1.Value.X, p1.Value.Y, p2.Value.X, p2.Value.Y);
            }
            else if (pr.StringResult == "Mau")
            {
                string coc = HoiChuoi(ed, "Ten coc mau", null);
                if (string.IsNullOrEmpty(coc)) return;
                them = " --mau " + LoiPython.Q(coc);
            }
            string hm = HoiChuoi(ed, "Hang muc / nhanh (Enter = tat ca)", "");
            if (hm == null) return;
            string doiSo;
            if (!ChuanBi(ed, db, out doiSo)) return;
            if (hm.Length > 0) them += " --hang-muc " + LoiPython.Q(hm) + " --nhanh " + LoiPython.Q(hm);
            ed.WriteMessage("\n[PKPL] Dang phan lop...");
            string ra, loi;
            int ma = LoiPython.Chay(doiSo + " --ve --khong-xuat" + them, out ra, out loi);
            if (ma != 0) { ed.WriteMessage("\n[PKPL] KHONG DAT, khong ve:"); InDong(ed, loi); return; }
            int tong = 0, tongXoa = 0;
            foreach (string s in ra.Replace("\r", "").Split('\n'))
            {
                if (s.StartsWith("VE|"))
                {
                    string tep = s.Substring(3);
                    string hangMuc = Path.GetFileNameWithoutExtension(tep);
                    if (hangMuc.StartsWith("ve_")) hangMuc = hangMuc.Substring(3);
                    int xoa;
                    tong += BanVe.VeTuTep(db, tep, hangMuc, out xoa);
                    tongXoa += xoa;
                }
                else if (s.Trim().Length > 0 && !s.StartsWith("Thư mục") && !s.StartsWith("HOÀN TẤT")) ed.WriteMessage("\n  " + s);
            }
            ed.WriteMessage("\n[PKPL] Da ve " + tong + " doi tuong" + (tongXoa > 0 ? ", thay " + tongXoa + " doi tuong cu" : "") + ". Ctrl+Z (U) de hoan tac ca luot.");
        }

        [CommandMethod("PKPL_XOA", CommandFlags.Modal)]
        public void Xoa()
        {
            Document d = Doc; Editor ed = d.Editor; Database db = d.Database;
            PromptKeywordOptions pk = new PromptKeywordOptions("\nXoa ket qua phan lop do plugin ve [TatCa/Chon]", "TatCa Chon");
            pk.Keywords.Default = "Chon";
            PromptResult pr = ed.GetKeywords(pk);
            if (pr.Status != PromptStatus.OK) return;
            List<ObjectId> ids = new List<ObjectId>();
            if (pr.StringResult == "Chon")
            {
                PromptSelectionResult sr = ed.GetSelection();
                if (sr.Status != PromptStatus.OK) return;
                ids.AddRange(sr.Value.GetObjectIds());
            }
            int n = 0;
            using (Transaction tr = db.TransactionManager.StartTransaction())
            {
                if (ids.Count == 0)
                {
                    BlockTable bt = (BlockTable)tr.GetObject(db.BlockTableId, OpenMode.ForRead);
                    foreach (ObjectId id in (BlockTableRecord)tr.GetObject(bt[BlockTableRecord.ModelSpace], OpenMode.ForRead)) ids.Add(id);
                }
                foreach (ObjectId id in ids)
                {
                    Entity e = tr.GetObject(id, OpenMode.ForRead) as Entity;
                    if (e == null || BanVe.Khoa(e) == null) continue;   // chi doi tuong co dau PKTTC_PLDD
                    e.UpgradeOpen(); e.Erase(); n++;
                }
                tr.Commit();
            }
            ed.WriteMessage("\n[PKPL] Da xoa " + n + " doi tuong do plugin ve (doi tuong khac khong dong toi).");
        }

        [CommandMethod("PKPL_XUAT")]
        public void Xuat()
        {
            Document d = Doc; Editor ed = d.Editor;
            string hm = HoiChuoi(ed, "Hang muc / nhanh (Enter = tat ca)", "");
            if (hm == null) return;
            string doiSo;
            if (!ChuanBi(ed, d.Database, out doiSo)) return;
            if (hm.Length > 0) doiSo += " --hang-muc " + LoiPython.Q(hm) + " --nhanh " + LoiPython.Q(hm);
            ed.WriteMessage("\n[PKPL] Dang xuat Excel/PDF...");
            string ra, loi;
            int ma = LoiPython.Chay(doiSo, out ra, out loi);
            InDong(ed, ra);
            if (ma != 0) { ed.WriteMessage("\n[PKPL] KHONG DAT:"); InDong(ed, loi); }
        }

        [CommandMethod("PKPL_HANGLOAT")]
        public void HangLoat()
        {
            Document d = Doc; Editor ed = d.Editor;
            if (!CauHinhMay.Nap(ed)) return;
            PromptOpenFileOptions o = new PromptOpenFileOptions("Chon tep cau hinh du an de chay ca bo ban ve nguon");
            o.Filter = "Cau hinh phan lop (*.json)|*.json";
            PromptFileNameResult r = ed.GetFileNameForOpen(o);
            if (r.Status != PromptStatus.OK) return;
            ed.WriteMessage("\n[PKPL] Dang chay hang loat bang AutoCAD dong lenh (co the vai phut moi ban ve)...");
            string ra, loi;
            int ma = LoiPython.Chay("chay --cau-hinh " + LoiPython.Q(r.StringResult), out ra, out loi);
            InDong(ed, ra);
            if (ma != 0) { ed.WriteMessage("\n[PKPL] KHONG DAT:"); InDong(ed, loi); }
        }

        [CommandMethod("PKPL_NHANDANG")]
        public void NhanDang()
        {
            Document d = Doc; Editor ed = d.Editor;
            if (!CauHinhMay.Nap(ed)) return;
            PromptKeywordOptions pk = new PromptKeywordOptions("\nKieu ban ve [VungVeSan/KetCauNen]", "VungVeSan KetCauNen");
            pk.Keywords.Default = "KetCauNen";
            PromptResult pr = ed.GetKeywords(pk);
            if (pr.Status != PromptStatus.OK) return;
            string goc = pr.StringResult == "VungVeSan" ? "dcv_ma_hieu" : "tdtn_tk_dbo";
            string ra, loi;
            if (LoiPython.Chay("vai-tro --goc " + goc, out ra, out loi) != 0) { InDong(ed, loi); return; }
            StringBuilder chon = new StringBuilder();
            foreach (string s in ra.Replace("\r", "").Split('\n'))
            {
                if (!s.StartsWith("VT|")) continue;
                string[] a = s.Split('|');   // VT|khoa|LOAI|kieu|loi nhac
                string khoa = a[1], loai = a[2], kieu = a[3], nhac = a[4];
                Type lop = loai == "TEXT" ? typeof(DBText) : loai == "MTEXT" ? typeof(MText) : loai == "CIRCLE" ? typeof(Circle) : loai == "LINE" ? typeof(Line) : typeof(Polyline);
                int dem = 0;
                while (true)
                {
                    string them = kieu == "n" ? (dem == 0 ? "" : " (them layer khac, Enter de xong)") : kieu == "tuy_chon" ? " (Enter neu ban ve khong co)" : "";
                    PromptEntityOptions o = new PromptEntityOptions("\nChi " + nhac + them + ": ");
                    o.SetRejectMessage("\nSai loai doi tuong (can " + loai + ").");
                    o.AddAllowedClass(lop, true);
                    o.AllowNone = kieu != "1" || dem > 0;
                    PromptEntityResult er = ed.GetEntity(o);
                    if (er.Status == PromptStatus.None) break;
                    if (er.Status != PromptStatus.OK) return;
                    string ly;
                    using (Transaction tr = d.Database.TransactionManager.StartTransaction())
                    {
                        ly = ((Entity)tr.GetObject(er.ObjectId, OpenMode.ForRead)).Layer;
                        tr.Commit();
                    }
                    chon.Append(khoa).Append('\t').Append(ly).Append('\n');
                    ed.WriteMessage("\n  -> " + khoa + " = " + ly);
                    dem++;
                    if (kieu != "n") break;
                }
            }
            string them2 = "";
            if (goc == "tdtn_tk_dbo")
            {
                PromptDoubleOptions od = new PromptDoubleOptions("\nSo don vi ban ve tren 1 m");
                od.DefaultValue = 5.0; od.UseDefaultValue = true; od.AllowNegative = false; od.AllowZero = false;
                PromptDoubleResult dr = ed.GetDouble(od);
                if (dr.Status != PromptStatus.OK) return;
                PromptDoubleOptions om = new PromptDoubleOptions("\nCao do duong muc so sanh (MSS) cua bang trac ngang (m)");
                om.DefaultValue = -2.0; om.UseDefaultValue = true;
                PromptDoubleResult mr = ed.GetDouble(om);
                if (mr.Status != PromptStatus.OK) return;
                them2 = string.Format(CultureInfo.InvariantCulture, " --ty-le {0} --mss {1}", dr.Value, mr.Value);
            }
            PromptSaveFileOptions so = new PromptSaveFileOptions("Luu ho so nhan dang moi (.json)");
            so.Filter = "Ho so nhan dang (*.json)|*.json";
            PromptFileNameResult sr = ed.GetFileNameForSave(so);
            if (sr.Status != PromptStatus.OK) return;
            string tepChon = Path.Combine(ThuMucTam(), "chon_" + DateTime.Now.ToString("yyyyMMdd_HHmmss") + ".txt");
            File.WriteAllText(tepChon, chon.ToString(), new UTF8Encoding(false));
            string ma = Path.GetFileNameWithoutExtension(sr.StringResult);
            if (LoiPython.Chay("tao-ho-so --goc " + goc + " --chon " + LoiPython.Q(tepChon) + " --ra " + LoiPython.Q(sr.StringResult) + " --ma " + LoiPython.Q(ma) + them2, out ra, out loi) != 0)
            {
                ed.WriteMessage("\n[PKPL] Loi tao ho so:"); InDong(ed, loi); return;
            }
            ed.WriteMessage("\n[PKPL] Da tao ho so nhan dang: " + sr.StringResult + ". Ghi duong dan nay vao khoa \"ho_so_nhan_dang\" cua cau hinh du an, roi chay PKPL_KIEM de kiem.");
        }
    }
}
