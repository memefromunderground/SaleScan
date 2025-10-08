import os
import json
import base64
def config_loader():
    """
    -> Reads configuration from config.json and starts the MySQL server.
    -> raises FileNotFoundError, PermissionError, IOError: If config.json is not found or cannot be read.
    """
    try:
        # Try to open config.json with absolute path if relative path fails
        try:
            with open('config.json') as f:
                config = json.load(f)
        except FileNotFoundError:
            current_dir = os.path.dirname(os.path.abspath(__file__))
            config_path = os.path.join(os.path.dirname(current_dir), 'config.json')
            with open(config_path) as f:
                config = json.load(f)

        # Validate config structure
        if not config.get('mysql'):
            raise ValueError("Missing 'mysql' configuration in config.json")
        if not config['mysql'].get('user') or not config['mysql'].get('password'):
            raise ValueError("Missing MySQL credentials in config.json")

        try:
            mysql_user = base64.b64decode(config['mysql']['user']).decode()
            mysql_password = base64.b64decode(config['mysql']['password']).decode()
        except Exception as e:
            raise ValueError(f"Invalid MySQL credentials encoding: {str(e)}")

        if not mysql_user or not mysql_password:
            raise ValueError("Empty MySQL credentials after decoding")

        # write_debug_line("Successfully loaded MySQL configuration")
        return (mysql_user, mysql_password)

    except Exception as err:
        error_msg = f"Configuration error: {str(err)}"
        # write_debug_line(error_msg)
        raise Exception(error_msg)