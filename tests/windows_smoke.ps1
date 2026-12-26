# Installs Alaca silently, runs the real program and checks the Windows-only parts.
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public class U { [DllImport("user32.dll")] public static extern int GetWindowLong(IntPtr h, int i); }
"@
New-Item -ItemType Directory -Force shots | Out-Null
function Shot($name) {
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $i = New-Object System.Drawing.Bitmap $b.Width, $b.Height
  [System.Drawing.Graphics]::FromImage($i).CopyFromScreen(0, 0, 0, 0, $i.Size)
  $i.Save("$pwd\shots\$name.png")
}
function Check($ok, $what) { if ($ok) { "ok   $what" } else { Shot "failed"; throw "FAILED $what" } }

$dir = "$env:LOCALAPPDATA\Programs\Alaca"
Start-Process dist\Alaca-Setup.exe "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART" -Wait
Check (Test-Path "$dir\Alaca.exe") "installer"
$env:PATH = "C:\Windows\System32;C:\Windows;C:\Windows\System32\WindowsPowerShell\v1.0"  # no build tools around

$data = "$env:LOCALAPPDATA\alaca"
New-Item -ItemType Directory -Force $data | Out-Null
$now = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
$today = Get-Date -Format "yyyy-MM-dd"
$json = '{"version":1,"tasks":[{"title":"Timer test","date":"' + $today + '","timer_end":' + ($now + 25) + ',"timer_total":900},{"title":"Other","date":"' + $today + '","important":true}]}'
[IO.File]::WriteAllText("$data\tasks.json", $json)
[IO.File]::WriteAllText("$data\settings.json", '{"above":true,"sticky":false,"lang":"de"}')

$p = Start-Process "$dir\Alaca.exe" -PassThru
Start-Sleep 14
$p.Refresh()
Check (-not $p.HasExited) "program runs"
Check ($p.MainWindowTitle -eq "Alaca") "window is open"
Check (([U]::GetWindowLong($p.MainWindowHandle, -20) -band 8) -ne 0) "always on top"
Shot "running"
$q = Start-Process "$dir\Alaca.exe" -PassThru
Check ($q.WaitForExit(15000)) "second start hands over to the first"
$p.CloseMainWindow() | Out-Null
Start-Sleep 2
$p.Refresh()
Check (-not $p.HasExited -and $p.MainWindowHandle -eq 0) "closing with a timer hides the window"
Start-Sleep 20
$p.Refresh()
Check (-not $p.HasExited -and $p.MainWindowHandle -ne 0) "window comes back when the time is up"
Shot "alarm"
$saved = Get-Content "$data\tasks.json" -Raw -Encoding UTF8 | ConvertFrom-Json
Check ($saved.tasks[0].timer_end -eq 0) "tasks are saved"
Check (Test-Path "HKCU:\Software\Classes\AppUserModelId\io.github.canyorg.Alaca") "notifications registered"
Stop-Process $p
