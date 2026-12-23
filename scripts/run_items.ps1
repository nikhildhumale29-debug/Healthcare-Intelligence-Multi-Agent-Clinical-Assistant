# Creates the new table, runs tests and loads medicines, allergies,
# procedures and immunizations. Saves all output to items.log.
Set-Location (Split-Path $PSScriptRoot -Parent)
$log = Join-Path (Get-Location) "items.log"
Set-Content -Path $log -Value "Items load started $(Get-Date)" -Encoding utf8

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

Invoke-Step 'docker compose up -d --wait postgres redis'
Invoke-Step 'python -m alembic upgrade head'
Invoke-Step 'python -m pytest -q'
Invoke-Step 'python -u scripts\load_items.py'
Invoke-Step 'docker compose exec -T postgres psql -U postgres -d healthcare_intelligence -c "SELECT kind, count(*) FROM clinical.clinical_items GROUP BY kind ORDER BY kind;"'

Add-Content -Path $log -Value "`nALL STEPS PASSED" -Encoding utf8
Write-Host "`nALL STEPS PASSED" -ForegroundColor Green
