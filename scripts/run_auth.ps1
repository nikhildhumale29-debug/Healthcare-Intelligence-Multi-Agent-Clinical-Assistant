# Sets up login (Redis, users table, audit table) and runs all tests.
# Saves all output to auth.log. Safe to run again.
Set-Location (Split-Path $PSScriptRoot -Parent)
$log = Join-Path (Get-Location) "auth.log"
Set-Content -Path $log -Value "Auth setup started $(Get-Date)" -Encoding utf8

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
Invoke-Step 'docker compose exec -T postgres psql -U postgres -d healthcare_intelligence -v ON_ERROR_STOP=1 -f /docker-entrypoint-initdb.d/04-audit-events.sql'
Invoke-Step 'python -m alembic upgrade head'
Invoke-Step 'python -m pytest -q'

Add-Content -Path $log -Value "`nALL STEPS PASSED" -Encoding utf8
Write-Host "`nALL STEPS PASSED" -ForegroundColor Green
