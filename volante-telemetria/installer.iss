#define MyAppName "Volante Telemetría"
#define MyAppExeName "VolanteTelemetria.exe"
#define MyAppVersion "0.1.3"
#define MyAppPublisher "Luis Daniel Gómez"
#define MyAppURL "https://github.com/ludago/phone-gamepad-suite"

[Setup]
AppId={{8F2C5A61-9D4B-4E37-9F12-6C0B8D3A2E10}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
DefaultDirName={autopf}\VolanteTelemetria
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=Output
OutputBaseFilename=VolanteTelemetria-Setup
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
Filename: "netsh"; Parameters: "advfirewall firewall add rule name=""Volante Telemetria"" dir=in action=allow protocol=TCP localport=8766,8767 profile=private"; \
    Description: "Permitir la app en el firewall (red privada)"; \
    Flags: runhidden waituntilterminated
Filename: "{app}\{#MyAppExeName}"; \
    Description: "Abrir Volante Telemetría"; \
    Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "netsh"; Parameters: "advfirewall firewall delete rule name=""Volante Telemetria"""; \
    RunOnceId: "RemoveFirewallRule"; Flags: runhidden waituntilterminated

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
  begin
    { La configuración y los certificados se conservan en %LOCALAPPDATA%. }
  end;
end;
