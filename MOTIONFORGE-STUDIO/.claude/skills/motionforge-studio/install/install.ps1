# Puts the MotionForge Studio skill into Claude Code and Google Antigravity on Windows. The studio itself runs in WSL (Ubuntu).
# In PowerShell, in this folder:   powershell -ExecutionPolicy Bypass -File install.ps1
param([switch]$NoStudio)
$ErrorActionPreference = 'Stop'
$name = 'motionforge-studio'
$from = Join-Path $PSScriptRoot $name
if (-not (Test-Path (Join-Path $from 'SKILL.md'))) { Write-Host "The folder $name must lie beside this file: unpack the whole zip first."; exit 1 }

$user = [Environment]::GetFolderPath('UserProfile')
$places = @((Join-Path $user '.claude/skills'), (Join-Path $user '.gemini/config/skills'))
if (Test-Path (Join-Path $user '.gemini/antigravity')) { $places += (Join-Path $user '.gemini/antigravity/skills') }
foreach ($d in $places) {
  New-Item -ItemType Directory -Force -Path $d | Out-Null
  $to = Join-Path $d $name
  if (Test-Path $to) {
    $skill = Join-Path $to 'SKILL.md'
    if (-not ((Test-Path $skill) -and (Select-String -Quiet -Path $skill -Pattern "^name: $name"))) { Write-Host "$to is something else, so it is left alone."; continue }
    $old = Join-Path $user ".$name-before"
    New-Item -ItemType Directory -Force -Path $old | Out-Null
    Move-Item $to (Join-Path $old ((Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + (Split-Path (Split-Path $d -Parent) -Leaf)))
    Write-Host "The version that was there is kept in $old"
  }
  Copy-Item -Recurse $from $to
  Write-Host "Skill: $to"
}
if ($NoStudio) { exit 0 }

$ErrorActionPreference = 'Continue'   # what a Linux program writes on the side is no error

$ready = $false
if (Get-Command wsl.exe -ErrorAction SilentlyContinue) { wsl.exe -u root -e true 2>$null; $ready = ($LASTEXITCODE -eq 0) }
if (-not $ready) {
  Write-Host ''
  Write-Host 'WSL (Ubuntu) is not ready yet. Open PowerShell as administrator and write:   wsl --install -d Ubuntu-24.04'
  Write-Host 'Restart the computer, open Ubuntu once and choose a name and a password. Then run this file again.'
  exit 1
}
$drive = $user.Substring(0, 1).ToLower()
$scripts = '/mnt/' + $drive + ($user.Substring(2) -replace '\\', '/') + "/.claude/skills/$name/scripts"
Write-Host 'Programs the studio needs, inside Ubuntu: a few minutes'
wsl.exe -u root -e bash "$scripts/prepare-linux.sh"
if ($LASTEXITCODE -ne 0) { Write-Host 'Ubuntu could not install them. The lines above say why.'; exit 1 }
Write-Host 'The studio: about 1.2 GB, once'
wsl.exe --cd "$user" -e bash "$scripts/studio.sh"
if ($LASTEXITCODE -ne 0) { Write-Host 'The studio is not ready. The lines above say why.'; exit 1 }
Write-Host 'Done. Close Claude Code or Antigravity and open it again.'
