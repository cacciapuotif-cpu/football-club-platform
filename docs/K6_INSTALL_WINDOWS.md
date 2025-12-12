# k6 Installation Guide - Windows

## 📦 Installation Methods

### Method 1: Chocolatey (Recommended)

```powershell
# Install Chocolatey (if not already installed)
Set-ExecutionPolicy Bypass -Scope Process -Force
[System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072
iex ((New-Object System.Net.WebClient).DownloadString('https://community.chocolatey.org/install.ps1'))

# Install k6
choco install k6

# Verify
k6 version
```

### Method 2: Manual Download

1. Download from https://github.com/grafana/k6/releases
2. Extract `k6.exe` to `C:\Program Files\k6\`
3. Add to PATH:
   - System Properties → Environment Variables
   - Add `C:\Program Files\k6` to PATH

### Method 3: WSL (Windows Subsystem for Linux)

```bash
# In WSL
sudo gpg -k
sudo gpg --no-default-keyring --keyring /usr/share/keyrings/k6-archive-keyring.gpg --keyserver hkp://keyserver.ubuntu.com:80 --recv-keys C5AD17C747E3415A3642D57D77C6C491D6AC1D69
echo "deb [signed-by=/usr/share/keyrings/k6-archive-keyring.gpg] https://dl.k6.io/deb stable main" | sudo tee /etc/apt/sources.list.d/k6.list
sudo apt-get update
sudo apt-get install k6
```

## 🚀 Run Tests

```powershell
# Navigate to project root
cd "C:\Progetti Python\football-club-platform"

# Run smoke test
k6 run tests/k6/smoke.js

# Run load test
k6 run tests/k6/load.js

# Custom configuration
k6 run --vus 50 --duration 5m tests/k6/load.js
```

## 🐳 Alternative: Docker

```powershell
# Run k6 via Docker (workaround for path issues)
docker run --rm -i `
  --network=football_club_platform_network `
  -v "${PWD}/tests/k6:/scripts:ro" `
  grafana/k6 run `
  -e BASE_URL=http://football_club_platform_backend:8000/api/v1 `
  /scripts/smoke.js
```

## ✅ Verify Installation

```powershell
k6 version
# Should output: k6 v0.xx.x (...)
```
