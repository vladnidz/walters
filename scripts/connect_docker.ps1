Param(
    [string]$Host,
    [string]$ContextName = "remote",
    [string]$SshKeyPath
)

function Check-Docker {
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
        Write-Error "Docker CLI not found. Install Docker Desktop or Docker Engine first."
        exit 1
    }
    docker version | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Cannot communicate with Docker daemon. Ensure Docker is running."
        exit 1
    }
}

Check-Docker

if (-not $Host) {
    Write-Host "No host provided. Showing local Docker info:" -ForegroundColor Cyan
    docker info
    exit 0
}

$hostUri = if ($Host -match '^ssh://') { $Host } else { "ssh://$Host" }

Write-Host "Creating docker context '$ContextName' -> $hostUri" -ForegroundColor Cyan
try {
    docker context create $ContextName --docker "host=$hostUri" | Write-Host
} catch {
    Write-Warning "docker context create failed. If it already exists, we'll try to use it."
}

Write-Host "Switching to context '$ContextName'" -ForegroundColor Cyan
docker context use $ContextName

Write-Host "Listing containers on $hostUri:" -ForegroundColor Green
docker ps

Write-Host "If SSH key is required, add it to your SSH agent or ~/.ssh/config. Example ~/.ssh/config entry:" -ForegroundColor Yellow
Write-Host "Host myremote" -ForegroundColor Yellow
Write-Host "    HostName example.com" -ForegroundColor Yellow
if ($SshKeyPath) {
    Write-Host "    IdentityFile $SshKeyPath" -ForegroundColor Yellow
}

Write-Host "Done. To revert to local Docker: docker context use default" -ForegroundColor Cyan
