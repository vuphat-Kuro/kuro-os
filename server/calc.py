"""Tool tinh_nhanh (bộ tính Rust, specs/018) và tinh_python: tính toán bằng code thật thay vì để model tự nhẩm.

Chạy đoạn Python trong tiến trình riêng của venv Kuro (có sẵn thư viện kỹ thuật trong
requirements-ky-thuat.txt). Mỗi lần chạy lưu script vào <dự án đang mở>/tinh-toan/ để soát lại về sau
(dự án có 02_KURO_XU_LY thì vào 02_KURO_XU_LY/tinh-toan/).
"""
import asyncio
import contextvars
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from claude_agent_sdk import create_sdk_mcp_server, tool

import chon_vo
import config
import kho
import tien_do as tien_do_mod
import bo_nao
import giao_viec
import workspace_rules

TIMEOUT_S = 120
OUT_MAX = 20_000

DESC = (
    "Chạy Python để TÍNH TOÁN chính xác, dùng cho MỌI con số kỹ thuật (không tự nhẩm). Có sẵn: pint (đơn vị), "
    "numpy, scipy, pandas, sectionproperties (đặc trưng tiết diện), concreteproperties (tiết diện BTCT), "
    "PyNiteFEA (phân tích khung), shapely, ezdxf, openpyxl, python-docx, pdfplumber, ifcopenshell. "
    "ĐỌC Excel (xlsx, xlsm, xls, xlsb) thì dùng doc_excel, nhanh gấp ~10 openpyxl: import os, sys; "
    "sys.path.insert(0, os.environ['KURO_ROOT'] + '/server'); from doc_excel import ds_sheet, doc; ds_sheet(tep) liệt kê sheet và vùng; "
    "doc(tep, 'KL', 'B5:H40') trả [(5, {'B': 'Bê tông', 'H': 12.5}), ...] đúng số dòng, chữ cột của Excel. openpyxl chỉ khi cần ghi hoặc xem công thức. "
    "In kết quả bằng print(), kèm đơn vị. Thư mục làm việc là tinh-toan/ trong dự án đang mở (dự án có 02_KURO_XU_LY thì là 02_KURO_XU_LY/tinh-toan/). Giới hạn 120 giây."
)


DESC_NHANH = (
    "TÍNH NHANH các phép tính thường (công thức tay, kiểm chéo, khối lượng, thành tiền, quy đổi): ưu tiên hơn tinh_python vì nhanh "
    "và viết ngắn. Mỗi dòng `tên = biểu thức  # đơn vị, nguồn`, dòng dưới dùng tên ở dòng trên, KHÔNG cần print: tự in kết quả mọi dòng. "
    "Vd bai:\nq = 12  # kN/m\nL = 8  # m\nM = q*L**2/8  # kNm\ndat = M <= 120\nCú pháp như Python: + - * / // % **, so sánh, and or not, "
    "a if đk else b, danh sách [..] tính theo từng phần tử (sum(kl*gia)), pi, sqrt abs round floor ceil exp log log10 sin cos tan asin acos "
    "atan atan2 hypot (góc radian) radians degrees min max sum len. Không tự kiểm đơn vị. Cần thư viện, đọc tệp, vòng lặp, khung, tiết diện "
    "thì dùng tinh_python."
)


# Thư mục dự án của phiên đang chạy lượt (engine.chat đặt). Rỗng = ngoài lượt chat, dùng dự án đang mở trên giao diện.
WS_LUOT: contextvars.ContextVar[str] = contextvars.ContextVar("ws_luot", default="")


def _tep_moi(ws: Path | None, duoi: str) -> Path:
    ws = ws or _ws()
    d = (config.STATE if config.la_kho_mang(ws) else workspace_rules.thu_muc_xu_ly(ws)) / "tinh-toan"   # dự án trên kho mạng (chỉ đọc): lưu ở máy
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{datetime.now():%Y%m%d-%H%M%S-%f}.{duoi}"


def run_nhanh(bai: str, muc_dich: str = "", ws: Path | None = None) -> str:
    """Tính bằng vo/src/tinh.rs. Đường lui là chính tinh_python: không viết lại phép tính lần thứ hai ở đây."""
    try:
        r = subprocess.run([str(chon_vo.ban_sao(config.ROOT)), "tinh"], input=bai.encode("utf-8"), capture_output=True, timeout=30,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        ds = [json.loads(x) for x in r.stdout.splitlines()] if r.returncode == 0 else None
    except (OSError, ValueError, subprocess.SubprocessError):
        ds = None
    if ds is None:
        return "[LỖI] Bộ tính nhanh không chạy được trên máy này. Dùng tinh_python cho phép tính này và các phép tính sau."
    if not ds:
        return "[LỖI] Chưa có phép tính nào. Mỗi dòng: tên = biểu thức  # đơn vị"
    dong, ra = bai.replace("\r\n", "\n").split("\n"), []
    for n, ten, kq, *so_lieu in ds:
        if not so_lieu:
            return "\n".join([f"[LỖI] dòng {n}: {kq}", *ra])
        if not so_lieu[0]:   # dòng số liệu thì AI đã biết, không in lại
            ra.append(f"{ten or dong[n - 1].split('#')[0].strip()} = {kq}")
            dong[n - 1] += f"    => {kq}"
    f = _tep_moi(ws, "txt")
    f.write_text((f"# {muc_dich}\n" if muc_dich else "") + "\n".join(dong) + "\n", encoding="utf-8")
    return "\n".join([f"[OK] phiếu tính lưu tại {f}", *ra])


def run_python(code: str, muc_dich: str = "", ws: Path | None = None) -> str:
    # Codex/agy gọi tinh_python qua kuro_mcp, không đi qua hook PreToolUse của Claude: chặn xóa kho mạng ngay tại đây
    if config.xoa_tren_kho_mang(code):
        return config.TU_CHOI_XOA_KHO
    f = _tep_moi(ws, "py")
    d = f.parent
    f.write_text((f"# {muc_dich}\n" if muc_dich else "") + code, encoding="utf-8")
    # -I: không nạp module lạ từ thư mục làm việc; -X utf8: in tiếng Việt không lỗi mã
    ma, out, err = kho.chay_co_han(
        [sys.executable, "-I", "-X", "utf8", str(f)],
        d,
        {**os.environ, "MPLBACKEND": "Agg", "KURO_ROOT": str(config.ROOT)},
        TIMEOUT_S,
    )
    out += f"\n[stderr]\n{err}" if err.strip() else ""
    status = f"QUÁ {TIMEOUT_S} GIÂY, đã dừng" if ma is None else "OK" if ma == 0 else f"LỖI exit={ma}"
    if len(out) > OUT_MAX:
        out = "...(cắt bớt phần đầu)\n" + out[-OUT_MAX:]
    return f"[{status}] script lưu tại {f}\n{out}"


@tool("tinh_python", DESC, {"code": str, "muc_dich": str})
async def tinh_python(args):
    text = await asyncio.to_thread(run_python, args["code"], args.get("muc_dich", ""))
    return {"content": [{"type": "text", "text": text}]}


@tool("tinh_nhanh", DESC_NHANH, {"bai": str, "muc_dich": str})
async def tinh_nhanh(args):
    return _text(await asyncio.to_thread(run_nhanh, args["bai"], args.get("muc_dich", "")))


def _text(t: str) -> dict:
    return {"content": [{"type": "text", "text": t}]}


# Kho skill (specs/002): 230 skill từ GitHub KHÔNG nạp vào lời nhắc; AI tự tìm, đọc, chạy mã đã duyệt.
@tool("tim_skill", "Tìm skill trong KHO (DDC xây dựng: BIM, IFC, bóc khối lượng, dự toán, tiến độ, an toàn, hợp đồng, "
      "hồ sơ; archify vẽ sơ đồ; anatomy hình minh hoạ; graphify; spec-kit) khi skill sẵn có của Kuro không phủ việc. "
      "Mô tả kho bằng tiếng Anh: truyền TỪ KHOÁ TIẾNG ANH, vd 'ifc quantity takeoff concrete'.",
      {"tu_khoa": str})
async def tim_skill(args):
    kq = kho.tim(args["tu_khoa"])
    return _text(json.dumps(kq, ensure_ascii=False) if kq else "Không có skill phù hợp trong kho.")


@tool("doc_skill", "Đọc hướng dẫn của một skill trong kho (mặc định SKILL.md, hoặc tệp kèm theo đường dẫn tương đối).",
      {"skill": str, "tep": str})
async def doc_skill(args):
    try:
        return _text(kho.doc(args["skill"], args.get("tep") or "SKILL.md"))
    except ValueError as e:
        return _text(f"[LỖI] {e}")


@tool("chay_ma_kho", "Chạy một script .py/.mjs/.js của skill trong kho, CHỈ khi mã skill đã được duyệt. Thư mục làm "
      "việc là dự án đang mở. doi_so là danh sách tham số dòng lệnh.", {"skill": str, "tep": str, "doi_so": list})
async def chay_ma_kho(args):
    try:
        cwd = _ws()
        text = await asyncio.to_thread(kho.chay, args["skill"], args["tep"], args.get("doi_so") or [], cwd)
    except ValueError as e:
        text = f"[LỖI] {e}"
    return _text(text)


@tool("dien_hoa", "Diễn hoạ ảnh thật từ bản vẽ nét, ảnh chụp hiện trạng hoặc ảnh mô hình 3D/BIM (ComfyUI + RealVisXL "
      "+ ControlNet Union SDXL chạy trên máy, không gửi bản vẽ ra ngoài). anh: đường dẫn ảnh (tuyệt đối hoặc trong dự án "
      "đang mở); mo_ta: công trình, vật liệu, cảnh quan, ánh sáng (tiếng Việt được); che_do: net | anh | 3d. Ra 2 phương "
      "án trong <dự án>/dien-hoa/ (dự án có 03_KET_QUA thì trong 03_KET_QUA/dien-hoa/). Mất 1-3 phút.", {"anh": str, "mo_ta": str, "che_do": str})
async def dien_hoa_tool(args):
    import engine   # nhập muộn: engine nhập calc
    ws = _ws()
    anh = Path(args["anh"]) if Path(args["anh"]).is_absolute() else ws / args["anh"]
    try:
        ra = await engine.dien_hoa_anh(anh, args.get("mo_ta", ""), args.get("che_do") or "net", str(ws))
        return _text("Đã diễn hoạ, chèn ảnh vào câu trả lời bằng markdown:\n" +
                     "\n".join(f"![Phương án {i}](/api/attachments/{p.name})  ({p})" for i, p in enumerate(ra, 1)))
    except Exception as e:
        return _text(f"[LỖI] {e}")


@tool("goi_tien_ich", "Gói tiện ích tùy chọn của Kuro (vd 'pkttc-cad': plugin AutoCAD chuẩn PKTTC). CHỈ gọi khi người "
      "dùng YÊU CẦU RÕ cài, gỡ hoặc xem gói; không tự cài. hanh_dong: list | cai | go; id: mã gói (bỏ trống với list).",
      {"hanh_dong": str, "id": str})
async def goi_tien_ich(args):
    import goi
    try:
        text = await asyncio.to_thread(goi.chay, args["hanh_dong"], args.get("id") or "")
    except ValueError as e:
        text = f"[LỖI] {e}"
    return _text(text)


DESC_PHONG_TO = ("Phóng to MỘT VÙNG của trang PDF (bản vẽ) thành ảnh PNG độ phân giải cao (mặc định 300 dpi) để đọc số "
                 "kích thước nhỏ, bảng thống kê thép/khối lượng. pdf: đường dẫn tệp PDF; trang: số trang (từ 1); vung: "
                 "'x0,y0,x1,y1' tỉ lệ 0-1 tính từ góc TRÊN-TRÁI trang (vd góc dưới phải: '0.6,0.6,1,1'); dpi: tùy chọn. "
                 "Trả về đường dẫn ảnh và chữ máy đọc được trong vùng (OCR, kèm vị trí) nếu máy có cài OCR.")
DESC_LUU_KL = ("Lưu MỘT bảng khối lượng đã bóc vào sổ BOC_KHOI_LUONG.xlsx của dự án đang mở (mỗi hạng mục một sheet, "
               "lưu lại cùng ten thì thay bảng cũ) kèm bản .md để đọc lại. Gọi ngay khi bóc xong mỗi bảng. ten: tên hạng "
               "mục/cấu kiện; bang: danh sách dòng, dòng đầu là tiêu đề cột (vd STT, Cấu kiện, Đơn vị, Khối lượng, Diễn "
               "giải, Nguồn), số để dạng số; nguon: tệp bản vẽ + trang + hình chiếu; ghi_chu: giả định, chỗ cần xác minh.")


def _ws() -> Path:
    """Thư mục dự án của phiên đang chạy lượt; không có thì dự án đang mở trên giao diện.
    Lấy theo phiên vì 2 phiên ở 2 dự án chạy cùng lúc, hoặc đổi dự án khi lượt còn chạy, vẫn phải lưu đúng chỗ."""
    luot = WS_LUOT.get()
    if luot and Path(luot).is_dir():
        return Path(luot).resolve()
    import engine   # nhập muộn: engine nhập calc
    return engine.active_workspace_dir()


@tool("phong_to_pdf", DESC_PHONG_TO, {"pdf": str, "trang": int, "vung": str, "dpi": int})
async def phong_to_pdf(args):
    import doc_pdf
    try:
        text = await asyncio.to_thread(doc_pdf.phong_to, args["pdf"], args["trang"], args["vung"],
                                       args.get("dpi") or doc_pdf.DPI_PHONG, _ws())
    except Exception as e:   # PDF hỏng, sai trang, sai vùng: báo cho AI sửa lời gọi
        text = f"[LỖI] {e}"
    return _text(text)


@tool("luu_khoi_luong", DESC_LUU_KL, {"ten": str, "bang": list, "nguon": str, "ghi_chu": str})
async def luu_khoi_luong(args):
    import khoi_luong
    try:
        text = await asyncio.to_thread(khoi_luong.luu, args["ten"], args["bang"], args.get("nguon", ""), _ws(),
                                       args.get("ghi_chu", ""))
    except ValueError as e:
        text = f"[LỖI] {e}"
    return _text(text)


@tool("hen_nhac", ("Đặt/xem/xoá NHẮC VIỆC theo lịch (Kuro pet báo đúng giờ, không gọi AI). hanh_dong: them | xem | xoa; "
                   "cron 5 trường 'phút giờ ngày tháng thứ' (vd '0 8 25 * *' = 8h ngày 25 hằng tháng); mot_lan: nhắc 1 lần; "
                   "id: mã khi xoá."),
      {"hanh_dong": str, "ten": str, "cron": str, "noi_dung": str, "mot_lan": bool, "id": str})
async def hen_nhac(args):
    import scheduler
    return _text(scheduler.lenh_nhac(args.get("hanh_dong", "xem"), args.get("ten", ""), args.get("cron", ""),
                                     args.get("noi_dung", ""), bool(args.get("mot_lan")), args.get("id", "")))


@tool("tien_do", tien_do_mod.MO_TA, {"buoc": list})
async def tien_do(args):   # khung tiến trình do engine vẽ từ chính lời gọi này (specs/007)
    return _text(tien_do_mod.tra_loi(args.get("buoc")))


@tool("tra_nao", bo_nao.DESC_TRA_NAO, {"cau_hoi": str, "n": int})
async def tra_nao(args):   # bộ não: tra ký ức/wiki theo câu hỏi thay vì đọc cả tệp (specs/009)
    try:
        return _text(await asyncio.to_thread(bo_nao.tra_van_ban, args.get("cau_hoi", ""), args.get("n") or 5))
    except (OSError, ValueError) as e:
        return _text(f"[LỖI] {e}")


@tool("ghi_nho", bo_nao.DESC_GHI_NHO, {"chu_de": str, "noi_dung": str, "loai": str})
async def ghi_nho(args):
    try:
        kq = bo_nao.ghi_nho(args.get("chu_de", ""), args.get("noi_dung", ""), args.get("loai", "user"))
        return _text(f"Đã {'ghi' if kq['moi'] else 'cập nhật'} ký ức: {kq['path']}")
    except (OSError, ValueError) as e:
        return _text(f"[LỖI] {e}")


@tool("giao_viec", giao_viec.DESC, {"hanh_dong": str, "tieu_de": str, "nguoi_nhan": str, "tep": list, "tom_tat": str,
                                    "can_kiem": str, "id": str, "trang_thai": str, "ghi_chu": str})
async def giao_viec_tool(args):   # chuyển việc qua ổ X (specs/010); ổ mạng có thể chậm nên chạy luồng phụ
    a = dict(args)
    return _text(await asyncio.to_thread(lambda: giao_viec.tra_loi(a.pop("hanh_dong", ""), **a)))


KHO_TOOLS = ["mcp__kuro__tim_skill", "mcp__kuro__doc_skill", "mcp__kuro__chay_ma_kho", "mcp__kuro__dien_hoa",
             "mcp__kuro__goi_tien_ich", "mcp__kuro__phong_to_pdf", "mcp__kuro__luu_khoi_luong", "mcp__kuro__hen_nhac",
             "mcp__kuro__tien_do", "mcp__kuro__tra_nao", "mcp__kuro__ghi_nho",
             "mcp__kuro__giao_viec", "mcp__kuro__tinh_nhanh"]
TAT_CA = [tinh_nhanh, tinh_python, tim_skill, doc_skill, chay_ma_kho, dien_hoa_tool, goi_tien_ich, phong_to_pdf, luu_khoi_luong,
          hen_nhac, tien_do, tra_nao, ghi_nho, giao_viec_tool]
SERVER = create_sdk_mcp_server("kuro", tools=TAT_CA)
_SERVER_NHOM: dict = {}


def server_cho(giu: set | None):
    """MCP kuro chỉ gồm công cụ nhóm định tuyến giữ lại (specs/011); None = đủ. Đệm theo bộ tên."""
    if giu is None:
        return SERVER
    k = frozenset(giu)
    if k not in _SERVER_NHOM:
        _SERVER_NHOM[k] = create_sdk_mcp_server("kuro", tools=[t for t in TAT_CA if t.name in k])
    return _SERVER_NHOM[k]
