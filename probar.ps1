# Run the latest version (newest of release vN and main) without touching your work: .\probar.ps1 [port]
# It lives in its own folder (..\<repo>-prova) and reads the AINA key from this folder's .env. Guide: docs/agents.md
param([int]$Port = 8000)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
git fetch -q --tags origin main
$ref = git tag -l "v*" --sort=-v:refname | Select-Object -First 1
# main wins when it has commits the newest release lacks (a human merged dev -> main after the last release)
if (-not $ref) { $ref = "origin/main" }
else { git merge-base --is-ancestor origin/main $ref; if ($LASTEXITCODE -ne 0) { $ref = "origin/main" } }
$dir = Join-Path (Split-Path $PSScriptRoot -Parent) ((Split-Path $PSScriptRoot -Leaf) + "-prova")
if (Test-Path (Join-Path $dir ".git")) { git -C $dir checkout -q -f --detach $ref }
else { git worktree prune; git worktree add -q -f --detach $dir $ref }
$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) { $py = "python" }
Set-Location $dir
& $py -m pip install -q --disable-pip-version-check -r requirements.txt
Write-Host "Saltacontes $ref -> http://127.0.0.1:$Port  (Ctrl+C para parar)"
$env:PORT = "$Port"
& $py scripts\serve.py
