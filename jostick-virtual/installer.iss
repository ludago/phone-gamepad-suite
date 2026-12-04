#define MyAppName "Jostick Virtual"
#define MyAppExeName "JostickVirtual.exe"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "Luis Daniel Gómez"
#define MyAppURL "https://github.com/ludago/phone-gamepad-suite"

[Setup]
AppId={{B7D1E4A2-5C33-4F8A-9B21-7E3D4C5A6F90}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
DefaultDirName={autopf}\JostickVirtual
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=Output
OutputBaseFilename=JostickVirtual-Setup
SetupIconFile=assets\icon.ico
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
LicenseFile=LICENSE
UninstallDisplayName={#MyAppName} {#MyAppVersion}

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el escritorio"; GroupDescription: "Accesos directos:"; Flags: unchecked

[Files]
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "CHANGELOG.md"; DestDir: "{app}"; Flags: ignoreversion skipifsourcedoesntexist
Source: "installer\ViGEmBus_1.22.0_x64_x86_arm64.exe"; DestDir: "{app}"; DestName: "ViGEmBus.exe"; Flags: ignoreversion skipifsourcedoesntexist

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\ViGEmBus.exe"; Parameters: "/silent /norestart"; \
    Description: "Instalar driver del mando virtual (ViGEmBus)"; \
    Flags: skipifdoesntexist waituntilterminated
Filename: "netsh"; Parameters: "advfirewall firewall add rule name=""Jostick Virtual"" dir=in action=allow protocol=TCP localport=8776,8777 profile=private"; \
    Description: "Permitir la app en el firewall (red privada)"; \
    Flags: runhidden waituntilterminated
Filename: "{app}\{#MyAppExeName}"; \
    Description: "Abrir Jostick Virtual"; \
    Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "netsh"; Parameters: "advfirewall firewall delete rule name=""Jostick Virtual"""; \
    RunOnceId: "RemoveFirewallRule"; Flags: runhidden waituntilterminated
