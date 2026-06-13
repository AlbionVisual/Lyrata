from flask import g, current_app
from DataBaseAPI import db_api

def get_db():
    """
    Получает или создаёт (если в данном потоке ещё нету) соединение с базой данных по пути,
    сохранённом в `current_app.config['dbpath']`.
    """
    if 'db' not in g:
        g.db = db_api(current_app.config['db_path'])
    return g.db

def close_connection(exception):
    """
    Закрывает соединение с базой данных после запроса, если оно было создано.
    """
    if 'db' in g:
        g.pop('db', None)