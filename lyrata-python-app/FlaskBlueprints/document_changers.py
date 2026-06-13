from flask import Blueprint, current_app, request, jsonify
from TextToDBParsers import analise_document, read_file
import FlaskUtils as ut
from .ai_controllers import start_ai

document_changers_bp = Blueprint("document_changers", __name__)

@document_changers_bp.route('/api/database/add_document', methods=['POST'])
def add_document():
    """
    Добавляет новый документ, используя `path` тела запроса. Сразу после посылается ивент
    `document_table_update`.
    """
    db = ut.get_db()
    if not request.is_json:
        return jsonify({"status": "error", "message": "Запрос должен быть в формате JSON"}), 400
    received_data = request.get_json()
    try:
        read_file(received_data['path'], db)
        current_app.config['event_queue'].put({"event": "documents_table_update"})
        return jsonify({"status": "success"}), 200
    except Exception:
        return jsonify({"status": "error", "message": "Что-то пошло не так"}), 400

@document_changers_bp.route('/api/database/remove_document/<int:document_id>', methods=['DELETE'])
def remove_document(document_id):
    """
    Убирает документ из базы данных по указанному идентификатору. Посылает ивент обновления
    списка документов.
    """
    try:
        db = ut.get_db()
        db.delete_document(document_id)
        current_app.config['event_queue'].put({"event": "documents_table_update"})
        return jsonify({"status":"success"}), 200
    except:
        return jsonify({"status":"error", "message": "sth went wrong"}), 400

@document_changers_bp.route('/api/database/document/<int:document_id>/progress', methods=['PUT'])
def update_documents_progress(document_id):
    """
    Обновляет прогресс чтения документа по указанному идентификатору. Прогресс берётся из
    поля `progress` тела запроса. Посылает ивент обновления списка документов.
    """
    data = request.json
    if not data:
        return jsonify({"error": "Request body is empty"}), 400
    db = ut.get_db()
    db.update_document(document_id,reading_progress=data['progress'])
    current_app.config['event_queue'].put({"event": "documents_table_update"})
    return jsonify({"status": "success"}), 200

@document_changers_bp.route('/api/database/document/<int:document_id>/analise', methods=['POST'])
def api_analise_document(document_id):
    """
    Загружает текущую нейронную сеть (если ещё не загружена) и запускает анализ. Во время
    работы блогирует `model_lock`. Посылает ивент обновления какого-то анализируемого
    документа.
    """
    try:
        start_ai()
        with current_app.config['model_lock']:
            db = ut.get_db()
            set_copy = None
            with current_app.config['settings_lock']:
                set_copy = {**current_app.config['settings']}
            analise_document(db, document_id, current_app.config['model'], smooth_type=set_copy["current_smooth_type"], result_getter_type=set_copy["current_result_getter_type"], ) # dividion_type, smooth_type, result_getter_type, model_name
            current_app.config['event_queue'].put({"event": "document_update", "data": {"document_id": document_id}})
        return jsonify({"status":"success"}), 200
    except RuntimeError as e:
        return jsonify({"status":"error", "message": "sth went wrong"}), 500
    except:
        return jsonify({"status":"error", "message": "You most likely provide wrong document id"}), 400
    