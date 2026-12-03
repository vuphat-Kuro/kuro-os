using System;
using System.Collections.Generic;
using System.IO;
using System.Diagnostics;
using System.Runtime.InteropServices;
using AcadApp = Autodesk.AutoCAD.ApplicationServices.Core.Application;

namespace Pkttc.Cad
{
    /// <summary>
    /// Menu KTTC tren thanh menu AutoCAD, chung cho PKTTC.CAD va TextHub (Convert Font):
    /// KTTC > Chung > ... va KTTC > Doi font sang Unicode > ... Moi muc ghi "Ten tieng Viet [tab] LENH GOC".
    /// Tao moi lan AutoCAD khoi dong khi AutoCAD ranh, khong sua tep CUIX. Menu "Text" cu cua TextHub (neu no tao truoc) bi thay.
    /// C# 5 (csc 4.0): khong dung ?. / noi chuoi $"".
    /// </summary>
    internal static class MenuKttc
    {
        private const string MenuName = "KTTC";
        private const string GroupChung = "Chung";

        private sealed class Node
        {
            public string Name, Cmd, Help;
            public List<Node> Kids;
            public bool Sep;
        }

        private static Node M(string name, string cmd, string help) { return new Node { Name = name, Cmd = cmd, Help = help }; }
        private static Node G(string name, params Node[] kids) { return new Node { Name = name, Kids = new List<Node>(kids) }; }
        private static Node S() { return new Node { Sep = true }; }

        // LENH-BEGIN (sinh tu nguon/tao_menu.py, dung sua tay)
        private static List<Node> Chung()
        {
            return new List<Node>
            {
                G("Chuẩn PT-CAD",
                    M("Khởi tạo bản vẽ chuẩn", "PKCAD_INIT", "Tạo 76 Master Layer, 4 TextStyle Arial, DimStyle D/DA3/DM, LTSCALE = 1"),
                    M("Kiểm toán bản vẽ", "PKCAD_AUDIT", "Quét ModelSpace và mọi Layout: tỷ lệ BYLAYER, Dim Override, Viewport khóa/NoPlot, XREF đường tuyệt đối. Chỉ đọc"),
                    M("Khóa Viewport sang GN-VPORT-NP", "PKCAD_FIX_VPORT", "Khóa mọi Viewport trên mọi Layout (kể cả Layer khóa) và chuyển sang layer không in GN-VPORT-NP"),
                    M("Liệt kê Dim sửa tay số đo", "PKCAD_DIM_OVERRIDES", "Liệt kê Dimension bị ghi đè số đo để soát lại. Không tự xóa"),
                    M("Tìm Dim bị ghi đè (FakeDims)", "FAKEDIMS", "Tìm các Dimension có số đo bị sửa tay (Find Dimension Overrides)"),
                    S(),
                    M("Khởi tạo 76 Layer, 4 TextStyle, Dim (LISP)", "111", "Chọn nhóm General/Road/Bridge/Temp/All và đơn vị mm/m"),
                    M("Nạp giao diện chuẩn", "LGDC", "Nạp giao diện (workspace) chuẩn của phòng"),
                    M("Nạp cài đặt Options chuẩn", "LOPC", "Nạp cài đặt Options chuẩn của phòng"),
                    S(),
                    M("Đưa Dim về chuẩn PT-CAD", "SDS", "Đưa các Dim được chọn về chuẩn: Arial, BYLAYER, chữ 2.5/2.0 mm"),
                    M("Cập nhật Dim, Block, Text theo DIMSCALE", "UP", "Cập nhật Dim, Block, Text (4 style Arial PT-CAD) theo DIMSCALE"),
                    M("Cập nhật mọi Viewport/Layout", "SUP", "Tự chạy UP và DimStyle cho tất cả Viewport/Layout"),
                    S(),
                    G("Gom về Layer chuẩn",
                        M("Gom tất cả (Hatch, Text, Leader, Dim)", "SL", "Gom HATCH về AN-HATCH, TEXT về AN-TEXT/AN-TITLE-TXT, LEADER/DIM về AN-DIM (BYLAYER)"),
                        M("Gom Hatch", "CHL", "Gom HATCH về AN-HATCH"),
                        M("Gom Text", "CTL", "Gom TEXT/MTEXT về AN-TEXT hoặc AN-TITLE-TXT"),
                        M("Gom Dim", "CDL", "Gom DIMENSION về AN-DIM"),
                        M("Gom Leader về AN-DIM", "CLEL", "Chuyển toàn bộ LEADER về AN-DIM")),
                    M("Layer Director: bật", "LDON", "Tự đưa đối tượng mới vẽ về đúng Layer chuẩn theo lệnh"),
                    M("Layer Director: tắt", "LDOFF", "Tắt Layer Director"),
                    M("Chuyển OLE sang đơn sắc", "SETMONO", "Chuyển chất lượng in OLE2FRAME sang Monochrome")),
                G("Dim và Leader",
                    M("Dim thẳng theo trục", "DT", "Đo kích thước song song trục tọa độ (AN-DIM)"),
                    M("Dim bất kỳ", "DX", "Đo kích thước bất kỳ (AN-DIM)"),
                    M("Dim chiều dài cung", "DA", "Đo chiều dài cung tròn (AN-DIM)"),
                    M("Dim bán kính", "DR", "Đo bán kính (AN-DIM)"),
                    M("Dim đường kính", "DD", "Đo đường kính (AN-DIM)"),
                    M("Dim góc", "DG", "Đo góc (AN-DIM)"),
                    M("Dim bán kính dạng gập", "DJ", "Đo bán kính dạng Jogged (AN-DIM)"),
                    M("Dim liên tiếp", "DC", "Đo liên tiếp từ Dim gốc (AN-DIM)"),
                    M("Dim liên tiếp, chọn gốc", "DCS", "DIMCONTINUE chọn Dim gốc (AN-DIM)"),
                    M("Dim liên tiếp trên đường cong", "DLA", "Đo kích thước liên tiếp dọc theo đường cong"),
                    M("Nghiêng Dim", "DE", "Dimedit Oblique (AN-DIM)"),
                    M("Giống Dim", "DQ", "Căn các đường kích thước bằng nhau"),
                    M("Cắt chân đường kích thước", "DW", "Cắt chân đường kích thước theo phương bất kỳ"),
                    M("Dim nhanh (QDIM)", "QD", "Đo nhanh nhiều đối tượng (AN-DIM)"),
                    S(),
                    M("Đường tâm đường tròn", "CS", "Tạo đường tâm đường tròn (GN-AXIS-CL)"),
                    M("Đặt kích thước dấu tâm (DIMCEN)", "CR", "Đặt biến DIMCEN: kích thước dấu tâm đường tròn"),
                    S(),
                    M("Tạo DimStyle theo tỷ lệ", "DF", "Tạo/đặt DimStyle D<tỷ lệ> hoặc DM<tỷ lệ> (chữ Dim = Arial)"),
                    M("DimStyle theo tỷ lệ Viewport", "DFF", "Đặt DimStyle theo tỷ lệ Viewport hiện hành"),
                    S(),
                    M("Leader không ghi chú", "QW", "Tạo nhanh Leader không chứa ghi chú (AN-DIM)"),
                    M("Leader lấy chữ có sẵn", "QE", "Tạo nhanh Leader lấy text hoặc nhập mới (AN-DIM)")),
                G("Hatch",
                    M("Sao chép Hatch", "SW", "Chọn mẫu Hatch rồi sao chép vào vùng khác"),
                    M("Di chuyển Hatch", "SD", "Di chuyển Hatch sang vùng khác (chỉ xóa Hatch cũ khi tạo mới thành công)"),
                    M("Đổi góc Hatch", "SF", "Thay đổi góc Hatch"),
                    M("Ghép Hatch", "SR", "Ghép nhiều Hatch thành một (cần chọn ít nhất 2)"),
                    M("Đổi tỷ lệ Hatch", "SV", "Thay đổi tỷ lệ Hatch"),
                    M("Chia nhỏ Hatch", "SX", "Chia nhỏ Hatch thành các phần độc lập"),
                    M("Sửa Hatch (HATCHEDIT)", "SE", "Chạy thẳng lệnh sửa Hatch của AutoCAD")),
                G("Ký hiệu và nét vẽ",
                    M("Ký hiệu cao độ", "CD", "Chèn Block ký hiệu cao độ (AN-SYMB)"),
                    M("Ký hiệu độ dốc", "DS", "Chèn Block ký hiệu độ dốc (AN-SYMB)"),
                    M("Ký hiệu mực nước", "MN", "Chèn ký hiệu mực nước (AN-SYMB)"),
                    M("Ký hiệu mặt cắt", "WC", "Chèn Block ký hiệu mặt cắt (AN-SYMB)"),
                    M("Đường hàn", "DH", "Vẽ ký hiệu đường hàn (AN-SYMB)"),
                    S(),
                    M("Nét cắt Breakline", "R2", "Vẽ nét cắt kiểu Breakline (GN-BREAK)"),
                    M("Nét cắt cọc khoan nhồi, ống", "R3", "Vẽ mặt cắt cho CKN, đối tượng dạng ống (GN-BREAK)"),
                    M("Mũi tên lớn chú thích hướng", "R4", "Vẽ mũi tên lớn chú thích hướng (GN-BREAK)")),
                G("Layer và ẩn/hiện",
                    G("Chuyển đối tượng sang Layer 0-9",
                        M("Chuyển sang Layer 0", "0", "Chọn đối tượng, chuyển sang Layer 0, màu và nét BYLAYER"),
                        M("Chuyển sang Layer 1", "1", "Chọn đối tượng, chuyển sang Layer 1, màu và nét BYLAYER"),
                        M("Chuyển sang Layer 2", "2", "Chọn đối tượng, chuyển sang Layer 2, màu và nét BYLAYER"),
                        M("Chuyển sang Layer 3", "3", "Chọn đối tượng, chuyển sang Layer 3, màu và nét BYLAYER"),
                        M("Chuyển sang Layer 4", "4", "Chọn đối tượng, chuyển sang Layer 4, màu và nét BYLAYER"),
                        M("Chuyển sang Layer 5", "5", "Chọn đối tượng, chuyển sang Layer 5, màu và nét BYLAYER"),
                        M("Chuyển sang Layer 6", "6", "Chọn đối tượng, chuyển sang Layer 6, màu và nét BYLAYER"),
                        M("Chuyển sang Layer 7", "7", "Chọn đối tượng, chuyển sang Layer 7, màu và nét BYLAYER"),
                        M("Chuyển sang Layer 8", "8", "Chọn đối tượng, chuyển sang Layer 8, màu và nét BYLAYER"),
                        M("Chuyển sang Layer 9", "9", "Chọn đối tượng, chuyển sang Layer 9, màu và nét BYLAYER")),
                    G("Đặt Layer hiện hành 0-9",
                        M("Đặt Layer hiện hành 0", "00", "Đặt Layer 0 làm Layer hiện hành"),
                        M("Đặt Layer hiện hành 1", "11", "Đặt Layer 1 làm Layer hiện hành"),
                        M("Đặt Layer hiện hành 2", "22", "Đặt Layer 2 làm Layer hiện hành"),
                        M("Đặt Layer hiện hành 3", "33", "Đặt Layer 3 làm Layer hiện hành"),
                        M("Đặt Layer hiện hành 4", "44", "Đặt Layer 4 làm Layer hiện hành"),
                        M("Đặt Layer hiện hành 5", "55", "Đặt Layer 5 làm Layer hiện hành"),
                        M("Đặt Layer hiện hành 6", "66", "Đặt Layer 6 làm Layer hiện hành"),
                        M("Đặt Layer hiện hành 7", "77", "Đặt Layer 7 làm Layer hiện hành"),
                        M("Đặt Layer hiện hành 8", "88", "Đặt Layer 8 làm Layer hiện hành"),
                        M("Đặt Layer hiện hành 9", "99", "Đặt Layer 9 làm Layer hiện hành")),
                    S(),
                    M("Bật tất cả Layer", "AS", "LAYON: bật toàn bộ layer"),
                    M("Tắt Layer của đối tượng chọn", "AD", "LAYOFF: tắt layer của đối tượng được chọn"),
                    M("Chỉ hiện Layer của đối tượng chọn", "AF", "LAYISO: chỉ hiện layer của đối tượng được chọn"),
                    S(),
                    M("Ẩn đối tượng", "222", "Ẩn các đối tượng được chọn"),
                    M("Hiện lại đối tượng đã ẩn", "333", "Hiện lại các đối tượng đã bị ẩn"),
                    S(),
                    M("Đặt Layer/style hiện hành theo đối tượng", "HH", "Đặt Layer, màu, style hiện hành giống đối tượng chọn"),
                    M("Chọn Line theo chiều dài", "CLL", "Lọc chọn LINE có chiều dài nhỏ hơn hoặc bằng giá trị nhập"),
                    M("Đưa mọi đối tượng về Layer hiện hành", "BL1", "Chuyển toàn bộ đối tượng về Layer hiện hành, giữ nguyên màu")),
                G("Viewport và Layout",
                    M("Tạo Viewport", "VV", "Tạo khung Viewport trên layer GN-VPORT-NP (không in)"),
                    M("Đặt tỷ lệ Viewport", "VZ", "Đặt tỷ lệ Viewport và tạo Dim D<tỷ lệ>/DM<tỷ lệ>"),
                    M("Đặt tỷ lệ dạng N/M", "VZZ", "Đặt tỷ lệ Viewport dạng N/M (vd 2/1)"),
                    S(),
                    M("Khóa Viewport", "VA", "Khóa khung nhìn Viewport (quét chọn được nhiều khung)"),
                    M("Mở khóa Viewport", "VS", "Mở khóa khung nhìn Viewport (quét chọn được nhiều khung)"),
                    M("Cắt Viewport", "VD", "Cắt khung nhìn Viewport bằng đa giác hoặc đối tượng"),
                    M("Đối tượng kín thành Viewport", "VF", "Chuyển Polyline/Circle kín thành Viewport (GN-VPORT-NP)"),
                    S(),
                    M("Bật khung Viewport", "VB", "Bật hiển thị khung Viewport (quét chọn được)"),
                    M("Tắt khung Viewport", "VC", "Tắt hiển thị khung Viewport (quét chọn được)"),
                    S(),
                    M("Đường bao Viewport", "VPO", "Tạo Polyline bao quanh Viewport trên Layout"),
                    M("Đường bao Viewport trong Model", "VPOL", "Vẽ phạm vi Viewport trong Model"),
                    M("Đường bao mọi Viewport", "VPOA", "Vẽ phạm vi tất cả Viewport trong Model"),
                    S(),
                    M("Chuyển Model/Layout", "TT", "Chuyển qua lại Model/Layout (giữ chuẩn LTSCALE = 1)"),
                    M("Chuyển nhanh sang Layout", "TTT", "Chuyển nhanh sang Layout bất kỳ bằng danh sách"),
                    M("Bật/tắt thanh tab tệp", "(if (= (getvar \"FILETABSTATE\") 0) (command \"_.FILETAB\") (command \"_.FILETABCLOSE\"))", "Bật hoặc tắt thanh tab các bản vẽ đang mở")),
                G("Sao chép, di chuyển, xoay, tỷ lệ",
                    M("Sao chép (chọn trước)", "C", "COPY nhiều lần, chọn quét trước (Enter lấy tập chọn trước)"),
                    M("Di chuyển (chọn trước)", "R", "MOVE, chọn quét trước"),
                    M("Xoay (chọn trước)", "RO", "ROTATE, chọn quét trước"),
                    M("Kéo giãn (chọn trước)", "S", "STRETCH, chọn quét trước"),
                    M("Tỷ lệ (chọn trước)", "SC", "SCALE, chọn quét trước"),
                    M("Lấy đối xứng (chọn trước)", "RF", "MIRROR, chọn quét trước"),
                    M("Thứ tự hiển thị (chọn trước)", "DRO", "DRAWORDER, chọn quét trước"),
                    M("Tỷ lệ theo Reference", "SCR", "SCALE với Reference theo điểm gốc và giá trị chỉ định"),
                    M("Chọn lại tập chọn trước", "S1", "Chọn lại tập đối tượng vừa chọn"),
                    S(),
                    M("Xoay theo Reference", "WR", "Xoay đối tượng theo phương bất kỳ (Reference)"),
                    M("Xoay 30°", "30", "Xoay đối tượng 30 độ"),
                    M("Xoay 45°", "45", "Xoay đối tượng 45 độ"),
                    M("Xoay 60°", "60", "Xoay đối tượng 60 độ"),
                    M("Xoay 90°", "90", "Xoay đối tượng 90 độ"),
                    M("Xoay 180°", "180", "Xoay đối tượng 180 độ"),
                    M("Xoay nhiều đối tượng", "ROT", "Xoay nhiều đối tượng quanh tâm riêng theo góc nhập"),
                    M("Tỷ lệ X, Y tùy chọn", "SCS", "Scale đối tượng với tỷ lệ X, Y tùy chọn"),
                    S(),
                    M("Mảng đánh số tăng dần", "INCARRAY", "Tạo mảng đối tượng kèm số tăng dần"),
                    M("Mảng đánh số tăng dần (động)", "INCARRAYD", "Phiên bản động của INCARRAY"),
                    M("Sao chép tăng giảm (C1)", "C1", "Copy tăng, giảm dần nội dung"),
                    M("Sao chép tăng giảm (C2)", "C2", "Copy tăng, giảm dần nội dung, kiểu 2"),
                    M("Sao chép tăng giảm (1C)", "1C", "Copy tăng, giảm dần nội dung, kiểu 3")),
                G("Block",
                    M("Chèn Block từ thư viện", "CB", "Chèn Block từ thư viện có xem trước (Preview_IOD)"),
                    M("Block nhanh B", "B", "Tạo Block nhanh"),
                    M("Block nhanh BB", "BB", "Tạo Block nhanh, kiểu BB"),
                    M("Block nhanh QB", "QB", "Tạo Block nhanh, kiểu QB"),
                    S(),
                    M("Đổi điểm chèn Block", "CBP", "Đổi điểm chèn Block, giữ tọa độ điểm chèn"),
                    M("Đổi điểm chèn, giữ vị trí", "CBPR", "Đổi điểm chèn Block, giữ nguyên vị trí tương đối"),
                    M("Đưa điểm chèn về tâm", "JBP", "Đưa điểm chèn về tâm của Block"),
                    M("Scale Block tại điểm chèn", "SCI", "Scale nhiều Block tại điểm chèn của từng Block"),
                    S(),
                    M("Sao chép và đổi tên Block", "CRB", "Nhân bản Block thành tên mới để sửa độc lập"),
                    M("Đổi tên Block đã chọn", "RB", "Đổi tên Block được chọn"),
                    M("Đổi tên toàn bộ Block", "DTB", "Đổi tên Block đã chọn hoặc toàn bộ Block trong bản vẽ"),
                    S(),
                    M("Thêm đối tượng vào Block", "ADDTOBLOCK", "Thêm nhanh đối tượng vào Block không cần Block Editor"),
                    M("Sửa thuộc tính Block hàng loạt", "BATTE", "Batch Attribute Editor: sửa thuộc tính Block nhiều bản vẽ"),
                    M("Phá Block giữ nguyên chữ", "PBURST", "Burst: phá Block thuộc tính, giữ Text, Style, Layer"),
                    M("Phá Block (NBURST)", "NBURST", "Burst kiểu không phá thuộc tính"),
                    S(),
                    M("Lấy thuộc tính từ đối tượng khác", "STEAL", "Steal: lấy Layer, Block, DimStyle, Linetype từ bản vẽ khác"),
                    M("Steal: lấy tất cả", "STEALALL", "Lấy toàn bộ đối tượng từ bản vẽ nguồn"),
                    M("Steal: lấy gần nhất", "STEALLAST", "Lấy lại nguồn Steal vừa dùng"),
                    M("Steal: bản vẽ mẫu", "STEALTEMPLATE", "Lấy từ một bản vẽ mẫu"),
                    M("Steal: các bản vẽ mẫu", "STEALTEMPLATES", "Lấy từ nhiều bản vẽ mẫu")),
                G("Chữ và số liệu",
                    M("Kiểu chữ nhanh", "ST", "Hiệu chỉnh nhanh TextStyle"),
                    M("Sửa chữ nhanh", "ED", "Sửa nhanh nội dung và kiểu chữ của Text/MText"),
                    M("Sắp xếp chữ", "SXT", "Sắp xếp Text, MText theo vị trí"),
                    M("Đổi kiểu chữ hàng loạt", "CHANGETEXTSTYLE", "Đổi hàng loạt TextStyle trên toàn bản vẽ"),
                    S(),
                    M("Đánh số thứ tự (STT)", "STT", "Đánh số thứ tự tăng dần cho Text, Attribute, Block (Lee Mac)"),
                    M("Đánh số và cộng trừ nội dung", "STT2", "Đánh STT và cộng trừ nội dung Text/Att/Dim"),
                    M("Thêm bớt nội dung (FT)", "FT", "Thêm bớt nội dung Text, Att, Dim"),
                    M("Hướng dẫn STT2", "HELP_STT2", "Hướng dẫn bộ lệnh STT2, FT, C1, C2, 1C"),
                    S(),
                    M("Tính toán trên Text số", "TC", "TextCalc: tính toán biểu thức trực tiếp từ các số Text"),
                    M("Tính toán trên Text số (đầy đủ)", "TEXTCALC", "TextCalc bản đầy đủ"),
                    M("Tìm chữ theo nội dung", "FINDTEXTSTR", "Tìm TEXT/MTEXT theo chuỗi nội dung"),
                    M("Tìm và thay thế chữ, Block", "BFIND", "BFind: tìm, thay thế Text/MText/Att/Block, hỗ trợ wildcard"),
                    M("Xuất Text ra tệp TXT", "XT", "Xuất nội dung/tọa độ Text ra tệp văn bản"),
                    M("Xuất Text sang Excel", "TEXTOEXCEL", "Bóc tách hàng loạt Text xuất sang Excel"),
                    S(),
                    G("Đổi bảng mã sang Unicode",
                        M("Đổi TEXT/MTEXT TCVN3 sang Unicode", "T2U", "Chuyển TEXT/MTEXT từ TCVN3 sang Unicode giữ kiểu chữ"),
                        M("Đổi TCVN3 sang Unicode (bản 2)", "T2U2", "Chuyển TCVN3 sang Unicode, bản 2"),
                        M("Viết hoa chữ cái đầu câu (TCVN3)", "UABC", "Viết hoa chữ cái đầu câu cho chữ TCVN3"),
                        M("Viết hoa chữ cái đầu câu", "3UT", "Chuẩn hóa chữ hoa đầu câu"),
                        M("Đổi mã %%nnn sang ký tự", "CF%", "Chuyển mã %%nnn trong Text sang ký tự"),
                        M("Đổi font (VFC)", "VFC", "Đổi font cũ sang Unicode, chọn đối tượng"),
                        M("Đổi font toàn bản vẽ (VFCA)", "VFCA", "Đổi font cũ sang Unicode cho toàn bản vẽ"),
                        M("Đổi font (C2U)", "C2U", "Bí danh của VFC"),
                        M("Sửa lỗi font (FIXFONT)", "FIXFONT", "Sửa lỗi font tiếng Việt trong bản vẽ"),
                        M("Sửa lỗi font (AJSFIXFONT)", "AJSFIXFONT", "Sửa lỗi font tiếng Việt, kiểu AJS"))),
                G("Đường nét và Polyline",
                    M("Đưa đối tượng về Polyline (E1)", "E1", "Chuyển đối tượng về Polyline, kiểu 1"),
                    M("Đưa đối tượng về Polyline (E2)", "E2", "Chuyển đối tượng về Polyline, kiểu 2"),
                    M("Nối thành Polyline", "C2P", "Nối Line, Arc rời rạc thành Polyline liên tục"),
                    M("Đổi độ rộng Polyline", "WD", "Thay đổi độ rộng Polyline"),
                    M("Tạo đường bao kín", "BOU", "Tạo Polyline biên từ điểm chọn trong vùng kín"),
                    M("Đường bao ngoài đối tượng", "OUTLINE", "Tạo đường bao ngoài (silhouette) cho tập đối tượng"),
                    M("Đối tượng sang Wipeout", "OB2WO", "Chuyển Circle, Ellipse, LWPolyline sang Wipeout"),
                    S(),
                    M("Cắt nhiều đối tượng", "MTR", "Cắt nhiều đối tượng bằng dao cắt, chọn theo phía"),
                    M("Bẻ gãy tại điểm giao", "BRK", "ObjectBreak: tạo khe hở tại giao điểm"),
                    M("Bẻ gãy đối tượng (BRKO)", "BRKO", "ObjectBreak kiểu chọn đối tượng"),
                    M("Chọn chuỗi đối tượng nối tiếp", "CSE", "ChainSel: chọn chuỗi đối tượng nối tiếp"),
                    S(),
                    M("Offset hai phía", "DOF", "DoubleOffset: offset đồng thời hai phía hoặc nhiều cự ly"),
                    M("Offset hai phía (DOUBLEOFFSET)", "DOUBLEOFFSET", "DoubleOffset bản đầy đủ"),
                    M("Thêm bớt đỉnh Polyline", "VTX", "Thêm bớt đỉnh Polyline siêu tốc"),
                    M("Thêm bớt đỉnh (VTX1)", "VTX1", "Thêm bớt đỉnh Polyline, kiểu 1"),
                    S(),
                    G("Mũi tên chỉ hướng",
                        M("Mũi tên 1", "AR1", "Vẽ mũi tên chỉ hướng kiểu 1 (Lee Mac)"),
                        M("Mũi tên 2", "AR2", "Vẽ mũi tên chỉ hướng kiểu 2"),
                        M("Mũi tên 3", "AR3", "Vẽ mũi tên chỉ hướng kiểu 3"),
                        M("Mũi tên 4", "AR4", "Vẽ mũi tên chỉ hướng kiểu 4"),
                        M("Mũi tên 5", "AR5", "Vẽ mũi tên chỉ hướng kiểu 5"),
                        M("Mũi tên 6", "AR6", "Vẽ mũi tên chỉ hướng kiểu 6"),
                        M("Mũi tên 7", "AR7", "Vẽ mũi tên chỉ hướng kiểu 7"),
                        M("Mũi tên dọc Polyline", "ARROW_ON_POLYLINE", "Vẽ mũi tên dọc theo Polyline"),
                        M("Cài đặt mũi tên cung", "AARCSETTINGS", "Cài đặt cho mũi tên dạng cung"))),
                G("Chọn lọc đối tượng",
                    M("Lọc nhanh đối tượng", "QF", "Quick Filter: lọc đối tượng theo thuộc tính (có True Color)"),
                    M("Lọc nhanh Block", "QF1", "Quét vùng chọn các đối tượng Block"),
                    M("Chọn đối tượng giống mẫu", "SO", "Chọn mọi đối tượng cùng loại với đối tượng mẫu"),
                    M("Chọn nhiều kiểu đối tượng", "SSE", "Chọn nhiều kiểu đối tượng từ hộp danh sách"),
                    M("Dóng đối tượng theo điểm chuẩn", "SXD", "Chọn đối tượng rồi dóng theo điểm chuẩn")),
                G("Cầu đường - chuyên ngành",
                    G("Tọa độ và cao độ",
                        M("Pick tọa độ", "THE", "Pick tọa độ VN-2000 và ghi chú"),
                        M("Pick tọa độ và cao độ", "THZ", "Pick tọa độ và cao độ mốc thi công"),
                        M("Ghi tọa độ lên bản vẽ", "TD", "Ghi bảng tọa độ đỉnh tim tuyến, cọc khoan nhồi"),
                        M("Đưa cao độ Z về 0", "VE0", "Đưa cao độ Z của các đối tượng về 0"),
                        M("Nội suy cao độ", "NSCD", "Nội suy cao độ giữa hai mốc theo khoảng cách"),
                        M("Cộng trừ giá trị Text số", "CTD", "Cộng trừ giá trị số của hàng loạt Text (cao độ, cự ly)"),
                        M("Bắt điểm chuẩn", "BD", "Đặt chế độ bắt điểm OSnap chuẩn của phòng"),
                        M("Bật bắt điểm đầy đủ", "BDA", "Bật toàn bộ OSnap")),
                    G("Trắc ngang",
                        M("Tính cao độ trắc ngang", "TCD", "Tính cao độ trắc ngang theo độ dốc mặt cắt"),
                        M("Cài đặt tính cao độ", "TCS", "Mở hộp thoại cài đặt tính cao độ trắc ngang"),
                        M("Cập nhật cao độ trắc ngang", "CNCD", "Cập nhật cao độ trắc ngang"),
                        M("Hướng dẫn trắc ngang", "HELP_TCD", "Hướng dẫn bộ lệnh tính cao độ trắc ngang"),
                        M("Vẽ đường tự nhiên trên trắc ngang", "VTN", "Vẽ đường đo đạc lên trắc ngang theo gốc địa phương"),
                        M("Mái ta luy", "RTL", "Vẽ mái ta luy")),
                    G("Diện tích và chiều dài",
                        M("Diện tích: 1 điểm", "DT1", "Tính diện tích, pick một điểm trong vùng kín"),
                        M("Diện tích: nhiều điểm", "DT2", "Tính diện tích, pick nhiều điểm"),
                        M("Diện tích: từng đối tượng", "DT3", "Tính diện tích nhiều đối tượng, riêng lẻ"),
                        M("Diện tích: cộng gộp", "DT4", "Tính diện tích nhiều đối tượng, cộng gộp"),
                        M("Thiết lập tính diện tích", "T1", "Thiết lập bộ lệnh tính diện tích"),
                        M("Hướng dẫn tính diện tích", "HELP_DT", "Hướng dẫn bộ lệnh DT1..DT4, T1"),
                        M("Tổng diện tích Polyline", "TDT", "Tính tổng diện tích nhiều Polyline kín"),
                        M("Tổng diện tích (số lẻ)", "TDTDEC", "Tổng diện tích Polyline, chọn số lẻ"),
                        M("Tổng diện tích (TONGDIENTICH)", "TONGDIENTICH", "Tính tổng diện tích Polyline kín"),
                        M("Diện tích bằng pick điểm", "SS", "Tính tổng diện tích bằng pick điểm và ghi Text"),
                        M("Tổng chiều dài", "TL", "Đo và tính tổng chiều dài hàng loạt đối tượng"),
                        M("Tổng chiều dài (TLT)", "TLT", "Tổng chiều dài, kiểu TLT")),
                    G("Cấu kiện và chi tiết",
                        M("Rải đối tượng dọc đường", "RDT", "Rải cấu kiện (cọc tiêu, chân giáo, dầm) dọc Polyline"),
                        M("Trích chi tiết", "TCT", "Trích chi tiết cấu kiện phóng to theo tỷ lệ"),
                        M("Vẽ hình chiếu thép hình", "HC", "Vẽ hình chiếu thép hình STS (I, H, U, V, C)"))),
                G("In ấn",
                    M("In nhiều bản vẽ nhanh", "INN", "Quickly Print: in nhiều khung tên của bản vẽ"),
                    M("In Preview để copy sang Excel", "INP", "In Preview để copy hình từ CAD sang Excel"),
                    M("Xóa tên máy in đã lưu (INN)", "XOATENMAYINREG", "Xóa thông tin INN lưu trong registry khi lỗi Automation")),
                G("Dọn bản vẽ",
                    M("Purge sạch", "PUA", "Purge tất cả đối tượng không dùng (3 lượt)"),
                    M("Dọn bản vẽ hàng loạt", "BPURGE", "Batch Purge: RegApp, Zero-length, Text rỗng, DGN"),
                    M("Purge tất cả", "PURGEALL", "Purge toàn bộ đối tượng không dùng"),
                    M("Xóa DGN thừa", "PURGEDGN", "Xóa các đối tượng DGN thừa"),
                    M("Đóng bản vẽ nhanh", "CQ", "Đóng bản vẽ hiện hành, hỏi lưu nếu cần")),
                G("Lệnh tắt AutoCAD",
                    M("Circle", "CC", "CIRCLE"),
                    M("Đo khoảng cách", "FF", "DIST"),
                    M("Extend", "X", "EXTEND"),
                    M("Fillet", "A", "FILLET"),
                    M("Line", "F", "LINE"),
                    M("Match Properties", "FE", "MATCHPROP"),
                    M("Offset", "QQ", "OFFSET"),
                    M("Pline", "FR", "PLINE"),
                    M("Polyline 3D", "3FR", "3DPOLY"),
                    M("MText", "RT", "MTEXT (Layer AN-TEXT)"),
                    M("Text", "T", "TEXT (Layer AN-TEXT)"),
                    M("Quick Properties", "T4", "QUICKPROPERTIES"),
                    M("Undo", "Q", "U"),
                    M("Lengthen động", "DY", "LENGTHEN Dynamic"),
                    M("Xline ngang/dọc", "XZ", "XLINE"),
                    M("Xline ngang", "ZX", "XLINE Horizontal"),
                    M("Xline dọc", "ZXX", "XLINE Vertical"),
                    M("Đổi UCS", "CCS", "UCS"),
                    M("Break line", "WW", "BREAKLINE (Express Tools)"),
                    M("Viewport scale", "GG", "VPSCALE"),
                    M("Explode nhiều đối tượng", "XX", "EXPLODE không hỏi (quét chọn được)"),
                    M("Bật/tắt Quick Properties", "QR", "Bật/tắt QPMODE")),
                G("Công cụ ngoài (VLX/FAS)",
                    M("Tính diện tích, tọa độ (DTA)", "DTA", "Tính diện tích và tọa độ chuyên sâu"),
                    M("Máy tính biểu thức (CAC)", "CAC", "Tính biểu thức hình học, xuất kết quả"),
                    M("Chia Polyline tại giao điểm (AVT)", "AVT", "Tự cắt chia Polyline tại các điểm giao cắt"),
                    M("In hàng loạt (MPL)", "MPL", "In hàng loạt Model và Layout theo khung tên"),
                    M("Đổi font (CF)", "CF", "Chuyển font (bản miễn phí)"),
                    M("Đổi font (CONVERTFONT)", "CONVERTFONT", "Convert font"),
                    M("Công cụ VLX", "VLX", "Công cụ VLX")),
                S(),
                M("Danh mục lệnh (??)", "??", "In danh mục các lệnh chuẩn trên dòng lệnh"),
                M("Nạp lại LISP và chuẩn", "PKCAD_RELOAD", "Nạp nóng lại pkttc_standard.json và toàn bộ AutoLISP, không cần tắt AutoCAD"),
                M("Kiểm tra bản mới", "PKCAD_CHECK_UPDATE", "Đối chiếu phiên bản đang chạy với gói Kuro trên máy"),
                M("Phiên bản", "PKCAD_ABOUT", "Hiện phiên bản, nhánh .NET đang nạp")
            };
        }
        // LENH-END

        private static List<Node> DoiFont()
        {
            return new List<Node>
            {
                M("Mở bảng đổi font", "PKTEXTUI", "Mở bảng TextHub dock bên phải: quét chữ, xem trước và đổi TCVN3/VNI sang Unicode, font, kho font, trợ lý Kuro"),
                S(),
                M("Quét chữ, xuất tệp JSON", "PKTEXTSCAN", "Quét mọi loại chữ (TEXT, MTEXT, ATTRIB, MLEADER, DIMENSION, ô bảng), nhận bảng mã, ghi tệp JSON. Chỉ đọc"),
                M("Tóm tắt kết quả quét", "PKTEXTAUDIT", "In tóm tắt số lượng chữ theo bảng mã và cờ lỗi trên dòng lệnh. Chỉ đọc"),
                M("Lập kế hoạch đổi sang Unicode", "PKTEXTPLAN", "Lập kế hoạch đổi chữ TCVN3/VNI sang Unicode, ghi tệp JSON để xem lại. Chỉ đọc"),
                M("Áp dụng kế hoạch đã lập", "PKTEXTAPPLY", "Áp dụng tệp kế hoạch JSON: hỏi YES, sao lưu bản vẽ vào _backup, hoàn tác bằng U"),
                M("Lập kế hoạch và đổi ngay", "PKTEXTFIX", "Lập kế hoạch rồi áp dụng luôn: hỏi YES, sao lưu, hoàn tác bằng U"),
                S(),
                M("Báo cáo font, đối chiếu kho", "PKTEXTFONT", "Liệt kê font của Style và mã font trong MTEXT, báo font thiếu, gợi ý thay. Chỉ đọc"),
                M("Thay font Style bị thiếu", "PKTEXTFONTSUB", "Thay font của các Style bị thiếu bằng font có sẵn: hỏi YES, sao lưu, hoàn tác bằng U"),
                M("Dọn Style chữ không dùng", "PKTEXTPURGE", "Xóa các Style chữ không còn dùng (trừ Standard): hỏi YES, sao lưu, hoàn tác bằng U"),
                S(),
                M("Mở cổng cho trợ lý Kuro", "PKTEXTBRIDGE", "Mở cổng để trợ lý Kuro đọc và lập kế hoạch; mọi thao tác ghi đều hỏi lại bạn bằng hộp thoại Yes/No"),
                M("Đóng cổng Kuro", "PKTEXTBRIDGESTOP", "Đóng cổng trợ lý Kuro"),
                M("Phiên bản và trạng thái", "PKTEXTABOUT", "Hiện phiên bản TextHub, danh sách lệnh, số tệp trong kho font và trạng thái cổng trợ lý")
            };
        }

        private static void Fill(dynamic pm, List<Node> items)
        {
            foreach (Node n in items)
            {
                if (n.Sep) { pm.AddSeparator((int)pm.Count); continue; }
                if (n.Kids != null)
                {
                    dynamic sub = pm.AddSubMenu((int)pm.Count, n.Name);
                    Fill(sub, n.Kids);
                    continue;
                }
                // Ctrl+C that (ma 3): qua COM, chuoi "^C^C" khong duoc dich. Tab: ten ben trai, lenh goc canh phai
                dynamic mi = pm.AddMenuItem((int)pm.Count, n.Name + "\t" + n.Cmd, "\u0003\u0003" + n.Cmd + " ");
                try { mi.HelpString = n.Help; } catch (Exception) { }
            }
        }

        [DllImport("ole32.dll")]
        private static extern int CLSIDFromProgID([MarshalAs(UnmanagedType.LPWStr)] string progId, out Guid clsid);

        [DllImport("oleaut32.dll")]
        private static extern int GetActiveObject(ref Guid rclsid, IntPtr reserved, [MarshalAs(UnmanagedType.IUnknown)] out object ppunk);

        /// <summary>COM AcadApplication cua CHINH tien trinh nay (khong can acmgd.dll, dung chung .NET 4.8 va .NET 8). null neu khong lay duoc.</summary>
        private static dynamic GetAcadApp()
        {
            Guid clsid;
            object obj;
            if (CLSIDFromProgID("AutoCAD.Application", out clsid) != 0) return null;
            if (GetActiveObject(ref clsid, IntPtr.Zero, out obj) != 0 || obj == null) return null;
            dynamic app = obj;
            long hwnd = Convert.ToInt64(app.HWND);
            return hwnd == Process.GetCurrentProcess().MainWindowHandle.ToInt64() ? app : null; // co 2 AutoCAD dang mo: bo qua neu khong dung ban nay
        }

        private static string LabelOf(dynamic item)
        {
            try { return (string)item.Label; } catch (Exception) { return ""; }
        }

        /// <summary>Hen cai menu khi AutoCAD ranh (giao dien da san sang).</summary>
        public static void Schedule()
        {
            AcadApp.Idle += OnIdle;
        }

        private static int _tries;
        private static DateTime _next = DateTime.MinValue;

        private static void OnIdle(object sender, EventArgs e)
        {
            if (DateTime.Now < _next) return;
            bool done = true;
            try { done = Install(); }
            catch (Exception ex) { Log("loi: " + ex.Message); /* menu la phan tien ich: loi thi bo qua, lenh van go duoc */ }
            // AutoCAD khoi dong bang COM co the chua dang ky ROT o lan Idle dau: thu lai moi 2 giay, toi da 40 lan
            if (!done && ++_tries < 40) { _next = DateTime.Now.AddSeconds(2); return; }
            if (!done) Log("khong lay duoc AcadApplication cua tien trinh nay (da thu " + _tries + " lan)");
            AcadApp.Idle -= OnIdle;
        }

        private static void Log(string msg)
        {
            try
            {
                string dir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "PKTTC");
                Directory.CreateDirectory(dir);
                File.AppendAllText(Path.Combine(dir, "menu.log"), DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss") + " | menu KTTC " + msg + Environment.NewLine);
            }
            catch (Exception) { }
        }

        /// <summary>true = xong (hoac khong can thu lai); false = chua co COM AcadApplication, thu lai o lan Idle sau.</summary>
        private static bool Install()
        {
            dynamic app = GetAcadApp();
            if (app == null) return false;
            dynamic baseGroup = null;
            int ng = (int)app.MenuGroups.Count;
            for (int i = 0; i < ng; i++)
            {
                dynamic g = app.MenuGroups.Item(i);
                if (string.Equals((string)g.Name, "ACAD", StringComparison.OrdinalIgnoreCase)) { baseGroup = g; break; }
            }
            if (baseGroup == null) return false;

            dynamic menus = baseGroup.Menus;
            dynamic pm = null;
            int nm = (int)menus.Count;
            for (int i = 0; i < nm; i++)
            {
                dynamic existing = menus.Item(i);
                if (string.Equals((string)existing.Name, MenuName, StringComparison.OrdinalIgnoreCase)) { pm = existing; break; }
            }

            bool created = pm == null;
            if (created)
            {
                pm = menus.Add(MenuName);
            }
            else
            {
                // KTTC da co (TextHub tao truoc): bo nhom "Text" cu cua no, tranh them lan 2 khi nap lai
                for (int i = (int)pm.Count - 1; i >= 0; i--)
                {
                    dynamic it = pm.Item(i);
                    string lb = LabelOf(it);
                    if (lb == GroupChung) return true;
                    if (lb == "Text") { try { it.Delete(); } catch (Exception) { } }
                }
            }

            List<Node> tree = new List<Node> { G(GroupChung, Chung().ToArray()) };
            string ver = "";
            try { ver = (string)app.Version; } catch (Exception) { }
            if (ver.StartsWith("23.1")) tree.Add(G("Đổi font sang Unicode", DoiFont().ToArray())); // TextHub chi chay tren AutoCAD 2020 (R23.1)
            Fill(pm, tree);
            if (created) pm.InsertInMenuBar((int)app.MenuBar.Count);
            Log("da tao: " + (created ? "menu KTTC moi" : "them vao menu KTTC san co") + ", AutoCAD " + ver);
            return true;
        }
    }
}
