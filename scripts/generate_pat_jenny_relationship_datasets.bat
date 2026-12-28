@echo off
setlocal

REM Generate Pat and Jenny's exact-time Natal charts, compact Synastry views, and midpoint Composite.
REM Usage: scripts\generate_pat_jenny_relationship_datasets.bat [EPHEMERIS_DATA_DIR] [OUTPUT_DIR]
REM Swiss .se1 files covering 1978 are required. Jenny's supplied 00:01 local time is used unchanged.

set "REPO_ROOT=%~dp0.."
for %%I in ("%REPO_ROOT%") do set "REPO_ROOT=%%~fI"
set "EPHE_PATH=%~1"
if not defined EPHE_PATH set "EPHE_PATH=%AGF_EPHE_PATH%"
if not defined EPHE_PATH set "EPHE_PATH=C:\dev\swisseph"
for %%I in ("%EPHE_PATH%") do set "EPHE_PATH=%%~fI"
set "OUT_DIR=%~2"
if not defined OUT_DIR set "OUT_DIR=%REPO_ROOT%\outputs\pat_jenny_synastry"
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
echo Writing Pat and Jenny datasets to "%OUT_DIR%"

echo [1/4] Pat Natal (Swiss Ephemeris, Placidus)
python -m astrology_graph_foundry.cli natal --provider live --name "Patrick (Pat)" --birth-local 1978-09-19T18:30:00 --birth-timezone America/Chicago --birth-lat 30.4194872 --birth-lon -89.0690220 --birth-location-label "Gulfport, Mississippi, USA (U.S. Census Bureau 2026 TIGERweb internal point)" --source-chart-id pat:chart:natal --ephe-path "%EPHE_PATH%" --ephemeris-mode swiss --house-system P --no-optional-points --out "%OUT_DIR%\pat_natal_dataset.json" --out-analysis "%OUT_DIR%\pat_natal_dataset.analysis.json"
if errorlevel 1 goto :failed

echo [2/4] Jenny Natal (supplied 00:01 time, Swiss Ephemeris, Placidus)
python -m astrology_graph_foundry.cli natal --provider live --name "Jennifer (Jenny)" --birth-local 1978-03-11T00:01:00 --birth-timezone America/Chicago --birth-lat 29.9962773 --birth-lon -90.1775021 --birth-location-label "Metairie, Louisiana, USA (U.S. Census Bureau 2026 TIGERweb internal point)" --source-chart-id jenny:chart:natal --ephe-path "%EPHE_PATH%" --ephemeris-mode swiss --house-system P --no-optional-points --out "%OUT_DIR%\jenny_natal_dataset.json" --out-analysis "%OUT_DIR%\jenny_natal_dataset.analysis.json"
if errorlevel 1 goto :failed

echo [3/4] Pat-Jenny Synastry (compact analysis and streaming views)
python -m astrology_graph_foundry.cli synastry --person-a-natal-dataset "%OUT_DIR%\pat_natal_dataset.json" --person-b-natal-dataset "%OUT_DIR%\jenny_natal_dataset.json" --out-analysis "%OUT_DIR%\pat_jenny_synastry.analysis.json" --out-streaming-index "%OUT_DIR%\pat_jenny_synastry.streaming_index.json"
if errorlevel 1 goto :failed

echo [4/4] Pat-Jenny midpoint Composite
python -m astrology_graph_foundry.cli composite --person-a-natal-dataset "%OUT_DIR%\pat_natal_dataset.json" --person-b-natal-dataset "%OUT_DIR%\jenny_natal_dataset.json" --house-system P --out "%OUT_DIR%\pat_jenny_composite_dataset.json"
if errorlevel 1 goto :failed

popd
echo Complete. Generated files are in "%OUT_DIR%".
exit /b 0

:failed
set "RESULT=%ERRORLEVEL%"
popd
echo ERROR: AGF stopped with exit code %RESULT%. Earlier datasets, if any, remain in "%OUT_DIR%".
exit /b %RESULT%
