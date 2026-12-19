param([Parameter(Mandatory)][ValidateSet('imageCapture','libraryExplorer')][string]$App)
$ErrorActionPreference = 'Stop'
# Use Windows PowerShell's built-in modules even when launched from PowerShell 7.
$env:PSModulePath = "$PSHOME\Modules"
Set-Location -LiteralPath (Split-Path $PSScriptRoot -Parent)
$python = Join-Path $PWD '.venv\Scripts\python.exe'
$env:PYTHONHOME = $null
$env:PYTHONPATH = $null
$env:PIP_DISABLE_PIP_VERSION_CHECK = '1'
$env:PIP_NO_INPUT = '1'

function Get-SetupDownload($url, $file) {
    $ProgressPreference = 'SilentlyContinue'
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    foreach ($attempt in 1..3) {
        try {
            Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $file -TimeoutSec 120
            return
        } catch {
            if ($attempt -eq 3) { throw }
            Write-Host "Download interrupted. Retrying..."
            Start-Sleep -Seconds 2
        }
    }
}

function Install-SignedProgram($name, $url, $publisher, $options) {
    Write-Host "Downloading and installing $name..." -ForegroundColor Cyan
    $file = Join-Path $env:TEMP ("skopje-" + [guid]::NewGuid() + ".exe")
    try {
        Get-SetupDownload $url $file
        $signature = Get-AuthenticodeSignature -LiteralPath $file
        if ($signature.Status -ne 'Valid' -or
            $signature.SignerCertificate.GetNameInfo('SimpleName', $false) -ne $publisher) {
            throw "Could not verify the signature for $name. Installation stopped."
        }
        $process = Start-Process -FilePath $file -ArgumentList $options -Wait -PassThru -WindowStyle Hidden
        if ($process.ExitCode -eq 3010) { throw "Restart Windows to finish installing $name, then launch again." }
        if ($process.ExitCode -ne 0) { throw "$name installer returned $($process.ExitCode). Install $name manually and retry." }
    } finally {
        Remove-Item -LiteralPath $file -Force -ErrorAction SilentlyContinue
    }
}

function Test-Interpreter($exe) {
    if (!$exe -or !(Test-Path -LiteralPath $exe -PathType Leaf)) { return $false }
    $probe = 'import sys,venv,tkinter,ensurepip,pip; sys.exit(not (sys.maxsize > 2**32 and (3,10) <= sys.version_info[:2] <= (3,13)))'
    try {
        & $exe -I -c $probe
        return $LASTEXITCODE -eq 0
    } catch { return $false }
}

function Initialize-Python {
    if (Test-Interpreter $python) { return }
    $default = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
    $candidates = @($default)
    foreach ($version in '3.12','3.13','3.11','3.10') {
        foreach ($hive in 'HKCU','HKLM') {
            $key = "$($hive):\Software\Python\PythonCore\$version\InstallPath"
            if (Test-Path $key) { $candidates += (Get-Item $key).GetValue('ExecutablePath') }
        }
        $candidates += "$env:LOCALAPPDATA\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.$($version)_qbz5n2kfra8p0\python.exe"
    }
    $candidates += Get-Command python.exe -All -ErrorAction SilentlyContinue |
        Where-Object { $_.Source -notlike '*\WindowsApps\python.exe' } | Select-Object -ExpandProperty Source
    $base = $candidates | Where-Object {
        $_ -and $_ -notlike "$PWD\.venv\*" -and (Test-Interpreter $_)
    } | Select-Object -First 1
    if (!$base) {
        Install-SignedProgram 'Python 3.12' 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe' 'Python Software Foundation' '/quiet InstallAllUsers=0 Include_launcher=0 Include_pip=1 Include_tcltk=1 Include_test=0 PrependPath=0'
        $base = $default
        if (!(Test-Interpreter $base)) { throw "Repair Python 3.12 with pip and Tcl/Tk enabled." }
    }
    New-ProjectEnvironment $base
}

function New-ProjectEnvironment($base) {
    if (Test-Path .venv) {
        $backup = ".venv-backup-" + [guid]::NewGuid()
        Write-Host "Saving the unusable environment as $backup"
        Rename-Item -LiteralPath .venv -NewName $backup
    }
    Write-Host "Creating a private Python environment..."
    & $base -I -m venv .venv
    if ($LASTEXITCODE -ne 0 -or !(Test-Interpreter $python)) { throw 'Could not create .venv. Check free space and folder permissions.' }
}

function Test-ChromeInstalled {
    foreach ($folder in $env:ProgramFiles, [Environment]::GetEnvironmentVariable('ProgramFiles(x86)'), $env:LOCALAPPDATA) {
        if (Test-Path -LiteralPath "$folder\Google\Chrome\Application\chrome.exe") { return $true }
    }
    return $false
}

function Initialize-Packages {
    $stamp = '.venv\skopje-requirements.txt'
    $hash = (Get-FileHash requirements.txt).Hash
    if ((Test-Path $stamp) -and (Get-Content $stamp) -eq $hash) {
        & $python -I -c "import importlib.util as u,sys; sys.exit(not all(u.find_spec(n) for n in 'torch torchvision ultralytics cv2 scipy numpy PIL psutil fastapi uvicorn shapely httpx playwright py_straight_skeleton python_multipart transformers huggingface_hub'.split()))"
        if ($LASTEXITCODE -eq 0) { return }
    }
    Write-Host "Installing missing packages. The first run may take several minutes." -ForegroundColor Cyan
    $pipOptions = @('-I','-m','pip','install','--prefer-binary','--no-compile','--timeout','60','--retries','4')
    if ((Get-Command nvidia-smi.exe -ErrorAction SilentlyContinue) -and
        !(Test-Path '.venv\Lib\site-packages\torch')) {
        $gpu = nvidia-smi.exe | Out-String
        if ($gpu -match 'CUDA Version:\s*(\d+\.\d+)' -and [version]$Matches[1] -ge [version]'12.6') {
            $build = if ([version]$Matches[1] -ge [version]'12.8') { 'cu128' } else { 'cu126' }
            Write-Host "Installing GPU support for NVIDIA ($build)..."
            & $python @pipOptions torch torchvision --index-url "https://download.pytorch.org/whl/$build"
            if ($LASTEXITCODE -ne 0) { Write-Warning 'GPU download failed. Continuing with standard packages.' }
        }
    }
    & $python @pipOptions -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Package installation failed. Check internet access and free space, then retry.' }
    & $python -I -m pip check
    if ($LASTEXITCODE -ne 0) { throw 'Python dependencies conflict. Close both apps, rename .venv and retry.' }
    & $python -I -c "import torch, torchvision, cv2, scipy, shapely, fastapi, uvicorn, playwright.sync_api, py_straight_skeleton"
    if ($LASTEXITCODE -ne 0) { throw 'A library could not load. Check the error above and repair the Microsoft Visual C++ x64 runtime.' }
    Set-Content -LiteralPath $stamp -Value $hash
}

function Initialize-Model {
    if (Test-Path -LiteralPath 'yolo26s-sem.pt' -PathType Leaf) { return }
    Write-Host "Downloading the building segmentation model..."
    $file = Join-Path $PWD '.venv\yolo26s-sem.part'
    Get-SetupDownload 'https://github.com/ultralytics/assets/releases/download/v8.4.0/yolo26s-sem.pt' $file
    if ((Get-FileHash $file).Hash -ne 'BC3E2152329831303DE83E1AF91D4B57D547E8794DE8BB6EDB1F2A622D1D5435') {
        throw 'Model verification failed.'
    }
    Move-Item -LiteralPath $file -Destination 'yolo26s-sem.pt'
}

function Test-WindowsSupport {
    $windows = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
    if (![Environment]::Is64BitOperatingSystem -or [int]$windows.CurrentBuildNumber -lt 10240) {
        throw 'Setup needs 64-bit Windows 10 or later for Chrome and Python packages. Windows 11 x64 is recommended.'
    }
    if ($windows.InstallationType -eq 'Client' -and [int]$windows.CurrentBuildNumber -lt 22000) {
        Write-Warning 'Windows 10 detected. Setup will continue, but Street View automation may require Windows 11.'
    }
}

function Start-Setup {
    Test-WindowsSupport
    Write-Host "[1/4] Checking Python for $App..." -ForegroundColor Cyan
    Initialize-Python
    & $python -I tools\startup_update.py $App
    if (Test-Path -LiteralPath '.skopje-pending') {
        throw 'Update recovery is incomplete. Close both apps and retry. Keep .skopje-pending for recovery.'
    }
    Write-Host '[2/4] Checking Chrome and Windows libraries...' -ForegroundColor Cyan
    if (!(Test-ChromeInstalled)) {
        Install-SignedProgram 'Google Chrome' 'https://dl.google.com/chrome/install/latest/chrome_installer.exe' 'Google LLC' '/silent /install'
        if (!(Test-ChromeInstalled)) { throw 'Chrome was not found after setup. Install Google Chrome and retry.' }
    }
    if (!(Test-Path "$env:windir\System32\msvcp140.dll") -or !(Test-Path "$env:windir\System32\vcruntime140_1.dll")) {
        Install-SignedProgram 'Microsoft Visual C++ x64' 'https://aka.ms/vs/17/release/vc_redist.x64.exe' 'Microsoft Corporation' '/install /quiet /norestart'
    }
    Write-Host '[3/4] Checking Python packages...' -ForegroundColor Cyan
    Initialize-Packages
    Write-Host '[4/4] Checking model files...' -ForegroundColor Cyan
    try { Initialize-Model } catch { Write-Warning "Segmentation unavailable. Will retry next time. $_" }
    Write-Host "Ready. Opening $App..." -ForegroundColor Green
}

if ($MyInvocation.InvocationName -ne '.') {
    $lock = [Threading.Mutex]::new($false, 'Local\SkopjeTexturizerSetup')
    try {
        try {
            if (!$lock.WaitOne(0)) {
                Write-Host 'Waiting for the other launcher to finish setup...'
                [void]$lock.WaitOne()
            }
        } catch [Threading.AbandonedMutexException] { }
        Start-Setup
    } catch {
        Write-Host "Setup stopped. $_" -ForegroundColor Red
        exit 1
    } finally {
        $lock.Dispose()
    }
}
