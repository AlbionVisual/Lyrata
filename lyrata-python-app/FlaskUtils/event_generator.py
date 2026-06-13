from flask import current_app
import queue
import time
import json

def generate_queued_events(queue_ref):
    """
    Бесконечно генерирует (при помощи yield) (yield-ит) ивенты, приходящие в
    потокобезопасную очередь `queue_ref`.

    Чтобы не убивать соединение отсутствием сигнала, посылается пустой запрос с ожиданием
    в секунду, когда очередь пустеет.

    Предполагаемые ивенты: `documents_table_update`, `document_update`, `settings_update`,
    `model_status`

    `queue_ref` - ссылка на потоко безопасную очередь, из которой нужно извлекать и рассылать
    ивенты
    """
    while True:
        try:
            event_data = queue_ref.get(timeout=1) # {event: "document1", data: {}}
            if "data" not in event_data: event_data['data'] = {}
            print(f"event:{event_data['event']}\\ndata:{json.dumps(event_data['data'])}\\n\\n")
            # Типы ивентов: documents_table_update, document_update, settings_update, model_status
            yield f"event:{event_data['event']}\ndata:{json.dumps(event_data['data'])}\n\n"
        except queue.Empty:
            yield "data: \n\n" # Пустое сообщение для keep-alive
            time.sleep(1) # Небольшая задержка, чтобы не нагружать CPU в пустом цикле
