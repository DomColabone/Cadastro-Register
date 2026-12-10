@echo off
chcp 65001 >nul
echo Instalando o PyInstaller...
python -m pip install pyinstaller
if errorlevel 1 (
  echo.
  echo Nao consegui instalar. Confira se o Python esta instalado e marcado no PATH.
  pause
  exit /b 1
)
echo.
echo Gerando o executavel...
python -m PyInstaller --onefile --noconsole --name Cadastro Cadastro.py
if errorlevel 1 (
  echo Erro ao gerar o executavel.
  pause
  exit /b 1
)
echo.
echo Pronto! O programa esta em: dist\Cadastro.exe
pause
