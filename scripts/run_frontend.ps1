# Installs, tests and builds the frontend (saved to frontend.log), then starts
# the backend in a new window and the frontend here. Ctrl+C stops the frontend.
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$log = Join-Path $root "frontend.log"
Set-Content -Path $log -Value "Frontend setup started $(Get-Date)" -Encoding utf8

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

if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) {
    Add-Content -Path $log -Value "Port 8000 is in use." -Encoding utf8
    Write-Host "A backend is still running. Close its window, then run this again." -ForegroundColor Red
    exit 1
}

Invoke-Step 'node --version'
Invoke-Step 'docker compose up -d --wait postgres redis'
Invoke-Step 'python -m alembic upgrade head'
Invoke-Step 'python -m pytest -q'
Set-Location (Join-Path $root "frontend")
Invoke-Step 'npm install'
# Record the security report; it does not stop the setup.
cmd /c "npm audit 2>&1" | ForEach-Object { Add-Content -Path $log -Value $_ -Encoding utf8 }
Invoke-Step 'npm test'
Invoke-Step 'npm run build'
Add-Content -Path $log -Value "`nALL STEPS PASSED" -Encoding utf8

Set-Location $root
Start-Process powershell -ArgumentList '-NoExit', '-Command', 'python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000'

Set-Location (Join-Path $root "frontend")
Write-Host "`nOpen http://127.0.0.1:5173 in your browser." -ForegroundColor Green
npm run dev
