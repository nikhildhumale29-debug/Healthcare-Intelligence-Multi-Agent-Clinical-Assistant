# Builds and starts the whole app in Docker. Saves all output to docker.log.
Set-Location (Split-Path $PSScriptRoot -Parent)
$log = Join-Path (Get-Location) "docker.log"
Set-Content -Path $log -Value "Docker start $(Get-Date)" -Encoding utf8

cmd /c "docker compose up -d --build --wait 2>&1" | ForEach-Object {
    Write-Host $_
    Add-Content -Path $log -Value $_ -Encoding utf8
}

if ($LASTEXITCODE -ne 0) {
    # Save the backend and web messages to help find the cause.
    cmd /c "docker compose logs --tail 40 api web 2>&1" | ForEach-Object {
        Add-Content -Path $log -Value $_ -Encoding utf8
    }
    Add-Content -Path $log -Value "FAILED" -Encoding utf8
    Write-Host "Failed. Details are in docker.log." -ForegroundColor Red
    exit 1
}

Add-Content -Path $log -Value "ALL STEPS PASSED" -Encoding utf8
$address = docker compose port web 80
Write-Host "`nOpen http://$address in your browser." -ForegroundColor Green
