@echo off
setlocal
cd /d "%~dp0.."
set "PYTHONHOME="
set "PYTHONPATH="
set "BASE="
echo [1/4] Checking Python for %~1...
call :probe "%CD%\.venv\Scripts\python.exe"
if defined BASE goto ready
for %%V in (3.12 3.13 3.11 3.10) do (
    for %%H in (HKCU HKLM) do (
        for /f "tokens=2,*" %%A in ('reg query "%%H\Software\Python\PythonCore\%%V\InstallPath" /v ExecutablePath 2^>nul') do call :probe "%%B"
    )
    call :probe "%LOCALAPPDATA%\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.%%V_qbz5n2kfra8p0\python.exe"
    if defined BASE goto ready
)
for /f "delims=" %%P in ('where.exe python.exe 2^>nul') do if /i not "%%P"=="%LOCALAPPDATA%\Microsoft\WindowsApps\python.exe" call :probe "%%P"
if defined BASE goto ready

rem Only the Python installer needs a bootstrap before Python is available.
echo Installing Python 3.12 for this Windows user...
powershell.exe -NoProfile -NonInteractive -Command ^
 "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; $env:PSModulePath=$PSHOME+'\Modules';" ^
 "if (![Environment]::Is64BitOperatingSystem) {throw '64-bit Windows required'};" ^
 "$lock=[Threading.Mutex]::new($false,'Local\SkopjePythonInstall'); try { [void]$lock.WaitOne() } catch [Threading.AbandonedMutexException] {};" ^
 "if (Test-Path ($env:LOCALAPPDATA+'\Programs\Python\Python312\python.exe')) {exit 0};" ^
 "$file=Join-Path $env:TEMP ([guid]::NewGuid().ToString()+'.exe'); try {" ^
 "[Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12;" ^
 "foreach ($n in 1..3) {try {Invoke-WebRequest -UseBasicParsing -Uri 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe' -OutFile $file -TimeoutSec 120; break} catch {if ($n -eq 3) {throw}; Start-Sleep 2}};" ^
 "$sig=Get-AuthenticodeSignature -LiteralPath $file; if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.GetNameInfo('SimpleName',$false) -ne 'Python Software Foundation' -or (Get-FileHash $file).Hash -ne '67B5635E80EA51072B87941312D00EC8927C4DB9BA18938F7AD2D27B328B95FB') {throw 'Python installer verification failed'};" ^
 "$p=Start-Process -FilePath $file -ArgumentList '/quiet InstallAllUsers=0 Include_launcher=0 Include_pip=1 Include_tcltk=1 Include_test=0 PrependPath=0' -Wait -PassThru -WindowStyle Hidden; exit $p.ExitCode" ^
 "} finally {Remove-Item -LiteralPath $file -Force -ErrorAction SilentlyContinue; $lock.Dispose()}"
if errorlevel 1 exit /b 1
call :probe "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not defined BASE (
    echo Could not start Python. Repair 64-bit Python 3.12 with pip and Tcl/Tk enabled.
    exit /b 1
)

:ready
rem Read the entire block before the updater can replace this batch file.
(
    "%BASE%" -I tools\setup_windows.py "%~1"
    if errorlevel 1 exit /b 1
    exit /b 0
)

:probe
if defined BASE exit /b 0
if not exist "%~1" exit /b 0
"%~1" -I -c "import sys,venv,tkinter,ensurepip,pip; sys.exit(not (sys.maxsize > 2**32 and (3,10) <= sys.version_info[:2] <= (3,13)))" >nul 2>nul
if not errorlevel 1 set "BASE=%~1"
exit /b 0
