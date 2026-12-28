#define Nombre "RZ Studio"
#define Version "0.24.6"

[Setup]
AppId={{7B0B6B52-6C0D-4B0E-9E55-0F5A3C1D2E46}
AppName={#Nombre}
AppVersion={#Version}
AppVerName={#Nombre} {#Version}
AppComments=Modificación personal, no oficial, de PhotoCraft
; La carpeta conserva su nombre para que actualizar no deje dos copias.
DefaultDirName={localappdata}\Programs\PhotoCraft PS
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=salida
OutputBaseFilename=Instalador-PhotoCraft-PS
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ChangesAssociations=yes
SetupIconFile=..\iconos\exe.ico
UninstallDisplayIcon={app}\photocraft.exe

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "interfaz"; Description: "Aplicar la interfaz estilo Photoshop (guarda un respaldo de la configuración actual)"
Name: "escritorio"; Description: "Crear un acceso directo en el escritorio"

[Files]
Source: "programa\photocraft.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "programa\carga.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\iconos\barra.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\iconos\exe.ico"; DestDir: "{app}"; DestName: "color.ico"; Flags: ignoreversion
Source: "legal\*"; DestDir: "{app}\legal"; Flags: ignoreversion recursesubdirs
Source: "interfaz\config.toml"; DestDir: "{userappdata}\Photocraft"; Tasks: interfaz; Flags: ignoreversion uninsneveruninstall; BeforeInstall: Respaldar
Source: "interfaz\selection.json"; DestDir: "{localappdata}\ArtCraft\themes"; Tasks: interfaz; Flags: ignoreversion uninsneveruninstall; BeforeInstall: Respaldar
Source: "interfaz\user.ps-oscuro.json"; DestDir: "{localappdata}\ArtCraft\themes\library"; Tasks: interfaz; Flags: ignoreversion uninsneveruninstall

[InstallDelete]
; Los accesos con el nombre anterior.
Type: files; Name: "{userprograms}\PhotoCraft PS.lnk"
Type: files; Name: "{userdesktop}\PhotoCraft PS.lnk"

[Icons]
; Windows muestra en la barra de tareas el icono del acceso del menu Inicio.
Name: "{userprograms}\{#Nombre}"; Filename: "{app}\photocraft.exe"; IconFilename: "{app}\barra.ico"
Name: "{userdesktop}\{#Nombre}"; Filename: "{app}\photocraft.exe"; IconFilename: "{app}\color.ico"; Tasks: escritorio

[Run]
Filename: "{sys}\ie4uinit.exe"; Parameters: "-show"; Flags: runhidden skipifdoesntexist
Filename: "{app}\photocraft.exe"; Description: "Abrir {#Nombre}"; Flags: nowait postinstall skipifsilent

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Codigo: Integer;
begin
  Result := '';
  if Exec(ExpandConstant('{cmd}'), '/C tasklist /FI "IMAGENAME eq photocraft.exe" | find /I "photocraft.exe"', '', SW_HIDE, ewWaitUntilTerminated, Codigo) and (Codigo = 0) then
    Result := 'RZ Studio está abierto. Guardá tu trabajo, cerralo y volvé a intentar.';
end;

procedure Respaldar;
var
  Actual, Carpeta: String;
begin
  Actual := ExpandConstant(CurrentFileName);
  if FileExists(Actual) then
  begin
    Carpeta := ExtractFilePath(Actual) + 'respaldo';
    ForceDirectories(Carpeta);
    FileCopy(Actual, Carpeta + '\' + GetDateTimeString('yyyymmdd-hhnnss', '-', '-') + '-' + ExtractFileName(Actual), False);
  end;
end;
