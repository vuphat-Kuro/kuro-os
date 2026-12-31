"""Máy chủ MCP độc lập của Kuro: đưa skill ngành và công cụ tính cho MỌI AI, không riêng Claude.

Đường Claude dùng calc.SERVER (MCP chạy trong tiến trình Kuro). Codex/agy chạy chương trình riêng nên không thấy công cụ
đó, cũng không mở được SKILL.md khi Kuro tắt Bash: chúng chỉ nhận danh sách tên skill rồi tự làm theo trí nhớ (phản hồi
26/11/2026: Codex nhận "chưa dùng skill tinh-toan-ky-thuat"). Tệp này chạy qua stdio, Kuro khai cho Codex bằng -c
mcp_servers.kuro.* (cli_engines.kuro_mcp_args). Kuro đang chạy thì vo/kuro-vo.exe mcp chuyển yêu cầu về tra_loi_rpc bên dưới,
khỏi bật tiến trình Python này (specs/017 phần B). Chạy thử: .venv\\Scripts\\python server\\kuro_mcp.py
"""
import asyncio
import contextlib
import contextvars
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
with contextlib.redirect_stdout(sys.stderr):   # stdout là kênh MCP: chữ in lúc nạp (vd đồng bộ gói) làm hỏng giao thức
    import calc
    import config
    import doc_pdf
    import kho
    import khoi_luong
    import tien_do as tien_do_mod
    import bo_nao
    import giao_viec as giao_viec_mod
    try:   # mcp 2.x đổi tên FastMCP thành MCPServer; claude-agent-sdk cho phép mcp>=1.23,<3 nên máy khác có thể còn 1.x
        from mcp.server.mcpserver import MCPServer
    except ImportError:
        from mcp.server.fastmcp import FastMCP as MCPServer

SKILL_DIR = config.BRAIN / ".claude" / "skills"
DOC_MAX = 60_000
THU_MUC: contextvars.ContextVar[Path | None] = contextvars.ContextVar("kuro_mcp_thu_muc", default=None)


def _noi() -> Path:
    """Thư mục làm việc của AI = dự án của phiên. Chạy trong máy chủ Kuro thì cwd là thư mục Kuro, phải lấy từ yêu cầu."""
    return THU_MUC.get() or Path.cwd()


srv = MCPServer("kuro", instructions="Skill ngành xây dựng và công cụ tính của Kuro (trợ lý kỹ sư hạ tầng).")


def doc_skill_nganh_text(ten: str, tep: str = "SKILL.md") -> str:
    """Nội dung một tệp của skill ngành trong brain; chặn đi ra ngoài thư mục skill."""
    goc = (SKILL_DIR / Path(ten).name).resolve()
    if not (goc / "SKILL.md").is_file():
        co = sorted(p.parent.name for p in SKILL_DIR.glob("*/SKILL.md"))
        return f"[LỖI] Không có skill ngành '{ten}'. Các skill có: {', '.join(co)}"
    f = (goc / (tep or "SKILL.md")).resolve()
    if not f.is_relative_to(goc) or not f.is_file():
        return f"[LỖI] Không có tệp '{tep}' trong skill '{ten}'."
    t = f.read_text(encoding="utf-8", errors="replace")
    return t if len(t) <= DOC_MAX else t[:DOC_MAX] + f"\n...(cắt, tệp dài {len(t):,} ký tự)"


@srv.tool(description="Đọc hướng dẫn của một SKILL NGÀNH của Kuro (tên trong danh mục skill ngành, vd 'tinh-toan-ky-thuat', "
                      "'qs-khoi-luong-du-toan'). Câu hỏi chuyên môn: gọi TRƯỚC khi trả lời rồi làm theo. tep: tệp kèm "
                      "theo trong skill (mặc định SKILL.md).")
def doc_skill_nganh(ten: str, tep: str = "SKILL.md") -> str:
    return doc_skill_nganh_text(ten, tep)


@srv.tool(description=calc.DESC_NHANH)
def tinh_nhanh(bai: str, muc_dich: str = "") -> str:
    return calc.run_nhanh(bai, muc_dich, _noi())


@srv.tool(description=calc.DESC)
def tinh_python(code: str, muc_dich: str = "") -> str:
    return calc.run_python(code, muc_dich, _noi())


@srv.tool(description="Tìm skill trong KHO 230 skill (BIM, IFC, bóc khối lượng, dự toán, tiến độ, an toàn, hợp đồng...) "
                      "khi skill ngành không phủ việc. Truyền TỪ KHOÁ TIẾNG ANH, vd 'ifc quantity takeoff concrete'.")
def tim_skill(tu_khoa: str) -> str:
    kq = kho.tim(tu_khoa)
    return json.dumps(kq, ensure_ascii=False) if kq else "Không có skill phù hợp trong kho."


@srv.tool(description="Đọc hướng dẫn của một skill trong KHO (mặc định SKILL.md, hoặc tệp kèm theo đường dẫn tương đối).")
def doc_skill(skill: str, tep: str = "SKILL.md") -> str:
    try:
        return kho.doc(skill, tep or "SKILL.md")
    except ValueError as e:
        return f"[LỖI] {e}"


@srv.tool(description="Chạy một script .py/.mjs/.js của skill trong KHO, CHỈ khi mã skill đã được duyệt. Thư mục làm việc "
                      "là dự án đang mở. doi_so: danh sách tham số dòng lệnh.")
def chay_ma_kho(skill: str, tep: str, doi_so: list[str] | None = None) -> str:
    try:
        return kho.chay(skill, tep, doi_so or [], _noi())
    except ValueError as e:
        return f"[LỖI] {e}"


@srv.tool(description=calc.DESC_PHONG_TO)
def phong_to_pdf(pdf: str, trang: int, vung: str, dpi: int = doc_pdf.DPI_PHONG) -> str:
    try:
        with contextlib.redirect_stdout(sys.stderr):   # thư viện OCR in gì ra stdout là hỏng kênh MCP của Codex/agy
            return doc_pdf.phong_to(pdf, trang, vung, dpi, _noi())
    except Exception as e:
        return f"[LỖI] {e}"


@srv.tool(description=calc.DESC_LUU_KL)
def luu_khoi_luong(ten: str, bang: list[list], nguon: str, ghi_chu: str = "") -> str:
    try:
        return khoi_luong.luu(ten, bang, nguon, _noi(), ghi_chu)
    except ValueError as e:
        return f"[LỖI] {e}"


@srv.tool(description="Đặt/xem/xoá NHẮC VIỆC theo lịch của người dùng (vd 'nhắc tôi ngày 25 hằng tháng 8h làm BCSL'); "
                      "đến giờ Kuro pet hiện bong bóng nhắc, không gọi AI. hanh_dong: them | xem | xoa; ten: việc cần nhắc; "
                      "cron 5 trường 'phút giờ ngày tháng thứ' (vd '0 8 25 * *' = 8h ngày 25 hằng tháng, '30 16 * * 5' = "
                      "16h30 thứ Sáu); noi_dung: lời nhắc; mot_lan: chỉ nhắc 1 lần; id: mã khi xoá.")
def hen_nhac(hanh_dong: str = "xem", ten: str = "", cron: str = "", noi_dung: str = "", mot_lan: bool = False,
             id: str = "") -> str:
    with contextlib.redirect_stdout(sys.stderr):
        import scheduler   # nhập muộn: kéo theo engine, chỉ cần khi AI đặt nhắc
    return scheduler.lenh_nhac(hanh_dong, ten, cron, noi_dung, mot_lan, id)


@srv.tool(description=tien_do_mod.MO_TA)
def tien_do(buoc: list[dict]) -> str:   # Kuro đọc lời gọi từ luồng sự kiện của Codex để vẽ khung (specs/007)
    return tien_do_mod.tra_loi(buoc)


@srv.tool(description=bo_nao.DESC_TRA_NAO)
def tra_nao(cau_hoi: str, n: int = 5) -> str:
    try:
        return bo_nao.tra_van_ban(cau_hoi, n)
    except (OSError, ValueError) as e:
        return f"[LỖI] {e}"


@srv.tool(description=bo_nao.DESC_GHI_NHO)
def ghi_nho(chu_de: str, noi_dung: str, loai: str = "user") -> str:   # Codex: ghi qua Kuro, không vướng sandbox
    try:
        kq = bo_nao.ghi_nho(chu_de, noi_dung, loai)
        return f"Đã {'ghi' if kq['moi'] else 'cập nhật'} ký ức: {kq['path']}"
    except (OSError, ValueError) as e:
        return f"[LỖI] {e}"


@srv.tool(description=giao_viec_mod.DESC)
def giao_viec(hanh_dong: str, tieu_de: str = "", nguoi_nhan: str = "", tep: list[str] | str | None = None, tom_tat: str = "",
              can_kiem: str = "", id: str = "", trang_thai: str = "", ghi_chu: str = "") -> str:
    ds_tep = [tep] if isinstance(tep, str) else (tep or [])
    ds_tep = [str(_noi() / t.strip().strip('"')) for t in ds_tep if t.strip()]   # đường dẫn tương đối: theo dự án
    return giao_viec_mod.tra_loi(hanh_dong, tieu_de=tieu_de, nguoi_nhan=nguoi_nhan, tep=ds_tep, tom_tat=tom_tat,
                                 can_kiem=can_kiem, id=id, trang_thai=trang_thai, ghi_chu=ghi_chu)


TOOLS = ["doc_skill_nganh", "tinh_nhanh", "tinh_python", "tim_skill", "doc_skill", "chay_ma_kho", "phong_to_pdf", "luu_khoi_luong",
         "hen_nhac", "tien_do", "tra_nao", "ghi_nho", "giao_viec"]
GIAO_THUC = ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25")


def tra_loi_rpc(tin: dict, thu_muc: str) -> dict | None:
    """Trả lời một yêu cầu MCP do vo/kuro-vo.exe chuyển tới. None = thông báo, không cần trả lời."""
    if "id" not in tin or "method" not in tin:
        return None
    viec, p = tin["method"], tin.get("params") or {}
    if viec == "initialize":
        ban = p.get("protocolVersion")
        kq = {"protocolVersion": ban if ban in GIAO_THUC else GIAO_THUC[-1], "capabilities": {"tools": {"listChanged": False}},
              "serverInfo": {"name": "kuro", "version": ""}, "instructions": srv.instructions}
    elif viec == "ping":
        kq = {}
    elif viec == "tools/list":
        kq = {"tools": [_json(t) for t in asyncio.run(srv.list_tools())]}
    elif viec == "tools/call":
        dat = THU_MUC.set(Path(thu_muc))
        try:
            kq = asyncio.run(srv.call_tool(p.get("name") or "", p.get("arguments") or {}))
            if not hasattr(kq, "model_dump"):   # mcp 1.x trả thẳng khối nội dung, có khi kèm dữ liệu có cấu trúc
                khoi, cau_truc = kq if isinstance(kq, tuple) else (kq, None)
                kq = {"content": [_json(k) for k in khoi], "isError": False} | ({"structuredContent": cau_truc} if cau_truc else {})
            else:
                kq = _json(kq)
                kq.pop("resultType", None)   # chỉ có trong giao thức mới hơn GIAO_THUC
        except Exception as e:   # như thư viện mcp: lỗi của công cụ là kết quả, AI đọc được để sửa
            kq = {"content": [{"type": "text", "text": str(e)}], "isError": True}
        finally:
            THU_MUC.reset(dat)
    else:
        return {"jsonrpc": "2.0", "id": tin["id"], "error": {"code": -32601, "message": "Method not found", "data": viec}}
    return {"jsonrpc": "2.0", "id": tin["id"], "result": kq}


def _json(x) -> dict:
    return x.model_dump(mode="json", by_alias=True, exclude_none=True)


if __name__ == "__main__":
    srv.run("stdio")
