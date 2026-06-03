# Seeds a sample incident when running docker compose only (no K8s)
$api = if ($env:API_URL) { $env:API_URL } else { "http://localhost:8000" }
$body = @{
    resource_type = "pod"
    resource_name = "demo-seed"
    namespace = "self-healing"
    severity = "warning"
    reason = "DemoSeed"
    message = "Sample incident from seed script"
    action_taken = "none"
    healed = "yes"
    cluster = "docker-compose"
} | ConvertTo-Json

Invoke-RestMethod -Uri "$api/api/incidents" -Method Post -Body $body -ContentType "application/json"
Write-Host "Sample incident created at $api"
