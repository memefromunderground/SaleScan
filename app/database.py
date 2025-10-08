import mysql.connector
import os
from .core.get_host_ip import host_ip
from mysql.connector import Error

class DatabaseConnection:
    """
    Manages the MySQL connection, reading credentials from Railway's environment variables.
    """
    def __init__(self):
        # ⚠️ CRUCIAL: Read credentials from Railway-provided Environment Variables
        # These variable names (MYSQLHOST, MYSQLUSER, etc.) are automatically 
        # created by Railway for the MySQL service and are linked to your Python service.
        self.config = {
            'host': os.environ.get("MYSQLHOST"),
            'port': os.environ.get("MYSQLPORT", 3306), # Use 3306 as a default fallback
            'user': os.environ.get("MYSQLUSER"),
            'password': os.environ.get("MYSQLPASSWORD"),
            # The database name defaults to 'railway' but is configurable
            'database': os.environ.get("MYSQLDATABASE", 'scalescan') 
            # Changed default to 'scalescan' to match your original script
        }
        
        # Add the necessary database name to the config for connection attempts
        if not self.config['database']:
            self.config['database'] = 'scalescan'

    def create_connection(self):
        """Creates and returns a connection object to the configured MySQL database."""
        # Validate that connection details were successfully loaded from env vars
        if not all(self.config[key] for key in ['host', 'user', 'password']):
             print("Error: MySQL environment variables are not set. Check Railway setup.")
             return None
             
        try:
            # Note: The port must be an integer if provided, so we cast it.
            conn_config = self.config.copy()
            conn_config['port'] = int(conn_config['port'])
            
            connection = mysql.connector.connect(**conn_config)
            return connection
        except Error as e:
            print(f"Error connecting to MySQL: {e}")
            return None

    def execute_query(self, query, params=None):
        connection = self.create_connection()
        if connection:
            cursor = None
            try:
                cursor = connection.cursor(dictionary=True, buffered=True)  # Add buffered=True
                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)
                
                if query.strip().lower().startswith('select'):
                    result = cursor.fetchall()
                    return result
                else:
                    connection.commit()
                    return cursor.lastrowid
            except Error as e:
                print(f"Error executing query: {e}")
                connection.rollback()  # Add rollback on error
                return None
            finally:
                if cursor:
                    cursor.close()
                if connection:
                    connection.close()
        return None

    def init_db(self):
        # Connect without database selected
        config_without_db = self.config.copy()
        del config_without_db['database']
        
        try:
            connection = mysql.connector.connect(**config_without_db)
            cursor = connection.cursor()
            
            # Create database if it doesn't exist
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {self.config['database']}")
            cursor.execute(f"USE {self.config['database']}")
            
            # Create products table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    price DECIMAL(10, 2) NOT NULL,
                    stock INT DEFAULT 0,
                    reference_image_path VARCHAR(255) NULL,
                    feature_vector LONGBLOB NULL
                )
            """)
            
            # Create sales_log table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sales_log (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    product_id INT NOT NULL,
                    quantity INT NOT NULL DEFAULT 1,
                    total_amount DECIMAL(10, 2) NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (product_id) REFERENCES products(id)
                )
            """)

            # Create users table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(255) NOT NULL,
                    password VARCHAR(255) NOT NULL
                )
            """)
            
            # Create budget_history table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS budget_history (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    amount DECIMAL(10, 2) NOT NULL,
                    description TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            connection.commit()
            print("Database and tables initialized successfully!")
            
        except Error as e:
            print(f"Error initializing database: {e}")
        finally:
            if 'cursor' in locals():
                cursor.close()
            if 'connection' in locals():
                connection.close()

# Database operations class
class DatabaseOperations:
    def __init__(self):
        self.db = DatabaseConnection()

    def get_revenue_data(self, time_range):
        if time_range == 'today':
            query = """
                SELECT 
                    DATE_FORMAT(timestamp, '%H:00') as label,
                    SUM(total_amount) as revenue
                FROM sales_log
                WHERE DATE(timestamp) = CURDATE()
                GROUP BY DATE_FORMAT(timestamp, '%H:00')
                ORDER BY label
            """
        elif time_range == 'month':
            query = """
                SELECT 
                    DATE_FORMAT(timestamp, '%Y-%m-%d') as label,
                    SUM(total_amount) as revenue
                FROM sales_log
                WHERE MONTH(timestamp) = MONTH(CURDATE())
                AND YEAR(timestamp) = YEAR(CURDATE())
                GROUP BY DATE_FORMAT(timestamp, '%Y-%m-%d')
                ORDER BY label
            """
        else:  # year
            query = """
                SELECT 
                    DATE_FORMAT(timestamp, '%Y-%m') as label,
                    SUM(total_amount) as revenue
                FROM sales_log
                WHERE YEAR(timestamp) = YEAR(CURDATE())
                GROUP BY DATE_FORMAT(timestamp, '%Y-%m')
                ORDER BY label
            """
            
        result = self.db.execute_query(query)
        if not result:
            return {
                'labels': [],
                'revenue': []
            }
        
        return {
            'labels': [str(row['label']) for row in result],
            'revenue': [float(row['revenue']) if row['revenue'] else 0 for row in result]
        }
    def get_sales_data(self, time_range):
        if time_range == 'today':
            query = """
                SELECT 
                    DATE_FORMAT(timestamp, '%H:00') as label,
                    SUM(total_amount) as revenue,
                    COUNT(*) as count
                FROM sales_log
                WHERE DATE(timestamp) = CURDATE()
                GROUP BY DATE_FORMAT(timestamp, '%H:00')
                ORDER BY label
            """
        elif time_range == 'month':
            query = """
                SELECT 
                    DATE_FORMAT(timestamp, '%Y-%m-%d') as label,
                    SUM(total_amount) as revenue,
                    COUNT(*) as count
                FROM sales_log
                WHERE MONTH(timestamp) = MONTH(CURDATE())
                AND YEAR(timestamp) = YEAR(CURDATE())
                GROUP BY DATE_FORMAT(timestamp, '%Y-%m-%d')
                ORDER BY label
            """
        else:  # year
            query = """
                SELECT 
                    DATE_FORMAT(timestamp, '%Y-%m') as label,
                    SUM(total_amount) as revenue,
                    COUNT(*) as count
                FROM sales_log
                WHERE YEAR(timestamp) = YEAR(CURDATE())
                GROUP BY DATE_FORMAT(timestamp, '%Y-%m')
                ORDER BY DATE_FORMAT(timestamp, '%Y-%m')
            """
        
        result = self.db.execute_query(query)
        if not result:
            return {
                'labels': [],
                'revenue': [],
                'count': []
            }
        
        return {
            'labels': [str(row['label']) for row in result],
            'revenue': [float(row['revenue']) if row['revenue'] else 0 for row in result],
            'count': [int(row['count']) for row in result]
        }

    def update_budget(self, amount, description):
        query = """
            INSERT INTO budget_history (amount, description)
            VALUES (%s, %s)
        """
        return self.db.execute_query(query, (amount, description)) is not None

    def get_budget_data(self):
        current_budget_query = """
            SELECT amount
            FROM budget_history
            ORDER BY timestamp DESC
            LIMIT 1
        """
        
        total_expenses_query = """
            SELECT SUM(total_amount) as total
            FROM sales_log
            WHERE MONTH(timestamp) = MONTH(CURDATE())
              AND YEAR(timestamp) = YEAR(CURDATE())
        """
        
        current_budget = self.db.execute_query(current_budget_query)
        total_expenses = self.db.execute_query(total_expenses_query)
        
        budget_amount = float(current_budget[0]['amount']) if current_budget else 0
        expenses_amount = float(total_expenses[0]['total']) if total_expenses and total_expenses[0]['total'] else 0
        
        return {
            'current_budget': budget_amount,
            'total_expenses': expenses_amount,
            'remaining_budget': budget_amount - expenses_amount
        }

    def get_cost_sales_data(self, time_range):
        if time_range == 'today':
            query = """
                SELECT DATE_FORMAT(timestamp, '%H:00') as label,
                       SUM(total_amount) as expenses
                FROM sales_log
                WHERE DATE(timestamp) = CURDATE()
                GROUP BY HOUR(timestamp)
                ORDER BY HOUR(timestamp)
            """
        elif time_range == 'month':
            query = """
                SELECT DATE(timestamp) as label,
                       SUM(total_amount) as expenses
                FROM sales_log
                WHERE MONTH(timestamp) = MONTH(CURDATE())
                  AND YEAR(timestamp) = YEAR(CURDATE())
                GROUP BY DATE(timestamp)
                ORDER BY DATE(timestamp)
            """
        else:  # year
            query = """
                SELECT DATE_FORMAT(timestamp, '%Y-%m') as label,
                       SUM(total_amount) as expenses
                FROM sales_log
                WHERE YEAR(timestamp) = YEAR(CURDATE())
                GROUP BY YEAR(timestamp), MONTH(timestamp)
                ORDER BY YEAR(timestamp), MONTH(timestamp)
            """
            
        result = self.db.execute_query(query)
        if not result:
            return {
                'labels': [],
                'budget': [],
                'expenses': []
            }
            
        current_budget = self.get_budget_data()['current_budget']
        
        return {
            'labels': [row['label'] for row in result],
            'budget': [current_budget] * len(result),  # Same budget value for all periods
            'expenses': [float(row['expenses']) for row in result]
        }

    def add_product(self, name, price, reference_image_path=None, product_stock=0):
        """Add a new product to the database"""
        query = """
            INSERT INTO products (name, price, stock, reference_image_path)
            VALUES (%s, %s, %s, %s)
        """
        params = (name, price, product_stock, reference_image_path)
        return self.db.execute_query(query, params)

    def get_product(self, product_id):
        query = "SELECT * FROM products WHERE id = %s"
        result = self.db.execute_query(query, (product_id,))
        return result[0] if result else None

    def get_all_products(self):
        query = "SELECT * FROM products"
        return self.db.execute_query(query)

    def update_product(self, product_id, name=None, price=None, reference_image_path=None, feature_vector=None, stock=None):
        updates = []
        params = []
        
        if name is not None:
            updates.append("name = %s")
            params.append(name)
        if price is not None:
            updates.append("price = %s")
            params.append(price)
        if reference_image_path is not None:
            updates.append("reference_image_path = %s")
            params.append(reference_image_path)
        if feature_vector is not None:
            updates.append("feature_vector = %s")
            params.append(feature_vector)
        if stock is not None:
            updates.append("stock = %s")
            params.append(stock)
            
        if not updates:
            return False
            
        query = f"UPDATE products SET {', '.join(updates)} WHERE id = %s"
        params.append(product_id)
        
        result = self.db.execute_query(query, tuple(params))
        return result is not None

    def log_sale(self, product_id, quantity, total_amount):
        try:
            query = """
                INSERT INTO sales_log 
                (product_id, quantity, total_amount) 
                VALUES (%s, %s, %s)
            """
            result = self.db.execute_query(query, (product_id, quantity, total_amount))
            return result is not None
        except Exception as e:
            print(f"Error logging sale: {str(e)}")
            return False

    def get_sales_report(self, days=7):
        query = """
            SELECT p.name, p.price, COUNT(*) as sales_count, SUM(p.price) as total_revenue
            FROM sales_log s
            JOIN products p ON s.product_id = p.id
            WHERE s.timestamp >= DATE_SUB(NOW(), INTERVAL %s DAY)
            GROUP BY p.id, p.name, p.price
            ORDER BY sales_count DESC
        """
        return self.db.execute_query(query, (days,))
    
    def update_product_stock(self, product_id, new_stock):
        """Update only the stock of a product"""
        query = "UPDATE products SET stock = %s WHERE id = %s"
        result = self.db.execute_query(query, (new_stock, product_id))
        return result is not None
    
    def get_total_products(self):
        """Get total count of products"""
        query = "SELECT COUNT(*) as count FROM products"
        result = self.db.execute_query(query)
        return result[0]['count'] if result else 0

    def get_total_scans(self):
        """Get total number of scans/purchases from sales_log"""
        query = "SELECT COUNT(*) as count FROM sales_log"
        result = self.db.execute_query(query)
        return result[0]['count'] if result else 0

    def get_sold_products(self):
        """Get total quantity of products sold"""
        query = "SELECT SUM(quantity) as total FROM sales_log"
        result = self.db.execute_query(query)
        return result[0]['total'] if result and result[0]['total'] else 0

    def get_total_revenue(self):
        """Get total revenue from sales"""
        query = "SELECT SUM(total_amount) as revenue FROM sales_log"
        result = self.db.execute_query(query)
        return result[0]['revenue'] if result and result[0]['revenue'] else 0

    def get_cost_of_sales_data(self):
        """Get detailed cost of sales breakdown"""
        query = """
            SELECT 
                p.name,
                p.price,
                SUM(s.quantity) as total_quantity_sold,
                SUM(s.total_amount) as total_sales,
                p.stock as remaining_stock
            FROM sales_log s
            JOIN products p ON s.product_id = p.id
            GROUP BY p.id, p.name, p.price, p.stock
            ORDER BY total_sales DESC
        """
        return self.db.execute_query(query)
    
    def get_top_selling_products(self, time_range):
        """
        Gets a list of the TOP 5 products sorted by total quantity sold for a given time range.
        """
        if time_range == 'today':
            where_clause = "WHERE DATE(s.timestamp) = CURDATE()"
        elif time_range == 'month':
            where_clause = "WHERE MONTH(s.timestamp) = MONTH(CURDATE()) AND YEAR(s.timestamp) = YEAR(CURDATE())"
        else:  # year
            where_clause = "WHERE YEAR(s.timestamp) = YEAR(CURDATE())"
            
        # Query to get TOP 5 products' sales details, sorted by quantity
        query = f"""
            SELECT 
                p.name,
                p.price as unit_price,
                SUM(s.quantity) as total_quantity,
                SUM(s.total_amount) as total_revenue
            FROM sales_log s
            JOIN products p ON s.product_id = p.id
            {where_clause}
            GROUP BY p.id, p.name, p.price
            ORDER BY total_quantity DESC, total_revenue DESC
            LIMIT 5  -- <--- MODIFIED: Limiting to the top 5
        """
        
        result = self.db.execute_query(query)
        
        if not result:
            return []

        # Convert types for consistency and return the list
        products = []
        for row in result:
            products.append({
                'name': row['name'],
                'unit_price': float(row['unit_price']),
                'total_quantity': int(row['total_quantity']),
                'total_revenue': float(row['total_revenue']),
                'change_status': 'up', 
                'change_percent': 0 
            })
            
        return products
