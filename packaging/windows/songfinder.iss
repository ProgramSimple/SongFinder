; Inno Setup script for the Song Finder Windows installer.
; build.ps1 passes AppVersion, SourceDir (the PyInstaller folder), IconFile and OutputDir.

#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif
#ifndef SourceDir
  #define SourceDir "..\..\build\dist\songfinder"
#endif
#ifndef IconFile
  #define IconFile "..\..\build\icons\songfinder.ico"
#endif
#ifndef OutputDir
  #define OutputDir "..\..\dist"
#endif

[Setup]
AppId={{8C1F6A52-3E0B-4B7A-9C55-2F1D7E4A9B10}
AppName=Song Finder
AppVersion={#AppVersion}
AppPublisher=Song Finder
DefaultDirName={autopf}\Song Finder
DefaultGroupName=Song Finder
DisableProgramGroupPage=yes
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir={#OutputDir}
OutputBaseFilename=SongFinder-Setup-{#AppVersion}
SetupIconFile={#IconFile}
UninstallDisplayIcon={app}\songfinder.exe
UninstallDisplayName=Song Finder
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Song Finder"; Filename: "{app}\songfinder.exe"
Name: "{autodesktop}\Song Finder"; Filename: "{app}\songfinder.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\songfinder.exe"; Description: "{cm:LaunchProgram,Song Finder}"; Flags: nowait postinstall skipifsilent
