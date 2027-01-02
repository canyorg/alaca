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
$json = '{"version":1,"tasks":[{"title":"Timer test","date":"' + $today + '","timer_end":' + ($now + 50) + ',"timer_total":900},{"title":"Other","date":"' + $today + '","important":true}]}'
[IO.File]::WriteAllText("$data\tasks.json", $json)
[IO.File]::WriteAllText("$data\settings.json", '{"above":true,"sticky":false,"lang":"de"}')

$p = Start-Process "$dir\Alaca.exe" -PassThru
Start-Sleep 14
$p.Refresh()
Check (-not $p.HasExited) "program runs"
Check ($p.MainWindowTitle -eq "Alaca") "window is open"
Check (([W]::GetWindowLong($p.MainWindowHandle, -20) -band 8) -ne 0) "always on top"
Shot "running"
$q = Start-Process "$dir\Alaca.exe" -PassThru
Check ($q.WaitForExit(15000)) "second start hands over to the first"
Start-Sleep 3  # the first one answers within a second
[W]::List()
$p.CloseMainWindow() | Out-Null
Start-Sleep 2
$p.Refresh()
Check (-not $p.HasExited) "closing with a timer keeps it running"
Check (-not [W]::Open($p.Id)) "closing with a timer hides the window"
$left = $now + 50 - [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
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
