@echo off
rem Comeca com duas velas ja acesas, direto nas Salinas. As partidas daqui ficam separadas das suas.
cd /d "%~dp0"
start "" ruina-rpg.exe --velas 2 --povo 2 --partidas partidas_das_salinas
