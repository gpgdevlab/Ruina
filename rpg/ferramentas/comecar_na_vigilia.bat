@echo off
rem Comeca com tres velas ja acesas, direto na Vigilia. As partidas daqui ficam separadas das suas.
cd /d "%~dp0"
start "" ruina-rpg.exe --velas 3 --povo 3 --partidas partidas_da_vigilia
