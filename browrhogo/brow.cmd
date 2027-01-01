@echo off
rem BrowRhogo on your own computer: double click. By Mauk Tenieb & Korhogo, MIT License.
setlocal
set "D=%LOCALAPPDATA%\BrowRhogo"
set "RAW=https://raw.githubusercontent.com/MaukTenieb/reporhogo/main/browrhogo"
if not exist "%D%" mkdir "%D%"
cd /d "%D%"
for %%F in (brow.py mind.py hunt.py elsewhere.py study.py work.py serve.py trial.py live.py twins.py state.py holders.py kits.py facts.py requirements.txt) do curl -fsSL -o "%%F" "%RAW%/%%F" || echo %%F: the previous copy stays
set "UV=%USERPROFILE%\.local\bin\uv.exe"
if not exist "%UV%" powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
for %%B in ("%ProgramFiles%\BraveSoftware\Brave-Browser\Application\brave.exe" "%ProgramFiles(x86)%\BraveSoftware\Brave-Browser\Application\brave.exe" "%LOCALAPPDATA%\BraveSoftware\Brave-Browser\Application\brave.exe" "%ProgramFiles%\Google\Chrome\Application\chrome.exe" "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe") do if not defined BROW_CHROME if exist %%B set "BROW_CHROME=%%~B"
echo Browser: %BROW_CHROME%
set PYTHONUTF8=1
"%UV%" run --no-project --python 3.12 --with-requirements requirements.txt brow.py --mine "%D%\profile" --out "%D%\results"
set "R=%ERRORLEVEL%"
if not defined CI pause
exit /b %R%
