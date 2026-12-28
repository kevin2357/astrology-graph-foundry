@echo off
setlocal

REM Generate Kevin's Natal, a single-day Transit, and a date-range Transit period.
REM Usage: scripts\generate_kevin_datasets.bat [EPHEMERIS_DATA_DIR] [OUTPUT_DIR]
REM Swiss .se1 files covering the requested dates are required; outputs use compact Transit views.

set "REPO_ROOT=%~dp0.."
for %%I in ("%REPO_ROOT%") do set "REPO_ROOT=%%~fI"
set "EPHE_PATH=%~1"
if not defined EPHE_PATH set "EPHE_PATH=%AGF_EPHE_PATH%"
if not defined EPHE_PATH set "EPHE_PATH=C:\dev\swisseph"
for %%I in ("%EPHE_PATH%") do set "EPHE_PATH=%%~fI"
set "OUT_DIR=%~2"
if not defined OUT_DIR set "OUT_DIR=%REPO_ROOT%\outputs\kevin_datasets"
for %%I in ("%OUT_DIR%") do set "OUT_DIR=%%~fI"

if not exist "%EPHE_PATH%\" (
  echo ERROR: Ephemeris directory not found: "%EPHE_PATH%"
  echo Pass it as the first argument or set AGF_EPHE_PATH.
  exit /b 2
)
dir /b "%EPHE_PATH%\*.se1" >nul 2>&1
if errorlevel 1 (
  echo ERROR: No Swiss Ephemeris .se1 files found directly in "%EPHE_PATH%".
  echo Exact Swiss mode is required; Moshier fallback will not be used.
  exit /b 2
)

if not exist "%OUT_DIR%\" mkdir "%OUT_DIR%"
if errorlevel 1 exit /b 2

pushd "%REPO_ROOT%" || exit /b 2
echo Writing Kevin datasets to "%OUT_DIR%"

echo [1/3] Kevin Natal (Swiss Ephemeris, Placidus)
python -m astrology_graph_foundry.cli natal --provider live --name "Kevin Tankersley" --birth-local 1981-10-10T16:15:00 --birth-timezone America/Denver --birth-lat 39.7392 --birth-lon -104.9903 --birth-location-label "Denver, Colorado" --source-chart-id kevin:chart:natal --ephe-path "%EPHE_PATH%" --ephemeris-mode swiss --house-system P --no-optional-points --out "%OUT_DIR%\kevin_natal_dataset.json" --out-analysis "%OUT_DIR%\kevin_natal_dataset.analysis.json"
if errorlevel 1 goto :failed

echo [2/3] Kevin Transit snapshot for 2026-12-01
python -m astrology_graph_foundry.cli transit --provider live --target-dataset "%OUT_DIR%\kevin_natal_dataset.json" --date 2026-12-01 --timezone America/Denver --snapshot-time 12:00 --ephe-path "%EPHE_PATH%" --ephemeris-mode swiss --no-optional-points --out "%OUT_DIR%\kevin_2026-12-01_transit.json"
if errorlevel 1 goto :failed

echo [3/3] Kevin Transit period, 2026-12-01 through 2027-06-30
python -m astrology_graph_foundry.cli transit --provider live --target-dataset "%OUT_DIR%\kevin_natal_dataset.json" --start 2026-12-01 --end 2027-06-30 --timezone America/Denver --snapshot-time 12:00 --ephe-path "%EPHE_PATH%" --ephemeris-mode swiss --no-optional-points --out "%OUT_DIR%\kevin_2026-12-01_to_2027-06-30_transit_period.json"
if errorlevel 1 goto :failed

echo [4/5] Kevin Transit period full, 2026-12-01 through 2027-06-30
python -m astrology_graph_foundry.cli transit --provider live --target-dataset "%OUT_DIR%\kevin_natal_dataset.json" --start 2026-12-01 --end 2027-06-30 --timezone America/Denver --snapshot-time 12:00 --ephe-path "%EPHE_PATH%" --ephemeris-mode swiss --no-optional-points --out-full "%OUT_DIR%\kevin_2026-12-01_to_2027-06-30_transit_period.full.json"
if errorlevel 1 goto :failed

echo [4/5] Kevin temoporal source, 2026-12-01 through 2027-06-30
python -m astrology_graph_foundry.cli export-temporal-projection-source --source-dataset "%OUT_DIR%\kevin_2026-12-01_to_2027-06-30_transit_period.full.json" --out "%OUT_DIR%\kevin_transit.temporal_projection_source.json"
if errorlevel 1 goto :failed

popd
echo Complete. Generated files are in "%OUT_DIR%".
exit /b 0

:failed
set "RESULT=%ERRORLEVEL%"
popd
echo ERROR: AGF stopped with exit code %RESULT%. Earlier datasets, if any, remain in "%OUT_DIR%".
exit /b %RESULT%
