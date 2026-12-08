; Inno Setup script: MyoPREVA Cutter for Windows 10 / 11 (64-bit).
; Build: iscc packaging\installer.iss   (after PyInstaller has written dist\MyoPREVA Cutter)

#define AppName "MyoPREVA Cutter"
#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppId={{6A1C2E8B-3F47-4E59-9B0D-5C1E7A2F9D31}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=MyoPREVA
DefaultDirName={autopf}\MyoPREVA Cutter
DefaultGroupName=MyoPREVA Cutter
OutputDir=..\dist
OutputBaseFilename=MyoPREVA-Cutter-Setup-{#AppVersion}
SetupIconFile=myopreva.ico
UninstallDisplayIcon={app}\MyoPREVA Cutter.exe
Compression=lzma2/max
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
PrivilegesRequired=admin
WizardStyle=modern
ShowLanguageDialog=auto

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
#if FileExists(AddBackslash(SourcePath) + "ChineseSimplified.isl")
Name: "zh"; MessagesFile: "ChineseSimplified.isl"
#endif

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Dirs]
; shared folder the app reads a pre-made cutter calibration from (all users may read)
Name: "{commonappdata}\MyoPREVA Cutter"

[Files]
Source: "..\dist\MyoPREVA Cutter\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "drivers\FTDI_CDM_Setup.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall skipifsourcedoesntexist
Source: "drivers\MicrosoftEdgeWebview2Setup.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall skipifsourcedoesntexist
; A calibrated config exported from another PC, placed next to setup.exe, is imported on first start.
Source: "{src}\myopreva-cutter-config.json"; DestDir: "{commonappdata}\MyoPREVA Cutter"; DestName: "import-on-start.json"; Flags: external skipifsourcedoesntexist

[Icons]
Name: "{group}\MyoPREVA Cutter"; Filename: "{app}\MyoPREVA Cutter.exe"
Name: "{group}\Uninstall MyoPREVA Cutter"; Filename: "{uninstallexe}"
Name: "{autodesktop}\MyoPREVA Cutter"; Filename: "{app}\MyoPREVA Cutter.exe"; Tasks: desktopicon

[Run]
Filename: "{tmp}\MicrosoftEdgeWebview2Setup.exe"; Parameters: "/silent /install"; StatusMsg: "Installing Microsoft Edge WebView2..."; Check: NeedsWebView2; Flags: skipifdoesntexist waituntilterminated
Filename: "{tmp}\FTDI_CDM_Setup.exe"; StatusMsg: "Installing the cutter USB driver (FTDI)..."; Check: NeedsFtdiDriver; Flags: skipifdoesntexist waituntilterminated
Filename: "{app}\MyoPREVA Cutter.exe"; Description: "{cm:LaunchProgram,MyoPREVA Cutter}"; Flags: nowait postinstall skipifsilent

[Code]
function NeedsWebView2: Boolean;
var v: String;
begin
  Result := not (RegQueryStringValue(HKLM, 'SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', v) and (v <> '') and (v <> '0.0.0.0'))
        and not (RegQueryStringValue(HKCU, 'Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', v) and (v <> '') and (v <> '0.0.0.0'));
end;

function NeedsFtdiDriver: Boolean;
begin
  { ftdibus.sys / ftser2k.sys are present once the FTDI VCP driver is installed }
  Result := not (FileExists(ExpandConstant('{sys}\drivers\ftdibus.sys')) and FileExists(ExpandConstant('{sys}\drivers\ftser2k.sys')));
end;
