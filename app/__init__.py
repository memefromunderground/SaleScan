from flask import Flask
from .database import DatabaseConnection, DatabaseOperations
from app.utils import random_key
db = DatabaseOperations()
key = random_key.random_key()

def create_app():
    app = Flask(__name__)
    app.secret_key = key
    db_connection = DatabaseConnection()
    db_connection.init_db()
    app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB max file size
    app.config['UPLOAD_EXTENSIONS'] = ['.jpg', '.jpeg', '.png', '.gif', '.bmp']
    
    from .routes import main_bp
    app.register_blueprint(main_bp)
    
    return app
