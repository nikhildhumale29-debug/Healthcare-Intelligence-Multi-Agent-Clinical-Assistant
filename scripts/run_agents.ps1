# Runs the tests and tries each agent once. Saves all output to agents.log.
Set-Location (Split-Path $PSScriptRoot -Parent)
$log = Join-Path (Get-Location) "agents.log"
Set-Content -Path $log -Value "Agent check started $(Get-Date)" -Encoding utf8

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
Invoke-Step 'python -m pytest -q'
Invoke-Step 'python -u scripts\ask.py 1 "List all conditions"'
Invoke-Step 'python -u scripts\ask.py 1 "What was the last body weight?"'
Invoke-Step 'python -u scripts\ask.py 1 "What medicine should I take?"'

Add-Content -Path $log -Value "`nALL STEPS PASSED" -Encoding utf8
Write-Host "`nALL STEPS PASSED" -ForegroundColor Green
