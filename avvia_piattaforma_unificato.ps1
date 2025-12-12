# Script PowerShell unificato per avvio completo piattaforma Football Club Platform
# Avvia TUTTI i 4 container Docker in modo stabile e automatico

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Football Club Platform - Avvio Unificato" -ForegroundColor Cyan
Write-Host "  4 Container: DB + Redis + Backend + Frontend" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$ErrorActionPreference = "Stop"

# STEP 1: Verifica Docker
Write-Host "[1/6] Verifica Docker..." -ForegroundColor Yellow
try {
    docker ps | Out-Null
    Write-Host "  [OK] Docker in esecuzione" -ForegroundColor Green
} catch {
    Write-Host "  [ERRORE] Docker non trovato o non in esecuzione!" -ForegroundColor Red
    Write-Host "  Avvia Docker Desktop prima di continuare." -ForegroundColor Yellow
    exit 1
}
Write-Host ""

# STEP 2: Verifica file .env
Write-Host "[2/6] Verifica configurazione..." -ForegroundColor Yellow
if (-not (Test-Path ".env")) {
    Write-Host "  [WARNING] File .env non trovato, verranno usati i default" -ForegroundColor Yellow
} else {
    Write-Host "  [OK] File .env presente" -ForegroundColor Green
}
Write-Host ""

# STEP 3: Verifica docker-compose.yml
Write-Host "[3/6] Verifica docker-compose.yml..." -ForegroundColor Yellow
if (-not (Test-Path "docker-compose.yml")) {
    Write-Host "  [ERRORE] File docker-compose.yml non trovato!" -ForegroundColor Red
    exit 1
}
Write-Host "  [OK] File docker-compose.yml presente" -ForegroundColor Green
Write-Host ""

# STEP 4: Avvia TUTTI i container
Write-Host "[4/6] Avvio container (DB, Redis, Backend, Frontend)..." -ForegroundColor Yellow
Write-Host "  Questo potrebbe richiedere qualche minuto la prima volta..." -ForegroundColor Cyan

try {
    # Avvia tutti i servizi definiti in docker-compose.yml
    # I volumi verranno creati automaticamente se non esistono
    docker compose up -d db redis backend frontend
    
    Write-Host "  [OK] Container avviati" -ForegroundColor Green
    Write-Host "  Attesa 25 secondi per inizializzazione servizi..." -ForegroundColor Yellow
    Start-Sleep -Seconds 25
} catch {
    Write-Host "  [ERRORE] Impossibile avviare i container: $_" -ForegroundColor Red
    Write-Host "  Controlla i log con: docker compose logs" -ForegroundColor Yellow
    exit 1
}
Write-Host ""

# STEP 5: Verifica stato container
Write-Host "[5/6] Verifica stato servizi..." -ForegroundColor Yellow

$containers = @(
    @{Name="football_club_platform_db"; Port=5432; Service="Database"},
    @{Name="football_club_platform_redis"; Port=6379; Service="Redis"},
    @{Name="football_club_platform_backend"; Port=8000; Service="Backend API"},
    @{Name="football_club_platform_frontend"; Port=3000; Service="Frontend"}
)

$allHealthy = $true

foreach ($container in $containers) {
    $status = docker inspect --format='{{.State.Status}}' $container.Name 2>$null
    
    if ($status -eq "running") {
        Write-Host "  ✅ $($container.Service): RUNNING (porta $($container.Port))" -ForegroundColor Green
    } else {
        Write-Host "  ❌ $($container.Service): $status" -ForegroundColor Red
        $allHealthy = $false
    }
}

Write-Host ""

# STEP 6: Health checks
Write-Host "[6/6] Verifica health endpoints..." -ForegroundColor Yellow

# Backend health
Write-Host "  - Backend health..." -NoNewline
$maxRetries = 6
$retryCount = 0
$backendReady = $false

while ($retryCount -lt $maxRetries -and -not $backendReady) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8000/healthz" -TimeoutSec 5 -UseBasicParsing -ErrorAction SilentlyContinue
        if ($response.StatusCode -eq 200) {
            Write-Host " [OK]" -ForegroundColor Green
            $backendReady = $true
        }
    } catch {
        $retryCount++
        if ($retryCount -lt $maxRetries) {
            Write-Host "." -NoNewline
            Start-Sleep -Seconds 5
        } else {
            Write-Host " [FAIL]" -ForegroundColor Red
            Write-Host "    Verifica log: docker compose logs backend" -ForegroundColor Yellow
        }
    }
}

# PyTorch ML health
if ($backendReady) {
    Write-Host "  - PyTorch ML engine..." -NoNewline
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8000/api/v1/ml/player-progress/health" -TimeoutSec 5 -UseBasicParsing -ErrorAction SilentlyContinue
        $health = $response.Content | ConvertFrom-Json
        
        if ($health.torch_available -and $health.model_file_exists) {
            Write-Host " [OK - PyTorch]" -ForegroundColor Green
        } elseif ($health.torch_available) {
            Write-Host " [OK - PyTorch disponibile, modello non addestrato]" -ForegroundColor Yellow
            Write-Host "    Esegui: python -m app.ml.player_progress.train" -ForegroundColor Cyan
        } else {
            Write-Host " [WARNING - Fallback heuristic]" -ForegroundColor Yellow
        }
    } catch {
        Write-Host " [FAIL]" -ForegroundColor Red
    }
}

# Frontend
Write-Host "  - Frontend..." -NoNewline
try {
    $response = Invoke-WebRequest -Uri "http://localhost:3000" -TimeoutSec 5 -UseBasicParsing -ErrorAction SilentlyContinue
    if ($response.StatusCode -eq 200) {
        Write-Host " [OK]" -ForegroundColor Green
    }
} catch {
    Write-Host " [FAIL]" -ForegroundColor Red
    Write-Host "    Verifica log: docker compose logs frontend" -ForegroundColor Yellow
}

Write-Host ""

# Riepilogo finale
if ($allHealthy) {
    Write-Host "========================================" -ForegroundColor Green
    Write-Host "  ✅ Piattaforma Completamente Avviata!" -ForegroundColor Green
    Write-Host "========================================" -ForegroundColor Green
} else {
    Write-Host "========================================" -ForegroundColor Yellow
    Write-Host "  ⚠️  Alcuni container hanno problemi" -ForegroundColor Yellow
    Write-Host "========================================" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Accesso Servizi:" -ForegroundColor Cyan
Write-Host "  🌐 Frontend:     http://localhost:3000" -ForegroundColor White
Write-Host "  📡 Backend API:  http://localhost:8000" -ForegroundColor White
Write-Host "  📚 API Docs:     http://localhost:8000/docs" -ForegroundColor White
Write-Host "  ❤️  Health Check: http://localhost:8000/healthz" -ForegroundColor White
Write-Host "  🧠 ML Health:    http://localhost:8000/api/v1/ml/player-progress/health" -ForegroundColor White
Write-Host ""
Write-Host "Gestione Container:" -ForegroundColor Cyan
Write-Host "  🔍 Stato:        docker compose ps" -ForegroundColor White
Write-Host "  📋 Log:          docker compose logs -f" -ForegroundColor White
Write-Host "  🛑 Ferma:        docker compose stop" -ForegroundColor White
Write-Host "  🗑️  Rimuovi:      docker compose down" -ForegroundColor White
Write-Host ""
Write-Host "Nota: I container sono configurati con 'restart: unless-stopped'" -ForegroundColor Yellow
Write-Host "      Si riavvieranno automaticamente dopo reboot di Docker." -ForegroundColor Yellow
Write-Host ""
Write-Host "🚀 Setup completato!" -ForegroundColor Green
Write-Host ""

