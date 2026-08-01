@echo off
chcp 65001 >nul 2>&1
title AgroCam IA — Démarrage
color 0A

echo.
echo  ╔══════════════════════════════════════════════════════╗
echo  ║   🌿  AgroCam IA  —  Agriculture Intelligente       ║
echo  ║        Cameroun  ·  v8.0.0                          ║
echo  ╚══════════════════════════════════════════════════════╝
echo.

cd /d "%~dp0"

:: ── Vérifier Python ──────────────────────────────────────────────────────────
python --version >nul 2>&1
if errorlevel 1 (
    echo  [ERREUR] Python introuvable.
    echo  Téléchargez Python 3.10+ sur https://python.org
    echo  Cochez "Add Python to PATH" lors de l'installation.
    echo.
    pause & exit /b 1
)
for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PYVER=%%v
echo  [OK] Python %PYVER%

:: ── Vérifier/Installer les dépendances ───────────────────────────────────────
echo  [..] Vérification des dépendances (pip)...
pip install -r requirements_api.txt -q --disable-pip-version-check 2>nul
if errorlevel 1 (
    echo  [!]  Certaines dépendances manquent — tentative forcée...
    pip install flask flask-cors PyJWT flask-sqlalchemy PyQt5 requests python-dotenv Pillow -q
)
echo  [OK] Dépendances prêtes

:: ── Démarrer le backend Flask en arrière-plan ─────────────────────────────────
echo  [..] Démarrage du backend API (port 5000)...
netstat -ano 2>nul | findstr ":5000 " >nul 2>&1
if not errorlevel 1 (
    echo  [OK] Backend déjà actif sur le port 5000
) else (
    start "AgroCam Backend" /min /b python api.py
    echo  [OK] Backend démarré
    timeout /t 2 /nobreak >nul
)

:: ── Lancer l'interface graphique ─────────────────────────────────────────────
echo  [..] Lancement de l'interface AgroCam IA...
echo.
python launch.py
if errorlevel 1 (
    echo.
    echo  ══════════════════════════════════════════════════════
    echo  [ERREUR] L'application s'est fermée avec une erreur.
    echo  ══════════════════════════════════════════════════════
    echo.
    echo  Solutions :   pip install PyQt5 requests python-dotenv
    echo  Support   :   babgaiv95@gmail.com
    echo.
    pause
)
