# Runs all tests (saved to api_test.log), then starts the API on this laptop only.
# Press Ctrl+C to stop the API.
Set-Location (Split-Path $PSScriptRoot -Parent)
$log = Join-Path (Get-Location) "api_test.log"
Set-Content -Path $log -Value "Tests started $(Get-Date)" -Encoding utf8

docker compose up -d --wait postgres
if ($LASTEXITCODE -ne 0) { Write-Host "Database did not start." -ForegroundColor Red; exit 1 }

cmd /c "python -m pytest -v 2>&1" | ForEach-Object {
    Write-Host $_
    Add-Content -Path $log -Value $_ -Encoding utf8
}
if ($LASTEXITCODE -ne 0) { Write-Host "Tests failed." -ForegroundColor Red; exit 1 }

Write-Host "`nOpen http://127.0.0.1:8000/docs in your browser." -ForegroundColor Green
python -m uvicorn src.api.main:app --host 127.0.0.1 --port 8000
