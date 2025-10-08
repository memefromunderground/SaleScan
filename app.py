from app import create_app, db
from app.database import DatabaseConnection
import os
import os
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'
app = create_app()

if __name__ == '__main__':
    # Initialize database
    db_conn = DatabaseConnection()
    db_conn.init_db()
    # Run on local network with HTTPS
    base_dir = os.path.dirname(os.path.abspath(__file__))
    cert_path = os.path.join(base_dir, 'certificates', '10.174.174.214+3.pem')
    key_path = os.path.join(base_dir, 'certificates', '10.174.174.214+3-key.pem')
    app.run(
        host='0.0.0.0',
        port=80,
        debug=True,
        ssl_context=(cert_path, key_path)
    )

