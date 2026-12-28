@echo off
rem Comeca com a primeira vela ja acesa, direto no Viveiro. As partidas daqui ficam separadas das suas.
cd /d "%~dp0"
start "" ruina-rpg.exe --velas 1 --direto --partidas partidas_do_viveiro
