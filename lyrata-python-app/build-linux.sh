#!/bin/bash

# Убедитесь, что вы находитесь в папке lyrata-python-app
cd "$(dirname "$0")"

echo "--- Начинаем сборку Python бэкенда для Linux (PyInstaller: onedir) ---"

# 1. Очистка предыдущей сборки
rm -rf build/linux
mkdir -p build/linux

# 2. Запуск PyInstaller
# --name backend_program: Имя выходной папки и исполняемого файла внутри нее
# --onedir: Создать папку с исполняемым файлом и всеми зависимостями
# --hidden-import: Часто требуется для сложных пакетов, таких как Spacy или Torch
# --collect-all: Собирает все необходимые файлы (например, data files для Spacy)

pyinstaller \
    --name backend_program \
    --onedir \
    --distpath build/linux \
    --clean \
    --add-data "AiTextProcessing:AiTextProcessing" \
    --add-data "DataBaseAPI:DataBaseAPI" \
    --add-data "TextToDBParsers:TextToDBParsers" \
    --add-data "AiMusicProcessing:AiMusicProcessing" \
    app.py

if [ $? -eq 0 ]; then
    echo "--- Сборка Linux успешно завершена в build/linux/backend_program ---"
else
    echo "!!! ОШИБКА СБОРКИ LINUX !!!"
fi