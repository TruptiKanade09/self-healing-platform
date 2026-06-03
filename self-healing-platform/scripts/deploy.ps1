# Build images, load into Kind, apply manifests
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Cluster = "self-healing"

function Build-And-Load($name, $path) {
    $image = "self-healing-$name`:latest"
    Write-Host "Building $image ..."
    docker build -t $image $path
    kind load docker-image $image --name $Cluster
}

Build-And-Load "backend" (Join-Path $Root "backend")
Write-Host "Building self-healing-frontend:latest ..."
docker build -t self-healing-frontend:latest --build-arg VITE_API_URL=http://localhost:8000 (Join-Path $Root "frontend")
kind load docker-image self-healing-frontend:latest --name $Cluster
Build-And-Load "health-checker" (Join-Path $Root "health-checker")
Build-And-Load "demo-app" (Join-Path $Root "demo-app")

kubectl apply -f (Join-Path $Root "k8s\namespace.yaml")
kubectl apply -f (Join-Path $Root "k8s\rbac.yaml")
kubectl apply -f (Join-Path $Root "k8s\backend.yaml")
kubectl apply -f (Join-Path $Root "k8s\frontend.yaml")
kubectl apply -f (Join-Path $Root "k8s\health-checker.yaml")
kubectl apply -f (Join-Path $Root "k8s\demo-app.yaml")

kubectl rollout status deployment/backend -n self-healing --timeout=120s
kubectl rollout status deployment/health-checker -n self-healing --timeout=120s
kubectl rollout status deployment/demo-app -n self-healing --timeout=120s

Write-Host ""
Write-Host "Deployed. Port-forward dashboard:"
Write-Host "  kubectl port-forward -n self-healing svc/frontend 5173:80"
Write-Host "  kubectl port-forward -n self-healing svc/backend 8000:8000"
Write-Host ""
Write-Host "Simulate failure:"
Write-Host "  kubectl exec -n self-healing deploy/demo-app -- wget -qO- http://localhost:8080/crash"
