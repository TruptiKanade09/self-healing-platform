# Creates a free local Kubernetes cluster with Kind
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

if (-not (Get-Command kind -ErrorAction SilentlyContinue)) {
    Write-Host "Install Kind: https://kind.sigs.k8s.io/docs/user/quick-start/#installation"
    exit 1
}

$config = Join-Path $Root "k8s\kind-config.yaml"
if (kind get clusters 2>$null | Select-String -Pattern "^self-healing$") {
    Write-Host "Cluster 'self-healing' already exists. Skip creation or run: kind delete cluster --name self-healing"
} else {
    kind create cluster --name self-healing --config $config
}

kubectl cluster-info --context kind-self-healing
Write-Host "Done. Next: .\scripts\deploy.ps1"
