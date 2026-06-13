import os
import json
from flask import current_app

def save_settings_json():
    """
    Сохраняет настройки в файла в формате json (по пути сохранённом в
    `current_app.config['settings_path']`) из контекста flask-приложения
    (`current_app.config['settings']`).
    """
    try:
        os.makedirs(os.path.dirname(current_app.config['settings_path']), exist_ok=True)
        with open(current_app.config['settings_path'], 'w', encoding='utf-8') as f:
            json.dump(current_app.config['settings'], f, indent=4, ensure_ascii=False)
        print(f"Настройки успешно сохранены в {current_app.config['settings_path']}")
    except IOError as e:
        print(f"Ошибка при сохранении настроек в {current_app.config['settings_path']} {e}")

def load_settings_json():
    """
    Загружает словарь из json-файла (по пути сохранённом в `current_app.config['settings_path']`) в
    контекст flask-приложения (`current_app.config['settings']`).
    """
    try:
        with open(current_app.config['settings_path'], 'r', encoding='utf-8') as f:
            current_app.config['settings'] = {**current_app.config['settings'], **json.load(f)}
    except json.JSONDecodeError as e:
        print("json decoder error")
    except IOError as e:
        print("writing error")