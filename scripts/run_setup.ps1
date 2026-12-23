# Runs the setup steps in order, stops at the first error,
# and saves all output to setup.log in the project folder.
Set-Location (Split-Path $PSScriptRoot -Parent)
$log = Join-Path (Get-Location) "setup.log"
Set-Content -Path $log -Value "Setup started $(Get-Date)" -Encoding utf8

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
Invoke-Step 'docker compose up -d --wait postgres'
Invoke-Step 'docker compose exec -T postgres psql -U postgres -d healthcare_intelligence -c "CREATE EXTENSION IF NOT EXISTS vector;"'
Invoke-Step 'python -m pytest -v'

# Create the table list only once.
if (-not (Get-ChildItem "migrations\versions" -Filter *.py)) {
    Invoke-Step 'python -m alembic revision --autogenerate -m "create clinical tables"'
}

Add-Content -Path $log -Value "`nALL STEPS PASSED" -Encoding utf8
Write-Host "`nALL STEPS PASSED" -ForegroundColor Green
