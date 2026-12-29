<# :
@echo off
rem Douze points : le programme du PC. Double-cliquer pour l'installer (sans droits d'administrateur).
rem Il ouvre l'ecran de la tele et lance AirParrot 3 quand la soiree le demande. Fichier personnel : ne pas le partager.
set "DP_FICHIER=%~f0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "iex ([IO.File]::ReadAllText($env:DP_FICHIER, [Text.Encoding]::UTF8))"
exit /b
#>
param([switch]$Service, [switch]$Essai)
$ErrorActionPreference = 'Stop'
$Adresse = '@@ADRESSE@@'
$Jeton = '@@JETON@@'
$Version = '@@VERSION@@'
$Dossier = Join-Path $env:LOCALAPPDATA 'DouzePoints'
$Script = Join-Path $Dossier 'douze-points-pc.ps1'
$Profil = Join-Path $Dossier 'navigateur'
$Journal = Join-Path $Dossier 'journal.txt'
$DeuxEcrans = Join-Path $Dossier 'deux-ecrans.txt'
$Demarrage = Join-Path ([Environment]::GetFolderPath('Startup')) 'Douze points (PC).lnk'

function Noter([string]$t) {
  try {
    if ((Test-Path $Journal) -and (Get-Item $Journal).Length -gt 200kb) { Get-Content $Journal -Tail 300 | Set-Content "$Journal.tmp"; Move-Item "$Journal.tmp" $Journal -Force }
    Add-Content -Path $Journal -Value "$(Get-Date -Format 'dd/MM HH:mm:ss')  $t" -Encoding UTF8
  } catch { }
}

# ------------------------------------------------------------------ Windows
function Preparer-Windows {
  Add-Type -AssemblyName System.Windows.Forms
  Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class DP {
  [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr h, int n);
  [DllImport("user32.dll")] static extern bool BringWindowToTop(IntPtr h);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, IntPtr p);
  [DllImport("user32.dll")] static extern bool AttachThreadInput(uint a, uint b, bool oui);
  [DllImport("user32.dll")] static extern void keybd_event(byte k, byte s, uint f, UIntPtr e);
  [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
  [DllImport("user32.dll")] static extern int SetDisplayConfig(uint a, IntPtr b, uint c, IntPtr d, uint f);
  [DllImport("user32.dll")] public static extern int GetSystemMetrics(int n);
  // comme Windows + P : 1 = ecran du PC seulement, 4 = etendre. Rend 0 si Windows l'a fait.
  public static int Projeter(uint mode) { return SetDisplayConfig(0, IntPtr.Zero, 0, IntPtr.Zero, 0x80 | mode); }
  [DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);
  // Windows refuse qu'un programme en arriere-plan mette une fenetre devant : une touche neutre et le fil de la fenetre
  // active levent ce refus. Rend vrai seulement si la fenetre est vraiment devant.
  public static bool Devant(IntPtr h, bool restaurer) {
    if (GetForegroundWindow() == h) return true;
    uint moi = GetCurrentThreadId(), autre = GetWindowThreadProcessId(GetForegroundWindow(), IntPtr.Zero);
    keybd_event(0x87, 0, 0, UIntPtr.Zero); keybd_event(0x87, 0, 2, UIntPtr.Zero);   // F24
    if (autre != 0 && autre != moi) AttachThreadInput(moi, autre, true);
    if (restaurer) ShowWindow(h, 9); else ShowWindow(h, 5);
    BringWindowToTop(h); SetForegroundWindow(h);
    if (autre != 0 && autre != moi) AttachThreadInput(moi, autre, false);
    return GetForegroundWindow() == h;
  }
}
'@
}
function Verrouille { [bool](Get-Process -Name LogonUI -ErrorAction SilentlyContinue) }
function Veille-Bloquee([bool]$oui) { if ($oui) { [void][DP]::SetThreadExecutionState([uint32]'0x80000003') } else { [void][DP]::SetThreadExecutionState([uint32]'0x80000000') } }
function Processus-AirParrot { @(Get-Process | Where-Object { $_.ProcessName -like 'AirParrot*' }) }
function Fenetre-De($liste) { $liste | Where-Object { $_.MainWindowHandle -ne [IntPtr]::Zero } | Select-Object -First 1 }
function Mettre-Devant($f) {
  for ($i = 0; $i -lt 12; $i++) {
    if ([DP]::Devant($f.MainWindowHandle, ($i -ge 4))) { Start-Sleep -Milliseconds 350; if ([DP]::GetForegroundWindow() -eq $f.MainWindowHandle) { return $true } }
    Start-Sleep -Milliseconds 400
  }
  return $false
}
function Trouver-AirParrot {
  $lieux = @("$env:ProgramData\Microsoft\Windows\Start Menu\Programs", "$env:APPDATA\Microsoft\Windows\Start Menu\Programs",
             "$env:PUBLIC\Desktop", [Environment]::GetFolderPath('Desktop'))
  $shell = New-Object -ComObject WScript.Shell
  $p = Get-ChildItem -Path $lieux -Recurse -Filter '*AirParrot*.lnk' -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -notmatch 'uninstall|désinstall' } | ForEach-Object { $shell.CreateShortcut($_.FullName).TargetPath } |
    Where-Object { $_ -like '*AirParrot*.exe' -and (Test-Path $_) } | Select-Object -First 1
  if (-not $p) {
    $p = Get-ChildItem -Path @($env:ProgramFiles, ${env:ProgramFiles(x86)}) -Directory -Filter '*AirParrot*' -ErrorAction SilentlyContinue |
      ForEach-Object { Get-ChildItem $_.FullName -Filter 'AirParrot*.exe' -Recurse -ErrorAction SilentlyContinue } |
      Select-Object -First 1 -ExpandProperty FullName
  }
  return $p
}
function Trouver-Navigateur {
  foreach ($nom in 'chrome.exe', 'msedge.exe') {
    foreach ($racine in 'HKLM:', 'HKCU:') {
      $cle = "$racine\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\$nom"
      if (Test-Path $cle) { $p = (Get-Item $cle).GetValue(''); if ($p -and (Test-Path $p.Trim('"'))) { return $p.Trim('"') } }
    }
  }
}
function Processus-Ecran {
  $ids = @(Get-CimInstance Win32_Process -Filter "Name='chrome.exe' OR Name='msedge.exe'" -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -and $_.CommandLine.Contains($Profil) } | ForEach-Object { $_.ProcessId })
  if ($ids.Count) { @(Get-Process -Id $ids -ErrorAction SilentlyContinue) } else { @() }
}

# ------------------------------------------------------------------ un seul écran pendant la recopie
# Version 2 (demande du propriétaire du 29/12/2026) : avec deux écrans, Chrome s'ouvrait parfois sur l'autre et AirParrot recopiait un
# bureau vide. Le PC passe sur un seul écran avant d'ouvrir Chrome, et reprend les deux quand la recopie est coupée. Un refus de Windows
# n'arrête pas la soirée. Le petit fichier fait retrouver les deux écrans même si le PC a redémarré entre-temps.
function Un-Seul-Ecran {
  try {
    if ([DP]::GetSystemMetrics(80) -lt 2) { return }
    $r = [DP]::Projeter(1)
    if ($r -ne 0) { Noter "  un seul écran : refusé par Windows ($r)"; return }
    Set-Content -Path $DeuxEcrans -Value 'oui'
    for ($i = 0; $i -lt 12 -and [DP]::GetSystemMetrics(80) -gt 1; $i++) { Start-Sleep -Milliseconds 500 }
    Start-Sleep -Seconds 1
    Noter '  un seul écran'
  } catch { Noter "  un seul écran : $($_.Exception.Message)" }
}
function Reprendre-Les-Ecrans {
  try {
    if (-not (Test-Path $DeuxEcrans)) { return }
    $r = [DP]::Projeter(4)
    if ($r -ne 0) { Noter "  deux écrans : refusé par Windows ($r)"; return }
    Remove-Item $DeuxEcrans -Force
    Noter '  deux écrans'
  } catch { Noter "  deux écrans : $($_.Exception.Message)" }
}

# ------------------------------------------------------------------ les deux gestes
# L'écran de la télé : un navigateur à part (son profil, son permis d'avance, plein écran), avec un billet à usage unique.
function Ouvrir-Ecran([string]$billet) {
  Processus-Ecran | Stop-Process -Force -ErrorAction SilentlyContinue
  $nav = Trouver-Navigateur
  if (-not $nav) { throw 'Ni Chrome ni Edge sur ce PC.' }
  Un-Seul-Ecran
  Start-Process -FilePath $nav -ArgumentList @("--user-data-dir=`"$Profil`"", '--no-first-run', '--no-default-browser-check', '--disable-session-crashed-bubble',
    '--autoplay-policy=no-user-gesture-required', '--edge-kiosk-type=fullscreen', '--window-position=0,0', '--kiosk', "$Adresse/ha/pc/ecran/$billet")
  for ($i = 0; $i -lt 40; $i++) { Start-Sleep -Milliseconds 500; if (Fenetre-De (Processus-Ecran)) { return } }
  throw 'Le navigateur ne s''est pas ouvert.'
}
# AirParrot repart toujours de zéro, puis Ctrl+L le reconnecte au dernier appareil (essayé le 24/12/2026).
function Recopier {
  $ap = Trouver-AirParrot
  if (-not $ap) { throw 'AirParrot introuvable sur ce PC.' }
  Processus-AirParrot | Stop-Process -Force -ErrorAction SilentlyContinue
  Start-Sleep -Seconds 1
  Start-Process -FilePath $ap
  $f = $null
  for ($i = 0; $i -lt 40 -and -not $f; $i++) { Start-Sleep -Milliseconds 500; $f = Fenetre-De (Processus-AirParrot) }
  if (-not $f) { throw 'AirParrot est lancé, mais sa fenêtre n''apparaît pas.' }
  Start-Sleep -Seconds 4
  $f = Fenetre-De (Processus-AirParrot)
  if (-not $f -or -not (Mettre-Devant $f)) { throw 'La fenêtre d''AirParrot n''est pas passée devant : rien n''a été envoyé.' }
  [System.Windows.Forms.SendKeys]::SendWait('^l')
  Start-Sleep -Seconds 3
  $e = Fenetre-De (Processus-Ecran)
  if ($e) { [void](Mettre-Devant $e) }
}
function Couper {
  Processus-AirParrot | Stop-Process -Force -ErrorAction SilentlyContinue
  Processus-Ecran | Stop-Process -Force -ErrorAction SilentlyContinue
  Reprendre-Les-Ecrans
}

# ------------------------------------------------------------------ la conversation avec Douze points
# Le PC appelle, jamais l'inverse : aucun port n'est ouvert ici. Trois ordres connus, tout le reste est ignoré.
function Appeler($corps) {
  $octets = [Text.Encoding]::UTF8.GetBytes(($corps | ConvertTo-Json -Compress))
  Invoke-RestMethod -Uri "$Adresse/ha/pc" -Method Post -Headers @{ 'X-Jeton-PC' = $Jeton } -ContentType 'application/json; charset=utf-8' -Body $octets -TimeoutSec 8 -UseBasicParsing
}
function Un-Tour($memoire) {
  $r = Appeler @{ version = $Version; verrouille = (Verrouille); numero = $memoire.numero; etat = $memoire.etat; detail = $memoire.detail }
  if ($memoire.veille -ne [bool]$r.veille) { Veille-Bloquee ([bool]$r.veille); $memoire.veille = [bool]$r.veille }
  if (-not $r.numero -or $r.numero -eq $memoire.numero) { return }
  $memoire.numero = $r.numero; $memoire.etat = 'en_cours'; $memoire.detail = ''
  if ($r.ordre -notin 'recopier', 'couper', 'ecran') { $memoire.etat = 'echec'; $memoire.detail = 'Ordre inconnu : mets le programme à jour.'; return }
  Noter "Ordre : $($r.ordre)"
  try {
    if ($r.ordre -ne 'couper' -and (Verrouille)) { throw 'La session Windows est verrouillée.' }
    [void](Appeler @{ version = $Version; verrouille = $false; numero = $r.numero; etat = 'en_cours'; detail = '' })
    switch ($r.ordre) {
      'recopier' { if ($r.billet) { Ouvrir-Ecran $r.billet }; Recopier }
      'ecran' { Ouvrir-Ecran $r.billet }
      'couper' { Couper }
    }
    $memoire.etat = 'fait'
    Noter '  fait'
  } catch { $memoire.etat = 'echec'; $memoire.detail = $_.Exception.Message; Noter "  échec : $($memoire.detail)" }
}

if ($Essai) { return }

if ($Service) {
  $unique = New-Object System.Threading.Mutex($false, 'DouzePointsPC')
  try { if (-not $unique.WaitOne(0)) { exit } } catch [System.Threading.AbandonedMutexException] { }
  Preparer-Windows
  Noter "Démarré, version $Version"
  $memoire = @{ numero = 0; etat = ''; detail = ''; veille = $false }
  $muet = $false
  while ($true) {
    try { Un-Tour $memoire; if ($muet) { Noter 'Douze points répond de nouveau'; $muet = $false } }
    catch {
      if (-not $muet) { Noter "Douze points ne répond pas : $($_.Exception.Message)"; $muet = $true }
      Start-Sleep -Seconds 4
    }
    Start-Sleep -Seconds 1
  }
}

# ------------------------------------------------------------------ installer, ou retirer
function Arreter-Service {
  Get-CimInstance Win32_Process -Filter "Name='powershell.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($Script) } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}
try {
  try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch { }
  Write-Host "Douze points : le programme du PC, version $Version`n"
  if (Test-Path $Script) {
    do { $q = (Read-Host 'Il est déjà installé. M pour le mettre à jour, R pour le retirer').Trim().ToLower() } until ($q -in 'm', 'r')
    Arreter-Service
    if ($q -eq 'r') {
      Remove-Item $Demarrage -Force -ErrorAction SilentlyContinue
      Remove-Item $Dossier -Recurse -Force -ErrorAction SilentlyContinue
      Write-Host 'Retiré.'
      return
    }
  }
  [void](New-Item -ItemType Directory -Path $Dossier -Force)
  $texte = [IO.File]::ReadAllText($env:DP_FICHIER, [Text.Encoding]::UTF8)
  [IO.File]::WriteAllText($Script, $texte, (New-Object Text.UTF8Encoding $true))
  $arguments = "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$Script`" -Service"
  $l = (New-Object -ComObject WScript.Shell).CreateShortcut($Demarrage)
  $l.TargetPath = Join-Path $PSHOME 'powershell.exe'; $l.Arguments = $arguments; $l.WindowStyle = 7; $l.Save()
  Write-Host "AirParrot : $(if (Trouver-AirParrot) { 'trouvé' } else { 'INTROUVABLE' })"
  Write-Host "Navigateur : $(if (Trouver-Navigateur) { 'trouvé' } else { 'INTROUVABLE (Chrome ou Edge)' })"
  try { [void](Appeler @{ version = $Version; verrouille = $false; numero = 0; etat = ''; detail = '' }); Write-Host 'Douze points : répond' }
  catch { Write-Host "Douze points : ne répond pas ($($_.Exception.Message))" }
  Start-Process -FilePath (Join-Path $PSHOME 'powershell.exe') -ArgumentList $arguments -WindowStyle Hidden
  Write-Host "`nInstallé. Il démarre tout seul avec ta session Windows."
  Write-Host 'Tu peux supprimer le fichier téléchargé : il contient la clé de ce PC.'
} catch { Write-Host "Erreur : $($_.Exception.Message)" }
finally { [void](Read-Host "`nEntrée pour fermer") }
