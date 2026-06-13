from flask import request, jsonify, current_app, Blueprint

settings_bp = Blueprint("settings", __name__)

@settings_bp.route('/api/settings', methods=['PUT'])
def change_settings():
    """
    Изменяет настройки. Настройки извлекаются из тела запроса: все поля запишутся как
    отдельные настройки, а позже (или при закрытии) будут сохранены. Блокирует
    `settings_lock` во время изменения. Создаёт ивент обновления настроек.
    """
    data = request.json
    if not data:
        return jsonify({"error": "Request body is empty"}), 400
    with current_app.config['settings_lock']:
        for el in data.keys():
            if data[el] != None and data[el] != "":
                current_app.config['settings'][el] = data[el]
        print(current_app.config['settings'])
    current_app.config['event_queue'].put({"event": "settings_update"})
    return jsonify({"status": "success"}), 200

@settings_bp.route('/api/settings', methods=['GET'])
def get_settings():
    """
    Простой геттер, возвращающий текущие сохранённые настройки.
    """
    return jsonify(current_app.config['settings']), 200