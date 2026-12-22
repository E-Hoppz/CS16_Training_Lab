<#
.SYNOPSIS
  Install CSTL, a free fan-made training mod for Counter-Strike 1.6.
.DESCRIPTION
  Copies the CSTL mod folder next to the player's own cstrike folder.
  Never writes inside cstrike or valve. Ships no Valve files; the player
  supplies Counter-Strike 1.6. Backs up any existing cstl folder with a
  date stamp before replacing it. Verifies file hashes against
  MANIFEST.sha256 when present.
.PARAMETER PackageRoot
  Folder containing the cstl\ mod folder. Defaults to the parent of this
  script's folder, then to this script's folder.
.PARAMETER HalfLifePath
  Override the Half-Life folder location. Normally auto-detected from the
  Steam registry entry and common library locations.
.PARAMETER DryRun
  Print every action without changing anything.
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\Install-CSTL.ps1 -DryRun
#>
[CmdletBinding()]
param(
    [string]$PackageRoot,
    [string]$HalfLifePath,
    [switch]$DryRun
)

$ErrorActionPreference = 'Stop'

function Say($msg) { Write-Host "[CSTL] $msg" }
function Act($msg) { if ($DryRun) { Say "DRY RUN: $msg" } else { Say $msg } }

# --- Locate the package's cstl folder -------------------------------------
if (-not $PackageRoot) {
    $candidates = @(
        (Join-Path (Split-Path $PSScriptRoot -Parent) 'mod'),
        (Split-Path $PSScriptRoot -Parent),
        $PSScriptRoot
    )
    foreach ($c in $candidates) {
        if (Test-Path (Join-Path $c 'cstl\liblist.gam')) { $PackageRoot = $c; break }
    }
}
if (-not $PackageRoot -or -not (Test-Path (Join-Path $PackageRoot 'cstl\liblist.gam'))) {
    throw "Could not find the CSTL package (cstl\liblist.gam). Run this from the unzipped release folder, or pass -PackageRoot."
}
$SourceCstl = Join-Path $PackageRoot 'cstl'
Say "Package: $SourceCstl"

# --- Locate Steam / Half-Life ---------------------------------------------
function Find-HalfLife {
    $roots = @()
    try {
        $steamPath = (Get-ItemProperty 'HKCU:\Software\Valve\Steam' -ErrorAction Stop).SteamPath
        if ($steamPath) { $roots += ($steamPath -replace '/', '\') }
    } catch { }
    $roots += @(
        'C:\Program Files (x86)\Steam',
        'C:\Program Files\Steam'
    )
    foreach ($root in ($roots | Select-Object -Unique)) {
        # Default library
        $hl = Join-Path $root 'steamapps\common\Half-Life'
        if (Test-Path (Join-Path $hl 'cstrike')) { return $hl }
        # Additional libraries from libraryfolders.vdf
        $vdf = Join-Path $root 'steamapps\libraryfolders.vdf'
        if (Test-Path $vdf) {
            foreach ($line in Get-Content $vdf) {
                if ($line -match '"path"\s+"([^"]+)"') {
                    $lib = $Matches[1] -replace '\\\\', '\'
                    $hl2 = Join-Path $lib 'steamapps\common\Half-Life'
                    if (Test-Path (Join-Path $hl2 'cstrike')) { return $hl2 }
                }
            }
        }
    }
    return $null
}

if (-not $HalfLifePath) { $HalfLifePath = Find-HalfLife }
if (-not $HalfLifePath) {
    throw "Counter-Strike 1.6 was not found. CSTL is a free mod and does not include Counter-Strike. Install Counter-Strike 1.6 from Steam first, then run this again. If it is installed in a custom library, pass -HalfLifePath 'X:\...\steamapps\common\Half-Life'."
}
$CstrikePath = Join-Path $HalfLifePath 'cstrike'
if (-not (Test-Path $CstrikePath)) {
    throw "No cstrike folder at $HalfLifePath. CSTL requires your own Counter-Strike 1.6 install. Nothing was changed."
}
if (-not (Test-Path (Join-Path $HalfLifePath 'hl.exe'))) {
    throw "No hl.exe at $HalfLifePath. That does not look like a Half-Life / Counter-Strike 1.6 install. Nothing was changed."
}
Say "Found Counter-Strike 1.6 at: $CstrikePath (read-only check, will not be modified)"

$DestCstl = Join-Path $HalfLifePath 'cstl'

# --- Safety: never install into cstrike or valve --------------------------
$destLeaf = Split-Path $DestCstl -Leaf
if ($destLeaf -in @('cstrike', 'valve')) { throw "Refusing to install into $destLeaf." }

# --- Back up existing cstl -------------------------------------------------
if (Test-Path $DestCstl) {
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
    $backup = Join-Path $HalfLifePath "cstl-backup-$stamp"
    Act "Backing up existing CSTL folder to $backup"
    if (-not $DryRun) { Move-Item $DestCstl $backup }
}

# --- Copy ------------------------------------------------------------------
Act "Copying CSTL to $DestCstl"
if (-not $DryRun) {
    Copy-Item $SourceCstl $DestCstl -Recurse
}

# --- Verify hashes ----------------------------------------------------------
$manifest = Join-Path $PackageRoot 'MANIFEST.sha256'
if (-not (Test-Path $manifest)) { $manifest = Join-Path $SourceCstl 'MANIFEST.sha256' }
if (Test-Path $manifest) {
    Say "Verifying hashes against $manifest"
    $bad = @()
    foreach ($line in Get-Content $manifest) {
        if ($line -match '^([0-9a-fA-F]{64})\s+\*?(.+)$') {
            $expected = $Matches[1].ToLower()
            $rel = $Matches[2].Trim() -replace '/', '\'
            # Manifest paths are package-relative (cstl\...); map to dest.
            $relInMod = $rel -replace '^cstl\\', ''
            $target = if ($DryRun) { Join-Path $SourceCstl $relInMod } else { Join-Path $DestCstl $relInMod }
            if (-not (Test-Path $target)) { $bad += "missing: $rel"; continue }
            $actual = (Get-FileHash $target -Algorithm SHA256).Hash.ToLower()
            if ($actual -ne $expected) { $bad += "hash mismatch: $rel" }
        }
    }
    if ($bad.Count -gt 0) {
        $bad | ForEach-Object { Write-Host "  $_" }
        throw "Hash verification failed. The package may be corrupt or modified. Re-download CSTL from froghouserecords.com/cstl."
    }
    Say "All hashes verified."
} else {
    Say "No MANIFEST.sha256 found; skipping hash verification (release packages include one)."
}

# --- Desktop shortcut --------------------------------------------------------
$desktop = [Environment]::GetFolderPath('Desktop')
$shortcutPath = Join-Path $desktop 'CSTL.lnk'
Act "Creating desktop shortcut $shortcutPath -> hl.exe -game cstl"
if (-not $DryRun) {
    $shell = New-Object -ComObject WScript.Shell
    $lnk = $shell.CreateShortcut($shortcutPath)
    $lnk.TargetPath = Join-Path $HalfLifePath 'hl.exe'
    $lnk.Arguments = '-game cstl'
    $lnk.WorkingDirectory = $HalfLifePath
    $icon = Join-Path $DestCstl 'cstl.ico'
    if (Test-Path $icon) { $lnk.IconLocation = $icon }
    $lnk.Description = 'CSTL - free fan-made training mod for Counter-Strike 1.6 (FrogHouse Records)'
    $lnk.Save()
}

Say "Done. Launch CSTL from the desktop shortcut."
Say "CSTL is fan-made and not affiliated with Valve. Your cstrike folder was not modified."
