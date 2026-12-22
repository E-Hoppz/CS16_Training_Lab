<#
.SYNOPSIS
  Remove CSTL. Deletes only the cstl mod folder and its desktop shortcut.
  The player's cstrike and valve folders are never touched.
.PARAMETER HalfLifePath
  Override the Half-Life folder location.
.PARAMETER RestoreBackup
  If a cstl-backup-* folder exists, restore the newest one as cstl after
  removing the current install.
.PARAMETER DryRun
  Print every action without changing anything.
#>
[CmdletBinding()]
param(
    [string]$HalfLifePath,
    [switch]$RestoreBackup,
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'
function Say($msg) { Write-Host "[CSTL] $msg" }
function Act($msg) { if ($DryRun) { Say "DRY RUN: $msg" } else { Say $msg } }

if (-not $HalfLifePath) {
    try {
        $steamPath = (Get-ItemProperty 'HKCU:\Software\Valve\Steam' -ErrorAction Stop).SteamPath
        if ($steamPath) {
            $candidate = Join-Path ($steamPath -replace '/', '\') 'steamapps\common\Half-Life'
            if (Test-Path (Join-Path $candidate 'cstrike')) { $HalfLifePath = $candidate }
        }
    } catch { }
}
if (-not $HalfLifePath) {
    throw "Could not locate the Half-Life folder. Pass -HalfLifePath 'X:\...\steamapps\common\Half-Life'. Nothing was changed."
}

$DestCstl = Join-Path $HalfLifePath 'cstl'
if ((Split-Path $DestCstl -Leaf) -ne 'cstl') { throw "Refusing: target is not a cstl folder." }
# Extra guard: the folder must look like CSTL before we delete it.
$liblist = Join-Path $DestCstl 'liblist.gam'
if (Test-Path $DestCstl) {
    if (-not (Test-Path $liblist) -or -not (Select-String -Path $liblist -Pattern 'CSTL' -Quiet)) {
        throw "$DestCstl does not look like a CSTL install (no CSTL liblist.gam). Refusing to delete it."
    }
    Act "Removing $DestCstl"
    if (-not $DryRun) { Remove-Item $DestCstl -Recurse -Force }
} else {
    Say "No cstl folder at $DestCstl. Nothing to remove."
}

$shortcutPath = Join-Path ([Environment]::GetFolderPath('Desktop')) 'CSTL.lnk'
if (Test-Path $shortcutPath) {
    Act "Removing shortcut $shortcutPath"
    if (-not $DryRun) { Remove-Item $shortcutPath -Force }
}

if ($RestoreBackup) {
    $backups = Get-ChildItem $HalfLifePath -Directory -Filter 'cstl-backup-*' -ErrorAction SilentlyContinue |
        Sort-Object Name -Descending
    if ($backups) {
        $newest = $backups[0].FullName
        Act "Restoring backup $newest as cstl"
        if (-not $DryRun) { Move-Item $newest $DestCstl }
    } else {
        Say "No cstl-backup-* folder found to restore."
    }
}

Say "Done. Counter-Strike 1.6 itself was not modified."
