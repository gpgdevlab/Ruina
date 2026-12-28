@echo off
rem Comeca com quatro velas ja acesas, direto no Vao. As partidas daqui ficam separadas das suas.
cd /d "%~dp0"
start "" ruina-rpg.exe --velas 4 --povo 4 --partidas partidas_do_vao
