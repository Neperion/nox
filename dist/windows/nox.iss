; The Windows installer of Nox (Inno Setup 6), built by .github/workflows/release.yml:
;   iscc /DVersion=0.1.0 dist\windows\nox.iss
; It installs for the current user only (no administrator rights), into
; %LOCALAPPDATA%\Programs\Nox: bin\nox.exe and the library, lib\. It puts
; bin on the user's PATH and registers .nox files (a page with the moon,
; the second icon in nox.exe, opened by VS Code when it is installed), as
; `nox setup` does for an unpacked archive. Uninstalling undoes all of it.

#ifndef Version
  #define Version "0.0.0"
#endif

[Setup]
AppId={{05105E88-A1C0-4585-AE25-573C486B4433}
AppName=Nox
AppVersion={#Version}
AppPublisher=Nox contributors
AppPublisherURL=https://neperion.github.io/noxlang/
AppSupportURL=https://neperion.github.io/noxlang/community.html
DefaultDirName={autopf}\Nox
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
ChangesAssociations=yes
ChangesEnvironment=yes
LicenseFile=..\..\LICENSE
InfoAfterFile=after-install.txt
SetupIconFile=..\..\bootstrap\windows\nox.ico
UninstallDisplayIcon={app}\bin\nox.exe
UninstallDisplayName=Nox {#Version}
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
OutputDir=..\..\out
OutputBaseFilename=nox-{#Version}-windows-x86_64-setup

[Tasks]
Name: path; Description: "Add Nox to the PATH"
Name: files; Description: "Show .nox files with the Nox icon"

[Files]
; nox.exe and the DLLs it needs from MSYS2 (libwinpthread-1.dll), see release.yml
Source: "..\..\stage\bin\*"; DestDir: "{app}\bin"; Flags: ignoreversion
Source: "..\..\stage\lib\*"; DestDir: "{app}\lib"; Flags: ignoreversion recursesubdirs
Source: "..\..\LICENSE"; DestDir: "{app}"
Source: "..\..\THIRD_PARTY.md"; DestDir: "{app}"
Source: "..\..\stage\licenses\*"; DestDir: "{app}\licenses"; Flags: recursesubdirs

[Registry]
; .nox files, as `nox setup` writes them (compiler/setup.nox)
Root: HKCU; Subkey: "Software\Classes\.nox"; ValueType: string; ValueName: ""; ValueData: "Nox.Source"; Flags: uninsdeletevalue; Tasks: files
Root: HKCU; Subkey: "Software\Classes\.nox"; ValueType: string; ValueName: "Content Type"; ValueData: "text/x-nox"; Flags: uninsdeletevalue; Tasks: files
Root: HKCU; Subkey: "Software\Classes\.nox"; ValueType: string; ValueName: "PerceivedType"; ValueData: "text"; Flags: uninsdeletevalue; Tasks: files
Root: HKCU; Subkey: "Software\Classes\.nox\OpenWithProgids"; ValueType: none; ValueName: "Nox.Source"; Flags: uninsdeletevalue; Tasks: files
Root: HKCU; Subkey: "Software\Classes\Nox.Source"; ValueType: string; ValueName: ""; ValueData: "Nox source file"; Flags: uninsdeletekey; Tasks: files
Root: HKCU; Subkey: "Software\Classes\Nox.Source\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\bin\nox.exe,-2"; Tasks: files
Root: HKCU; Subkey: "Software\Classes\Nox.Source\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{code:VSCode}"" ""%1"""; Check: HasVSCode; Tasks: files
; bin on the user's PATH (taken off again by CurUninstallStepChanged)
Root: HKCU; Subkey: "Environment"; ValueType: expandsz; ValueName: "Path"; ValueData: "{olddata};{app}\bin"; Check: NotOnPath(ExpandConstant('{app}\bin')); Tasks: path

[Code]
// VS Code's Code.exe, from its user installer or its system installer.
function VSCode(Param: String): String;
begin
  Result := ExpandConstant('{localappdata}\Programs\Microsoft VS Code\Code.exe');
  if not FileExists(Result) then
    Result := ExpandConstant('{commonpf64}\Microsoft VS Code\Code.exe');
end;

function HasVSCode: Boolean;
begin
  Result := FileExists(VSCode(''));
end;

function NotOnPath(Dir: String): Boolean;
var
  Path: String;
begin
  if not RegQueryStringValue(HKCU, 'Environment', 'Path', Path) then
    Result := True
  else
    Result := Pos(';' + Uppercase(Dir) + ';', ';' + Uppercase(Path) + ';') = 0;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Path, Dir: String;
  P: Integer;
begin
  if CurUninstallStep <> usPostUninstall then
    exit;
  Dir := ExpandConstant('{app}\bin');
  if not RegQueryStringValue(HKCU, 'Environment', 'Path', Path) then
    exit;
  P := Pos(';' + Uppercase(Dir), Uppercase(Path));
  if P > 0 then
  begin
    Delete(Path, P, Length(Dir) + 1);
    RegWriteExpandStringValue(HKCU, 'Environment', 'Path', Path);
  end;
end;
