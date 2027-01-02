# Installs Alaca silently, runs the real program and checks the Windows-only parts.
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type @"
using System; using System.Collections.Generic; using System.Runtime.InteropServices; using System.Text;
public class W {
  delegate bool CB(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumWindows(CB c, IntPtr l);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern int GetWindowTextW(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern int GetClassNameW(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint p);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern int GetWindowLong(IntPtr h, int i);
  [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, int[] r);
  [DllImport("user32.dll")] static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] static extern void mouse_event(uint f, int x, int y, uint d, UIntPtr e);
  public static string Spot(IntPtr h) { var r = new int[4]; GetWindowRect(h, r); return r[0] + "," + r[1]; }
  static void Press(int x, int y, int dx, int dy) {
    SetCursorPos(x, y); System.Threading.Thread.Sleep(300); mouse_event(2, 0, 0, 0, UIntPtr.Zero);
    for (int i = 1; i <= 8 && dx != 0; i++) { System.Threading.Thread.Sleep(60); SetCursorPos(x + dx * i / 8, y + dy * i / 8); }
    System.Threading.Thread.Sleep(100); mouse_event(4, 0, 0, 0, UIntPtr.Zero); System.Threading.Thread.Sleep(900);
  }
  // Points are counted from the middle of the window, or from its top left corner, shadow left out.
  public static void DragSky(IntPtr h) { var r = new int[4]; GetWindowRect(h, r); Press((r[0] + r[2]) / 2, r[1] + 130, 60, 30); }
  public static List<string> List() {
    var o = new List<string>();
    EnumWindows((h, l) => { var s = new StringBuilder(200); GetWindowTextW(h, s, 200);
      if (IsWindowVisible(h) && s.Length > 0) {
        uint p; GetWindowThreadProcessId(h, out p); var c = new StringBuilder(200); GetClassNameW(h, c, 200);
        o.Add("pid " + p + " class " + c + " title " + s); } return true; }, IntPtr.Zero);
    return o;
  }
  public static bool Open(int pid) { foreach (var s in List()) if (s.StartsWith("pid " + pid + " ") && s.EndsWith(" title Alaca")) return true; return false; }
}
"@
New-Item -ItemType Directory -Force shots | Out-Null
function Shot($name) {
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $i = New-Object System.Drawing.Bitmap $b.Width, $b.Height
  [System.Drawing.Graphics]::FromImage($i).CopyFromScreen(0, 0, 0, 0, $i.Size)
  $i.Save("$pwd\shots\$name.png")
}
function Check($ok, $what) { if ($ok) { "ok   $what" } else { Shot "failed"; Get-Content "$env:LOCALAPPDATA\alaca\error.log" -ErrorAction SilentlyContinue; [W]::List(); throw "FAILED $what" } }

$dir = "$env:LOCALAPPDATA\Programs\Alaca"
Start-Process dist\Alaca-Setup.exe "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART" -Wait
Check (Test-Path "$dir\Alaca.exe") "installer"
$env:PATH = "C:\Windows\System32;C:\Windows;C:\Windows\System32\WindowsPowerShell\v1.0"  # no build tools around

$data = "$env:LOCALAPPDATA\alaca"
New-Item -ItemType Directory -Force $data | Out-Null
$now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
$today = Get-Date -Format "yyyy-MM-dd"
$json = '{"version":1,"tasks":[{"title":"Timer test","date":"' + $today + '","timer_end":' + ($now + 70) + ',"timer_total":900},{"title":"Other","date":"' + $today + '","important":true}]}'
[IO.File]::WriteAllText("$data\tasks.json", $json)
[IO.File]::WriteAllText("$data\settings.json", '{"above":true,"sticky":true,"locked":true,"spot":[140,20],"lang":"de"}')

$p = Start-Process "$dir\Alaca.exe" -PassThru
Start-Sleep 14
$p.Refresh()
Check (-not $p.HasExited) "program runs"
Check ($p.MainWindowTitle -eq "Alaca") "window is open"
Check (([W]::GetWindowLong($p.MainWindowHandle, -20) -band 8) -ne 0) "always on top"
Check ([W]::Spot($p.MainWindowHandle) -eq "140,20") "pinned window is back in its place ($([W]::Spot($p.MainWindowHandle)))"
[W]::DragSky($p.MainWindowHandle)
Check ([W]::Spot($p.MainWindowHandle) -eq "140,20") "pinned window cannot be dragged"
Shot "running"
[System.Windows.Forms.SendKeys]::SendWait("^p"); Start-Sleep 1
[W]::DragSky($p.MainWindowHandle)
Check ([W]::Spot($p.MainWindowHandle) -ne "140,20") "unpinned window can be dragged ($([W]::Spot($p.MainWindowHandle)))"
$q = Start-Process "$dir\Alaca.exe" -PassThru
Check ($q.WaitForExit(15000)) "second start hands over to the first"
Start-Sleep 3  # the first one answers within a second
[W]::List()
$p.CloseMainWindow() | Out-Null
Start-Sleep 2
$p.Refresh()
Check (-not $p.HasExited) "closing with a timer keeps it running"
Check (-not [W]::Open($p.Id)) "closing with a timer hides the window"
$left = $now + 70 - [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
Check ($left -gt 0) "the timer was still running meanwhile ($left s left)"
Start-Sleep ($left + 5)
$p.Refresh()
Check ([W]::Open($p.Id)) "window comes back when the time is up"
Shot "alarm"
$saved = Get-Content "$data\tasks.json" -Raw -Encoding UTF8 | ConvertFrom-Json
Check ($saved.tasks[0].timer_end -eq 0) "tasks are saved"
Check (Test-Path "HKCU:\Software\Classes\AppUserModelId\io.github.canyorg.Alaca") "notifications registered"
Stop-Process $p
Get-Content "$data\error.log" -ErrorAction SilentlyContinue
