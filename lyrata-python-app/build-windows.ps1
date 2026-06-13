# Убедитесь, что вы находитесь в папке lyrata-python-app
Set-Location $PSScriptRoot

Write-Host "--- Начинаем сборку Python бэкенда для Windows (PyInstaller: onedir) ---"

# 1. Очистка предыдущей сборки
Remove-Item -Recurse -Force .\build\windows -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Path .\build\windows

# 2. Запуск PyInstaller
# Обратите внимание на синтаксис путей в Windows и использование .exe

pyinstaller `
    --name backend_program `
    --onedir `
    --distpath .\build\windows `
    --clean `
    --add-data "AiTextProcessing;AiTextProcessing" `
    --add-data "DataBaseAPI;DataBaseAPI" `
    --add-data "TextToDBParsers;TextToDBParsers" `
    --add-data "AiMusicProcessing;AiMusicProcessing" `
    app.py

if ($LASTEXITCODE -eq 0) {
    Write-Host "--- Сборка Windows успешно завершена в build\windows\backend_program ---"
} else {
    Write-Host "!!! ОШИБКА СБОРКИ WINDOWS !!!"
}