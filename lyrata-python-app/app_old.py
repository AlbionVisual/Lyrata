from TextToDBParsers import analise_document, read_file
from flask import Flask, Response, request, jsonify, g
from AiTextProcessing import TextAnaliser, MODELS
from huggingface_hub import constants
from DataBaseAPI import db_api
from flask_cors import CORS
import threading
import argparse
import atexit
import queue
import time
import json
import os

# ---------- 0. Помощники ----------

event_queue = queue.Queue()

default_settings = {
    "current_division_type": "tokened", # sentence | paragraph | tokened
    "current_result_getter_type": "weighted", # weighted | average
    "current_smooth_type": "distanced", # direct | distanced
    "current_model_name": "cointegrated/rubert-tiny2-cedr-emotion-detection"
}
settings = default_settings.copy()
settings_lock = threading.Lock()
model_lock = threading.Lock()
model = TextAnaliser()

app = Flask(__name__)
CORS(app) # Инициализируем CORS для всего приложения. По умолчанию разрешает все источники.

# --- Настройки по умолчанию ---
DEFAULT_PORT = 5000
# Используем относительные пути для настроек, если они не заданы
# В production (после PyInstaller) os.getcwd() будет указывать на временную папку, 
# но для Electron нам нужны пути, которые мы передадим.
DEFAULT_SETTINGS_PATH = 'settings.json'
DEFAULT_DB_PATH = 'data.db'
# -----------------------------
app_config = {}

def get_db():
    global app_config
    if 'db' not in g:
        g.db = db_api(app_config['db_path'])
    return g.db

@app.teardown_request
def close_connection(exception):
    g.pop('db', None)
 
def save_settings_json():
    global app_config
    print(settings)
    try:
        with settings_lock:
            os.makedirs(os.path.dirname(app_config['settings_path']), exist_ok=True)
            with open(app_config['settings_path'], 'w', encoding='utf-8') as f:
                json.dump(settings, f, indent=4, ensure_ascii=False)
            print(f"Настройки успешно сохранены в {app_config['settings_path']}")
    except IOError as e:
        print(f"Ошибка при сохранении настроек в {app_config['settings_path']}: {e}")

def load_settings_json():
    global settings
    global app_config
    with settings_lock:
        try:
            with open(app_config['settings_path'], 'r', encoding='utf-8') as f:
                settings = {**settings, **json.load(f)}
        except json.JSONDecodeError as e:
            print("json decoder error")
        except IOError as e:
            print("writing error")


def generate_queued_events():
    while True:
        try:
            event_data = event_queue.get(timeout=1) # {event: "document1", data: {}}
            if "data" not in event_data: event_data['data'] = {}
            print(f"event:{event_data['event']}\\ndata:{json.dumps(event_data['data'])}\\n\\n")
            # Типы ивентов: documents_table_update, document_update, settings_update, model_status
            yield f"event:{event_data['event']}\ndata:{json.dumps(event_data['data'])}\n\n"
        except queue.Empty:
            yield "data: \n\n" # Пустое сообщение для keep-alive
            time.sleep(1) # Небольшая задержка, чтобы не нагружать CPU в пустом цикле

# ---------- 1. Ивент-разсылатель ---------- 

@app.route('/api/database/update_caller')
def live_updates_stream():
    return Response(generate_queued_events(), mimetype='text/event-stream',
                    headers={
                        'Cache-Control': 'no-cache',
                        'Connection': 'keep-alive'
                    })

# ---------- 2. Списки документов ----------

@app.route('/api/database/document_list', defaults={'amount': 0})
@app.route('/api/database/document_list/<int:amount>', methods=['GET'])
def get_document_list(amount):
    """
    Берёт из базы данных n-ное количество первых документов

    `amount` - количество документов

    Returns:
            JSON-строку вида [[<id>, <name>, <author>, <created_at>, <updated_at>, <reading_progress>],...]
    """
    db = get_db()
    docs = db.get_documents(amount)
    data = {
        "items": docs
    }
    return jsonify(data) # jsonify автоматически устанавливает Content-Type: application/json

# ---------- 3. Информация о документе ----------

@app.route('/api/database/document_info/<int:id>', methods=['GET'])
def get_document_info(id):
    db = get_db()
    if id is not None and type(id) == int:
        doc = db.get_documents(id=id)
        data = {"items":doc}
        if doc:
            return jsonify(data)
    return jsonify({"error": f"Документ с ID {id} не найден."}), 404

# ---------- 4. Содержимое документа ----------

@app.route('/api/database/document/<int:document_id>', defaults={'amount': 0, 'offset': 0})
@app.route('/api/database/document/<int:document_id>/<int:offset>', defaults={'amount': 0})
@app.route('/api/database/document/<int:document_id>/<int:offset>/<int:amount>', methods=['GET'])
def get_document(document_id, offset, amount):
    if amount == 0: amount = None
    db = get_db()
    blocks = db.get_sorted_document(document_id, offset, amount)
    if blocks:
        return jsonify(blocks), 200
    else:
        return jsonify({"error": f"Документ с ID {document_id} не найден."}), 404
    
# ---------- 5. Изменить список документов ----------

@app.route('/api/database/add_document', methods=['POST'])
def add_document():
    db = get_db()
    if not request.is_json:
        return jsonify({"status": "error", "message": "Запрос должен быть в формате JSON"}), 400
    received_data = request.get_json()
    try:
        read_file(received_data['path'], db)
        event_queue.put({"event": "documents_table_update"})
        return jsonify({"status": "success"}), 200
    except Exception:
        return jsonify({"status": "error", "message": "Что-то пошло не так"}), 400

@app.route('/api/database/remove_document/<int:document_id>', methods=['DELETE'])
def remove_document(document_id):
    try:
        db = get_db()
        db.delete_document(document_id)
        event_queue.put({"event": "documents_table_update"})
        return jsonify({"status":"success"}), 200
    except:
        return jsonify({"status":"error", "message": "sth went wrong"}), 400

# ---------- 6. Изменить строки таблицы documents ----------

@app.route('/api/database/document/<int:document_id>/progress', methods=['PUT'])
def update_documents_progress(document_id):
    data = request.json
    if not data:
        return jsonify({"error": "Request body is empty"}), 400
    db = get_db()
    db.update_document(document_id,reading_progress=data['progress'])
    event_queue.put({"event": "documents_table_update"})
    return jsonify({"status": "success"}), 200

# ---------- 7. Обновление документов ----------

@app.route('/api/database/document/<int:document_id>/analise', methods=['POST'])
def api_analise_document(document_id):
    try:
        start_ai()
        with model_lock:
            db = get_db() 
            set_copy = None
            with settings_lock:
                set_copy = {**settings}
            analise_document(db, document_id, model, smooth_type=set_copy["current_smooth_type"], result_getter_type=set_copy["current_result_getter_type"], ) # dividion_type, smooth_type, result_getter_type, model_name
            event_queue.put({"event": "document_update", "data": {"document_id": document_id}})
        return jsonify({"status":"success"}), 200
    except RuntimeError as e:
        return jsonify({"status":"error", "message": "sth went wrong"}), 500
    except:
        return jsonify({"status":"error", "message": "You most likely provide wrong document id"}), 400
    
# ---------- 8. Изменение настроек ----------

@app.route('/api/settings', methods=['PUT'])
def change_settings():
    global settings
    data = request.json
    if not data:
        return jsonify({"error": "Request body is empty"}), 400
    with settings_lock:
        for el in data.keys():
            if data[el] != None and data[el] != "":
                settings[el] = data[el]
        print(settings)
    event_queue.put({"event": "settings_update"})
    return jsonify({"status": "success"}), 200

@app.route('/api/settings', methods=['GET'])
def get_settings():
    return jsonify(settings), 200

# ---------- 9. Контроль над нейронкой ----------

@app.route('/api/ai/start', methods=['POST'])
def start_ai():
    with model_lock:
        with settings_lock:
            if model.model_name != settings["current_model_name"]:
                model.model_name = settings["current_model_name"]
            if model.division_type != settings["current_division_type"]:
                model.division_type = settings["current_division_type"]
        event_queue.put({"event": "model_status", "data": {"status": "loading"}})
        model.load()
        event_queue.put({"event": "model_status", "data": {"status": "loaded"}})
    return jsonify({"status":"success"}), 200


@app.route('/api/ai/stop', methods=['POST'])
def stop_ai():
    with model_lock:
        model.unload()
        event_queue.put({"event": "model_status", "data": {"status": "unloaded"}})
    return jsonify({"status":"success"}), 200

if __name__ == '__main__':
    
    parser = argparse.ArgumentParser(description='Lyrata Python Backend Server.')
    
    # 1. Порт
    parser.add_argument('--port', type=int, default=DEFAULT_PORT,
                        help=f'Port number for the Flask server (default: {DEFAULT_PORT})')
    
    # 2. Путь сохранения настроек
    parser.add_argument('--settings-path', type=str, default=DEFAULT_SETTINGS_PATH,
                        help='Absolute path to the settings file.')
    
    parser.add_argument('--db-path', type=str, default=DEFAULT_DB_PATH,
                        help='Absolute path to the database or data storage directory.')

    parser.add_argument('--hf-cache-path', type=str, default=None,
                        help='Absolute path to the Hugging Face model cache directory.')
    
    args = parser.parse_args()
    
    # Сохраняем аргументы в глобальной конфигурации
    app_config['port'] = args.port
    app_config['settings_path'] = args.settings_path
    app_config['db_path'] = args.db_path
    # if args['db_path'] == DEFAULT_DB_PATH:
    #     i = -1
    #     while len(app_config['settings_path']) > -i - 1 and app_config['settings_path'][i] not in "/\\": i -= 1
    #     app_config['db_path'] = app_config['settings_path'][:i + 1] + DEFAULT_DB_PATH

    if args.hf_cache_path:
        os.environ[constants.HF_HUB_CACHE] = args.hf_cache_path
        # print(f"Hugging Face cache set to: {args.hf_cache_path}")
        
    load_settings_json()
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        atexit.register(save_settings_json)

    # Запуск Flask
    # host='127.0.0.1' гарантирует, что сервер доступен только локально
    app.run(host='127.0.0.1', port=args.port, debug=True)