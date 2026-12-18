[CmdletBinding()]
param(
    [ValidateRange(1, 65535)]
    [int]$Port = 8000,

    [switch]$RebuildFrontend,

    [switch]$DisableLiveTesting,

    [switch]$RequireApiKey,

    [string]$TunnelToken = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$frontendDir = Join-Path $repoRoot "frontend"
$distIndex = Join-Path $frontendDir "dist\index.html"

Write-Host "=== IndoClickbait Guard - Local Cloudflare Tunnel Launcher ===" -ForegroundColor Cyan

# 1. Pastikan cloudflared sudah terpasang sebelum memulai build atau server
$cloudflaredCmd = Get-Command cloudflared -ErrorAction SilentlyContinue
if ($null -eq $cloudflaredCmd) {
    Write-Host ""
    Write-Host "[ERROR] Perintah 'cloudflared' tidak ditemukan di PATH sistem." -ForegroundColor Red
    Write-Host "Silakan pasang Cloudflare Tunnel terlebih dahulu dengan perintah berikut:" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "    winget install --id Cloudflare.cloudflared" -ForegroundColor Green
    Write-Host ""
    Write-Host "Setelah instalasi selesai, buka ulang terminal PowerShell lalu jalankan kembali skrip ini."
    exit 1
}

# 2. Bangun frontend/dist bila diminta (-RebuildFrontend) atau belum tersedia
if ($RebuildFrontend.IsPresent -or -not (Test-Path -LiteralPath $distIndex)) {
    $npmCmd = Get-Command npm -ErrorAction SilentlyContinue
    if ($null -eq $npmCmd) {
        Write-Host "[ERROR] Perintah 'npm' tidak ditemukan. Pastikan Node.js & npm sudah terpasang." -ForegroundColor Red
        exit 1
    }

    if ($RebuildFrontend.IsPresent) {
        Write-Host "[1/3] Membangun ulang bundel produksi frontend (-RebuildFrontend)..." -ForegroundColor Cyan
    } else {
        Write-Host "[1/3] frontend/dist/index.html belum ditemukan. Menjalankan 'npm run build'..." -ForegroundColor Cyan
    }

    Push-Location $frontendDir
    try {
        & npm run build
        if ($LASTEXITCODE -ne 0) {
            Write-Host "[ERROR] Gagal menjalankan 'npm run build' di folder frontend/." -ForegroundColor Red
            exit $LASTEXITCODE
        }
    } finally {
        Pop-Location
    }

    if (-not (Test-Path -LiteralPath $distIndex)) {
        Write-Host "[ERROR] Build selesai tetapi berkas frontend/dist/index.html tidak ditemukan." -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "[1/3] Menggunakan bundel frontend/dist/index.html yang sudah tersedia." -ForegroundColor DarkGray
}

# 3. Tentukan interpreter Python / uvicorn dari venv proyek atau PATH
$venvPython = Join-Path $repoRoot "venv\Scripts\python.exe"
$dotVenvPython = Join-Path $repoRoot ".venv\Scripts\python.exe"

$uvicornFile = $null
$uvicornArgs = @()

if (Test-Path -LiteralPath $venvPython) {
    $uvicornFile = $venvPython
    $uvicornArgs = @("-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "$Port")
} elseif (Test-Path -LiteralPath $dotVenvPython) {
    $uvicornFile = $dotVenvPython
    $uvicornArgs = @("-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "$Port")
} else {
    $uvicornCmd = Get-Command uvicorn -ErrorAction SilentlyContinue
    if ($null -ne $uvicornCmd) {
        $uvicornFile = $uvicornCmd.Source
        $uvicornArgs = @("backend.main:app", "--host", "127.0.0.1", "--port", "$Port")
    } else {
        $pythonCmd = Get-Command python -ErrorAction SilentlyContinue
        if ($null -eq $pythonCmd) {
            Write-Host "[ERROR] Python / uvicorn tidak ditemukan di venv maupun PATH." -ForegroundColor Red
            exit 1
        }
        $uvicornFile = $pythonCmd.Source
        $uvicornArgs = @("-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "$Port")
    }
}

# Simpan state env awal agar sesi PowerShell pengguna tetap bersih setelah selesai
$prevAllowLiveTesting = $env:ALLOW_LIVE_TESTING_STREAM
$prevRequireApiKey = $env:REQUIRE_API_KEY
$uvicornProc = $null

try {
    if ($DisableLiveTesting.IsPresent) {
        $env:ALLOW_LIVE_TESTING_STREAM = "false"
    } elseif ([string]::IsNullOrWhiteSpace($env:ALLOW_LIVE_TESTING_STREAM)) {
        $env:ALLOW_LIVE_TESTING_STREAM = "true"
    }

    if ($RequireApiKey.IsPresent) {
        $env:REQUIRE_API_KEY = "true"
    } elseif ([string]::IsNullOrWhiteSpace($env:REQUIRE_API_KEY)) {
        $env:REQUIRE_API_KEY = "false"
    }

    $localOrigin = "http://127.0.0.1:$Port"
    $healthUrl = "$localOrigin/api/v1/health"

    Write-Host "[2/3] Menjalankan server single-origin FastAPI di $localOrigin (tanpa --reload)..." -ForegroundColor Cyan
    Write-Host "      ALLOW_LIVE_TESTING_STREAM=$($env:ALLOW_LIVE_TESTING_STREAM) | REQUIRE_API_KEY=$($env:REQUIRE_API_KEY)" -ForegroundColor DarkGray

    $uvicornProc = Start-Process `
        -FilePath $uvicornFile `
        -ArgumentList $uvicornArgs `
        -WorkingDirectory $repoRoot `
        -PassThru `
        -NoNewWindow

    # Tunggu hingga /api/v1/health merespons 200 OK (maksimal ~30 detik)
    $isReady = $false
    $maxAttempts = 60
    for ($attempt = 1; $attempt -le $maxAttempts; $attempt++) {
        if ($uvicornProc.HasExited) {
            Write-Host "[ERROR] Proses uvicorn berhenti lebih awal (exit code: $($uvicornProc.ExitCode)). Pastikan port $Port tidak sedang dipakai." -ForegroundColor Red
            exit 1
        }

        try {
            $resp = Invoke-WebRequest -Uri $healthUrl -Method Get -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
            if ($resp.StatusCode -eq 200) {
                $isReady = $true
                break
            }
        } catch {
            # Server masih memuat pipeline ML & koneksi SQLite
        }

        Start-Sleep -Milliseconds 500
    }

    if (-not $isReady) {
        Write-Host "[ERROR] Server FastAPI tidak merespons 200 OK pada $healthUrl dalam batas waktu 30 detik." -ForegroundColor Red
        exit 1
    }

    Write-Host "      FastAPI siap (200 OK): $localOrigin (Swagger UI: $localOrigin/docs)" -ForegroundColor Green

    if ([string]::IsNullOrWhiteSpace($TunnelToken)) {
        Write-Host "[3/3] Membuka Cloudflare Quick Tunnel -> $localOrigin (tekan Ctrl+C untuk menghentikan)..." -ForegroundColor Cyan
        & $cloudflaredCmd.Source tunnel --url $localOrigin
    } else {
        Write-Host "[3/3] Menjalankan Cloudflare Named Tunnel dengan token (tekan Ctrl+C untuk menghentikan)..." -ForegroundColor Cyan
        & $cloudflaredCmd.Source tunnel run --token $TunnelToken.Trim()
    }
} finally {
    if ($null -ne $uvicornProc) {
        try {
            if (-not $uvicornProc.HasExited) {
                Write-Host ""
                Write-Host "Menghentikan proses FastAPI/uvicorn (PID $($uvicornProc.Id))..." -ForegroundColor Yellow
                Stop-Process -Id $uvicornProc.Id -Force -ErrorAction SilentlyContinue
                $null = $uvicornProc.WaitForExit(5000)
                Write-Host "Proses FastAPI berhasil dihentikan dengan bersih." -ForegroundColor Green
            }
        } catch {
            # Abaikan jika proses sudah berhenti bersamaan dengan sinyal Ctrl+C
        }
    }

    $env:ALLOW_LIVE_TESTING_STREAM = $prevAllowLiveTesting
    $env:REQUIRE_API_KEY = $prevRequireApiKey
}
