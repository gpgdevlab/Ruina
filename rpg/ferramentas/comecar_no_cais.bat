@echo off
rem Comeca com cinco velas ja acesas, direto no Cais. As partidas daqui ficam separadas das suas.
cd /d "%~dp0"
start "" ruina-rpg.exe --velas 5 --povo 5 --partidas partidas_do_cais
