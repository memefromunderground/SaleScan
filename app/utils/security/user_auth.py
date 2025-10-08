from functools import wraps
from flask import flash, session, redirect, url_for
from app.database import DatabaseConnection
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector as connector


def login_required(f):
    """
    Decorator to ensure that a user is logged in before accessing a route.

    This decorator checks if a 'user_id' is present in the session. If not,
    it redirects the user to the login page. If a 'user_id' is found, it
    allows the execution of the decorated function.

    :param f: The function to be wrapped by the decorator.
    :return: The decorated function, which checks for user authentication.
    """

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            print('user_id')
            return redirect(url_for('main.login'))
        return f(*args, **kwargs)

    return decorated_function

"""
Register Function
This function handles user registration by processing form data,
validating inputs, and creating a new user in the database.
"""

def validate_register_inputs(username: str, password: str):
    #check username and password if they are filled
    if not username and not password:
        return redirect(url_for('main.register'))
def check_password_length(password: str, char_length=8):
    #check length of password atleast 8 characters
    if len(password) < char_length:
        return redirect(url_for('main.register'))
def check_match_password(password: str, confirm_password: str):
    #check if password is match with confirm password
    if password != confirm_password:
        return redirect(url_for('main.register'))
    
def check_user_exists(username: str) -> bool:
    """
    Check if user is exist:
    
    Args:
        username(str) -> username to check
        db_name(str) -> database name of user account
        
    Returns:
        bool: True if the user exist, False otherwise
        
    """

    try:
        db = DatabaseConnection()
        conn = db.create_connection()
        with conn.cursor() as cursor:
            qry = 'SELECT username FROM users WHERE username = %s'
            cursor.execute(qry, (username,))
            qry_result = cursor.fetchone()
            if qry_result:
                flash('Username already exists. Please choose a different one.', 'error')
            return qry_result is not None
    except Exception as err:
        print(err)

def insert_data_to_mysql(username, password, confirm_password):
    mysql_connection = DatabaseConnection()
    conn_mysql = mysql_connection.create_connection()
    
    if validate_register_inputs(username, password):
            flash('Username and password are required', 'danger')
            return redirect(url_for('main.register'))
            
    if check_match_password(password, confirm_password):
            flash('Password not match', 'danger')
            return redirect(url_for('main.register'))

    if check_password_length(password):
            flash('Password must be at least 8 characters long', 'danger')
            return redirect(url_for('main.register'))

    if check_user_exists(username):
            flash('Username is already exist', 'danger')
            return redirect(url_for('main.register'))
    
    hashed_password = generate_password_hash(password)
    try:
        conn = conn_mysql
        with conn.cursor() as cursor:
            query = "INSERT INTO users (username, password) VALUES (%s, %s)"
            cursor.execute(query, (username, hashed_password))
            conn.commit()
            success_message = 'account created successfully. Please login to continue'
            flash(success_message, 'success')
    except Exception as err:
            print(err)

def validate_user_login(username, password):
    try:
        # Create Connection and connect to Mysql database args(db_name)
        mysql_connection = DatabaseConnection()
        conn = mysql_connection.create_connection()

        """
            Checks if the user exists in the database and if the password is correct.

            :param conn: The connection to the MySQL database.
            :param username: The username to check.
            :param password: The password to check.
            :return: True if the user exists and the password is correct, False otherwise.
        """

        with conn.cursor(dictionary=True) as cursor:
                cursor.execute('SELECT id, password FROM users WHERE username = %s', (username,))
                user = cursor.fetchone()

                # Check if user's password hashed is correct
                if user and check_password_hash(user['password'], password):
                    session['user_id'] = user['id']
                    session['username'] = username
                    return True
                else:
                     flash('Invalid Credentials, check your username and password', 'danger')
                     return False
    except Exception as err:
        print(err)

