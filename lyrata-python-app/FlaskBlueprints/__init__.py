from AiTextProcessing import TextAnaliser
from huggingface_hub import constants
from flask_cors import CORS
import FlaskUtils as ut
from flask import Flask
import threading
import argparse
import queue
import os

from .document_changers import document_changers_bp
from .document_getters import document_getters_bp
from .ai_controllers import ai_controllers_bp
from .event_sender import event_sender_bp
from .settings import settings_bp

def create_app ():
    app = Flask(__name__)
    CORS(app)

    # --- Настройки по умолчанию ---
    app.config["settings"] = {
            "current_division_type": "tokened", # sentence | paragraph | tokened
            "current_result_getter_type": "weighted", # weighted | average
            "current_smooth_type": "distanced", # direct | distanced
            "current_model_name": "cointegrated/rubert-tiny2-cedr-emotion-detection"
        }
    app.config["port"] = 5000
    app.config["settings_path"] = './settings.json'
    app.config["db_path"] = './data.db'
    app.config["hf_cache_path"] = './'
    # ------------------------------
    
    # --- Работа с аргументами командной строки ---
    parser = argparse.ArgumentParser(description='Lyrata Python Backend Server.')
    parser.add_argument('--port', type=int,
        help=f'Port number for the Flask server (default: {app.config["port"]})')
    
    parser.add_argument('--settings-path', type=str,
        help='Absolute path to the settings file.')
    
    parser.add_argument('--db-path', type=str,
        help='Absolute path to the database or data storage directory.')

    parser.add_argument('--hf-cache-path', type=str,
        help='Absolute path to the Hugging Face model\'s cache directory.')
    
    args = parser.parse_args()

    if args.hf_cache_path:
        os.environ[constants.HF_HUB_CACHE] = args.hf_cache_path
    # ---------------------------------------------

    # --- Обновление (если пришли) данных в конфигурацию flask-приложения из командной строки ---
    if args.port is not None:
        app.config['port'] = args.port
    if args.settings_path is not None:
        app.config['settings_path'] = args.settings_path
    if args.db_path is not None:
        app.config['db_path'] = args.db_path
    # -------------------------------------------------------------------------------------------

    # --- Создание тяжёлых объектов в конфигурации flask-приложения ---
    app.config['event_queue'] = queue.Queue()
    app.config['settings_lock'] =  threading.Lock()
    app.config['model_lock'] = threading.Lock()
    app.config['model'] = TextAnaliser()
    # -----------------------------------------------------------------

    # --- Наладка блупринтов ---
    app.teardown_request(ut.close_connection)
    app.register_blueprint(event_sender_bp)
    app.register_blueprint(document_getters_bp)
    app.register_blueprint(document_changers_bp)
    app.register_blueprint(ai_controllers_bp)
    app.register_blueprint(settings_bp)
    # --------------------------

    return app