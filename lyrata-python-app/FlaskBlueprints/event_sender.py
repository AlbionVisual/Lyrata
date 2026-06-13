from flask import Blueprint, Response, current_app
import FlaskUtils as ut

event_sender_bp = Blueprint('event_sender', __name__)

@event_sender_bp.route('/api/database/update_caller')
def live_updates_stream():
    """
    Функция для регистрации SSE соединения. Запускает функцию
    `FlaskUtils.generate_queued_events`, создающую обратную связь из очереди. Очередь же
    собирает статус всего приложения, а подаётся в функцию-генератор из
    `current_app.config['event_queue']`.    
    """
    queue_ref = current_app.config['event_queue']
    return Response(ut.generate_queued_events(queue_ref), mimetype='text/event-stream',
                    headers={
                        'Cache-Control': 'no-cache',
                        'Connection': 'keep-alive'
                    })