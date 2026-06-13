from flask import Blueprint, jsonify
import FlaskUtils as ut

document_getters_bp = Blueprint('document_getters', __name__)

@document_getters_bp.route('/api/database/document_list', defaults={'amount': 0})
@document_getters_bp.route('/api/database/document_list/<int:amount>', methods=['GET'])
def get_document_list(amount):
    """
    Берёт из базы данных n-ное количество первых документов

    `amount` - количество документов

    Returns:
            JSON-строку вида [[<id>, <name>, <author>, <created_at>, <updated_at>, <reading_progress>],...]
    """
    db = ut.get_db()
    docs = db.get_documents(amount)
    data = {
        "items": docs
    }
    return jsonify(data)

@document_getters_bp.route('/api/database/document_info/<int:id>', methods=['GET'])
def get_document_info(id):
    """
    Получает информацию о документе с указанным id

    `id` - идентификатор искомого документа

    Returns:
            JSON-строку вида {"items": db_doc_desc}
    """
    db = ut.get_db()
    if id is not None and type(id) == int:
        doc = db.get_documents(id=id)
        data = {"items":doc}
        if doc:
            return jsonify(data)
    return jsonify({"error": f"Документ с ID {id} не найден."}), 404

@document_getters_bp.route('/api/database/document/<int:document_id>', defaults={'amount': 0, 'offset': 0})
@document_getters_bp.route('/api/database/document/<int:document_id>/<int:offset>', defaults={'amount': 0})
@document_getters_bp.route('/api/database/document/<int:document_id>/<int:offset>/<int:amount>', methods=['GET'])
def get_document(document_id, offset, amount):
    """
    Получает документ с указанным `id`, обрезая html структуру по `amount` базовым
    элементам с `offset`-смещением от начала.

    `id` - идентификатор документа

    `offset` - смещение от начала (целое число - количество элементов, которые нужно
    пропустить)

    `amount` - количество базовых элементов для возврата (0 = все эелементы)

    Returns:
            JSON-строку, которая содержит массив базовых элементов, являющийся ответом на
            запрос. Содержит ровно `amount` (или все) элементов.
    """
    if amount == 0: amount = None
    db = ut.get_db()
    blocks = db.get_sorted_document(document_id, offset, amount)
    if blocks:
        return jsonify(blocks), 200
    else:
        return jsonify({"error": f"Документ с ID {document_id} не найден."}), 404