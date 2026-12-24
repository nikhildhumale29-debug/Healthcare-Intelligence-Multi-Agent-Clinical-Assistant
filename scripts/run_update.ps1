# Installs new packages, runs tests, then rebuilds and starts everything in
# Docker. Saves all output to update.log.
Set-Location (Split-Path $PSScriptRoot -Parent)
$log = Join-Path (Get-Location) "update.log"
Set-Content -Path $log -Value "Update started $(Get-Date)" -Encoding utf8

function Invoke-Step([string]$Command) {
    $header = "`n>>> $Command"
    Write-Host $header -ForegroundColor Cyan
    Add-Content -Path $log -Value $header -Encoding utf8

    cmd /c "$Command 2>&1" | ForEach-Object {
        Write-Host $_
        Add-Content -Path $log -Value $_ -Encoding utf8
    }

    if ($LASTEXITCODE -ne 0) {
        Add-Content -Path $log -Value "FAILED (exit code $LASTEXITCODE)" -Encoding utf8
        Write-Host "Stopped at this step." -ForegroundColor Red
        exit 1
    }
}

Invoke-Step 'python -m pip install -r requirements.txt'
Invoke-Step 'docker compose up -d --wait postgres redis'
Invoke-Step 'python -m alembic upgrade head'
Invoke-Step 'python -m pytest -q'
if (Test-Path "frontend\node_modules") { Invoke-Step 'npm --prefix frontend test' }
Invoke-Step 'docker compose up -d --build --wait'

Add-Content -Path $log -Value "`nALL STEPS PASSED" -Encoding utf8
Write-Host "`nALL STEPS PASSED" -ForegroundColor Green
