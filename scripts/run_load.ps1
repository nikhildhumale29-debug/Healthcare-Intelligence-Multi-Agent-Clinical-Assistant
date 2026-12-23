# Creates the tables, loads 5 patients as a trial, then loads the rest.
# Stops at the first error and saves all output to load.log.
# Safe to run again: patients already loaded are skipped.
Set-Location (Split-Path $PSScriptRoot -Parent)
$log = Join-Path (Get-Location) "load.log"
Set-Content -Path $log -Value "Load started $(Get-Date)" -Encoding utf8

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

Invoke-Step 'docker compose up -d --wait postgres'
Invoke-Step 'python -m alembic upgrade head'
Invoke-Step 'python -u scripts\load_fhir_to_postgres.py --limit 5'
Invoke-Step 'python -u scripts\load_fhir_to_postgres.py'
Invoke-Step 'docker compose exec -T postgres psql -U postgres -d healthcare_intelligence -c "SELECT (SELECT count(*) FROM clinical.patients) AS patients, (SELECT count(*) FROM clinical.encounters) AS encounters, (SELECT count(*) FROM clinical.observations) AS observations, (SELECT count(*) FROM clinical.conditions) AS conditions;"'

Add-Content -Path $log -Value "`nALL STEPS PASSED" -Encoding utf8
Write-Host "`nALL STEPS PASSED" -ForegroundColor Green
