// Kuro OS - tự bật dịch vụ Revit MCP khi mở Revit (thay cho việc bấm nút "Revit MCP Switch").
// Plugin mcp-servers-for-revit v1.0.0 chỉ mở cổng 8080 khi người dùng bấm nút (Core/MCPServiceConnection.cs gọi
// SocketService.Initialize(uiApp) rồi Start()). Add-in này làm đúng hai bước đó ở lần Revit rảnh đầu tiên, qua reflection
// nên không phụ thuộc phiên bản DLL của plugin. Lỗi thì ghi Trace, không làm phiền người dùng.
using System;
using System.Linq;
using System.Reflection;
using Autodesk.Revit.UI;
using Autodesk.Revit.UI.Events;

namespace KuroRevitMcp
{
    public class TuBat : IExternalApplication
    {
        private static bool _daChay;

        public Result OnStartup(UIControlledApplication app)
        {
            app.Idling += LanDau;
            return Result.Succeeded;
        }

        private static void LanDau(object sender, IdlingEventArgs e)
        {
            if (_daChay || sender is not UIApplication ui) return;
            _daChay = true;
            ui.Idling -= LanDau;
            try
            {
                var asm = AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(a => a.GetName().Name == "RevitMCPPlugin");
                var t = asm?.GetType("revit_mcp_plugin.Core.SocketService");
                if (t == null) return;   // chưa cài plugin Revit MCP
                var sv = t.GetProperty("Instance", BindingFlags.Public | BindingFlags.Static)?.GetValue(null);
                if (sv == null || (bool)(t.GetProperty("IsRunning")?.GetValue(sv) ?? false)) return;
                t.GetMethod("Initialize")?.Invoke(sv, new object[] { ui });
                t.GetMethod("Start")?.Invoke(sv, null);
            }
            catch (Exception ex)
            {
                System.Diagnostics.Trace.WriteLine("[Kuro] Tự bật Revit MCP lỗi: " + ex);
            }
        }

        public Result OnShutdown(UIControlledApplication app) => Result.Succeeded;
    }
}
