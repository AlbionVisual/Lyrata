from flask import current_app, jsonify, Blueprint

ai_controllers_bp = Blueprint("ai_controllers", __name__)

@ai_controllers_bp.route('/api/ai/start', methods=['POST'])
def start_ai():
    """
    Запускает нейронку с обновлёнными настройками. Использует поля `model`, `model_lock`,
    `settings_lock`, `event_queue` и `settings` из объекта `current_app.config` для работы.

    Во время запуска блокируется `model_lock`.
    """
    with current_app.config['model_lock']:
        with current_app.config['settings_lock']:
            if current_app.config['model'].model_name != current_app.config['settings']["current_model_name"]:
                current_app.config['model'].model_name = current_app.config['settings']["current_model_name"]
            if current_app.config['model'].division_type != current_app.config['settings']["current_division_type"]:
                current_app.config['model'].division_type = current_app.config['settings']["current_division_type"]
        current_app.config['event_queue'].put({"event": "model_status", "data": {"status": "loading"}})
        current_app.config['model'].load()
        current_app.config['event_queue'].put({"event": "model_status", "data": {"status": "loaded"}})
    return jsonify({"status":"success"}), 200


@ai_controllers_bp.route('/api/ai/stop', methods=['POST'])
def stop_ai():
    """
    Освобождает модель от единственной зависимости, дедая её уязвимой для сборщика мусора.
    Так происходит процесс остановки модели. Блокирует `model_lock` на время остановки.
    """
    with current_app.config['model_lock']:
        current_app.config['model'].unload()
        current_app.config['event_queue'].put({"event": "model_status", "data": {"status": "unloaded"}})
    return jsonify({"status":"success"}), 200