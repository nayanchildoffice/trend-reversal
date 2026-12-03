# Trend Intelligence V17 - automatic installer (called by 1_INSTALL.bat; safe to re-run)
param([switch]$Force, [switch]$NoTask, [switch]$NoShortcut)
$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $Root
$Log = Join-Path $Root "logs\install.log"
New-Item -ItemType Directory -Force -Path (Join-Path $Root "logs") | Out-Null
function Say($m) { $t = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss"); Write-Host $m; Add-Content -LiteralPath $Log -Value "$t $m" }

function Test-Py($exe, $pre) {
    try {
        $v = & $exe @pre -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null
        if ($LASTEXITCODE -eq 0 -and $v -match '^3\.(\d+)$' -and [int]$Matches[1] -ge 11) { return $v }
    } catch {}
    return $null
}

function Find-Python {
    foreach ($ver in @("3.13", "3.12", "3.11", "3.14")) {
        if (Get-Command py -ErrorAction SilentlyContinue) {
            $v = Test-Py "py" @("-$ver"); if ($v) { return @{exe = "py"; pre = @("-$ver"); ver = $v} }
        }
    }
    foreach ($exe in @("python", "python3")) {
        $cmd = Get-Command $exe -ErrorAction SilentlyContinue
        if ($cmd -and $cmd.Source -notmatch "WindowsApps") {
            $v = Test-Py $exe @(); if ($v) { return @{exe = $exe; pre = @(); ver = $v} }
        }
    }
    foreach ($p in @("$env:LOCALAPPDATA\Programs\Python\Python313\python.exe", "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe",
                     "$env:LOCALAPPDATA\Programs\Python\Python311\python.exe", "C:\Program Files\Python313\python.exe", "C:\Program Files\Python312\python.exe")) {
        if (Test-Path -LiteralPath $p) { $v = Test-Py $p @(); if ($v) { return @{exe = $p; pre = @(); ver = $v} } }
    }
    return $null
}

Say "=== Trend Intelligence V17 setup ($Root) ==="
$py = Find-Python
if (-not $py) {
    Say "Python 3.11-3.13 not found. Trying to install Python 3.12 with winget (you may see a Windows prompt)..."
    if (Get-Command winget -ErrorAction SilentlyContinue) {
        try {
            winget install --id Python.Python.3.12 -e --scope user --silent --accept-package-agreements --accept-source-agreements | Out-Host
        } catch { Say "winget failed: $_" }
        $env:Path = [Environment]::GetEnvironmentVariable("Path", "User") + ";" + [Environment]::GetEnvironmentVariable("Path", "Machine")
        $py = Find-Python
    }
}
if (-not $py) {
    Say "ERROR: Python could not be installed automatically."
    Say "Install Python 3.12 from https://www.python.org/downloads/windows/ (tick 'Add python.exe to PATH'), then run 1_INSTALL.bat again."
    exit 2
}
Say "Using Python $($py.ver) ($($py.exe) $($py.pre -join ' '))"

$venvPy = Join-Path $Root ".venv\Scripts\python.exe"
if ($Force -and (Test-Path ".venv")) { Say "Removing old environment"; Remove-Item -Recurse -Force ".venv" }
if (-not (Test-Path -LiteralPath $venvPy)) {
    Say "Creating private Python environment (.venv)"
    & $py.exe @($py.pre) -m venv .venv
    if ($LASTEXITCODE -ne 0) { Say "ERROR: could not create virtual environment"; exit 3 }
}

$reqHash = (Get-FileHash -LiteralPath (Join-Path $Root "requirements.txt") -Algorithm SHA256).Hash
$marker = Join-Path $Root ".venv\installed.ok"
if ($Force -or -not (Test-Path -LiteralPath $marker) -or ((Get-Content -LiteralPath $marker -Raw).Trim() -ne $reqHash)) {
    Say "Installing / updating packages (first run takes 2-5 minutes; internet required)"
    & $venvPy -m pip install --upgrade pip --disable-pip-version-check -q | Out-Host
    $ok = $false
    for ($i = 1; $i -le 3 -and -not $ok; $i++) {
        & $venvPy -m pip install -r requirements.txt --disable-pip-version-check --prefer-binary | Out-Host
        if ($LASTEXITCODE -eq 0) { $ok = $true } else { Say "pip attempt $i failed; retrying in 10 s"; Start-Sleep 10 }
    }
    if (-not $ok) { Say "ERROR: package installation failed. Check internet/proxy, then run tools\INSTALL_REPAIR.bat"; exit 4 }
    & $venvPy -c "import streamlit, pandas, numpy, requests, plotly, yfinance, openpyxl, xlsxwriter, reportlab; print('imports OK')"
    if ($LASTEXITCODE -ne 0) { Say "ERROR: packages installed but failed to import"; exit 5 }
    Set-Content -LiteralPath $marker -Value $reqHash
    Say "Packages installed"
}

if (-not $NoShortcut) {
    try {
        $desk = [Environment]::GetFolderPath("Desktop")
        $lnk = Join-Path $desk "Trend Intelligence.lnk"
        $ws = New-Object -ComObject WScript.Shell
        $s = $ws.CreateShortcut($lnk)
        $s.TargetPath = Join-Path $Root "2_START.bat"
        $s.WorkingDirectory = $Root
        $s.IconLocation = "$env:SystemRoot\System32\imageres.dll,144"
        $s.Description = "Trend Intelligence V17 - MF, Stock & ETF research"
        $s.Save()
        Say "Desktop shortcut: $lnk"
    } catch { Say "Shortcut not created: $_" }
}

if (-not $NoTask) {
    try {
        $bat = Join-Path $Root "tools\DAILY_REFRESH.bat"
        schtasks /Create /F /SC DAILY /ST 08:30 /TN "TrendIntelligenceDailyResearch" /TR "`"$bat`" /quiet" | Out-Null
        if ($LASTEXITCODE -eq 0) { Say "Scheduled daily research refresh at 08:30 (Task Scheduler: TrendIntelligenceDailyResearch)" }
        else { Say "Scheduled task not created (exit $LASTEXITCODE) - use tools\DAILY_REFRESH.bat manually" }
    } catch { Say "Scheduled task not created: $_" }
}
Say "Setup complete."
exit 0
