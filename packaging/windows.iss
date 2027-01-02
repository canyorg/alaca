; Inno Setup recipe: iscc packaging\windows.iss
[Setup]
AppId=io.github.canyorg.Alaca
AppName=Alaca
AppVersion=1.9.1
AppPublisher=Can Yorgancıoğlu
AppPublisherURL=https://github.com/canyorg/alaca
DefaultDirName={autopf}\Alaca
DefaultGroupName=Alaca
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
LicenseFile=..\LICENSE
SetupIconFile=alaca.ico
UninstallDisplayIcon={app}\Alaca.exe
OutputDir=..\dist
OutputBaseFilename=Alaca-Setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked

[Files]
Source: "..\build\win\Alaca\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\Alaca"; Filename: "{app}\Alaca.exe"; AppUserModelID: "io.github.canyorg.Alaca"
Name: "{autodesktop}\Alaca"; Filename: "{app}\Alaca.exe"; AppUserModelID: "io.github.canyorg.Alaca"; Tasks: desktopicon

[Run]
Filename: "{app}\Alaca.exe"; Description: "{cm:LaunchProgram,Alaca}"; Flags: nowait postinstall skipifsilent
