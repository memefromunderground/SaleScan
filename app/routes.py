from flask import Blueprint, render_template, request, jsonify, url_for, flash, redirect, session
from werkzeug.utils import secure_filename
import os
from .utils.image_processor import ImageProcessor
from .models import Product
from . import db
from add_product import add_product as add_product_script
import base64
import cv2
import numpy as np
from .utils.security.user_auth import (login_required, validate_user_login, insert_data_to_mysql)
from datetime import datetime


main_bp = Blueprint('main', __name__)
image_processor = ImageProcessor()


@main_bp.route('/')
@login_required
def index():
    return redirect(url_for('main.dashboard'))


@main_bp.route('/dashboard')
@login_required
def dashboard():
    # Get total products count
    # Get all stats from database
    total_products = db.get_total_products()
    total_scans = db.get_total_scans()
    sold_products = db.get_sold_products()
    revenue = db.get_total_revenue()
        
    return render_template('dashboard.html', 
                         total_products=total_products,
                         total_scans=total_scans,
                         sold_products=sold_products,
                         revenue=revenue)

@main_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        insert_data_to_mysql(username, password, confirm_password)

    return render_template('register.html')

@main_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        # Validate and authenticate user
        result = validate_user_login(username, password)
        if result:
            flash('Login successful!', 'success')
            return redirect(url_for('main.dashboard'))
     
    return render_template('login.html')



@main_bp.route('/add_product', methods=['GET', 'POST'])
@login_required
def add_product():
    if request.method == 'POST':
        try:
            # Get form data
            print("Received POST request to add_product")
            product_name = request.form.get('product_name')
            product_price = float(request.form.get('product_price'))
            product_image = request.files.get('product_image')
            product_stock = int(request.form.get('product_stock', 0))  # Default to 0 if not provided
            print(f"Form data: name={product_name}, price={product_price}")

            if not product_image:
                flash('No image uploaded', 'error')
                return redirect(request.url)

            # Create temporary directory if it doesn't exist
            base_dir = os.path.abspath(os.getcwd())
            print(f"Current working directory: {base_dir}")
            temp_dir = os.path.join(base_dir, 'temp')
            os.makedirs(temp_dir, exist_ok=True)
            print(f"Created/verified temp directory: {temp_dir}")

            # Save the file temporarily
            filename = secure_filename(product_image.filename)
            temp_path = os.path.join(temp_dir, filename)
            print(f"Saving uploaded file to: {temp_path}")
            product_image.save(temp_path)
            if not os.path.exists(temp_path):
                raise ValueError(f"Failed to save uploaded file to {temp_path}")
            print(f"File saved successfully, size: {os.path.getsize(temp_path)} bytes")

            # Add product using the add_product function from the script
            print(f"Calling add_product_script with: name={product_name}, price={product_price}, path={temp_path}")
            product_id = add_product_script(product_name, product_price, temp_path, product_stock)
            print(f"add_product_script returned product_id: {product_id}")

            if product_id:
                flash('Product added successfully!', 'success')
                # Clean up temporary file
                if os.path.exists(temp_path):
                    os.remove(temp_path)
                return redirect(url_for('main.dashboard'))
            else:
                flash('Failed to add product', 'error')
                return redirect(request.url)

        except Exception as e:
            flash(f'Error: {str(e)}', 'error')
            return redirect(request.url)

    return render_template('add_product.html')

@main_bp.route('/scan', methods=['GET', 'POST'])
def scan():
    if request.method == 'POST':
        try:
            # Get image data from request
            image_data = request.json['image']
            # Convert base64 to image
            image_bytes = base64.b64decode(image_data.split(',')[1])
            nparr = np.frombuffer(image_bytes, np.uint8)
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            # Process image and get product match
            product_id = image_processor.identify_product(image)
            
            if product_id:
                product_data = db.get_product(product_id)
                if product_data:
                    product = Product.from_db_row(product_data)
                    return jsonify({
                        'success': True,
                        'product': {
                            'id': product.id,
                            'name': product.name,
                            'price': product.price
                        }
                    })
            
            return jsonify({
                'success': False,
                'message': 'Product not recognized'
            })
        except Exception as e:
            return jsonify({
                'success': False,
                'message': str(e)
            })
    return render_template('scan.html')

@main_bp.route('/save_purchase', methods=['POST'])
@login_required
def save_purchase():
    try:
        data = request.json
        product_id = data['product_id']
        quantity = int(data['quantity'])
        total_amount = float(data['total_amount'])
        
        print(f"Attempting to save purchase: product_id={product_id}, quantity={quantity}, total_amount={total_amount}")
        
        # First, get the product and verify it exists
        product = db.get_product(product_id)
        if not product:
            print(f"Product not found: {product_id}")
            return jsonify({
                'success': False,
                'message': 'Product not found'
            })
        
        print(f"Found product: {product['name']}, current stock: {product.get('stock', 0)}")
        
        # Check if we have enough stock
        current_stock = product.get('stock', 0)
        if current_stock < quantity:
            return jsonify({
                'success': False,
                'message': f'Insufficient stock. Only {current_stock} available.'
            })
            
        # Calculate new stock
        new_stock = current_stock - quantity
        
        # Update the stock first - use the correct method
        stock_update_success = db.update_product(product_id, stock=new_stock)
        if not stock_update_success:
            print(f"Failed to update stock for product {product_id}")
            return jsonify({
                'success': False,
                'message': 'Failed to update product stock'
            })
            
        print(f"Stock updated successfully: {current_stock} -> {new_stock}")
            
        # If stock update was successful, log the sale
        sale_success = db.log_sale(product_id, quantity, total_amount)
        if not sale_success:
            # Revert the stock update if sale logging fails
            db.update_product(product_id, stock=current_stock)
            print("Failed to log sale, reverted stock")
            return jsonify({
                'success': False,
                'message': 'Failed to log the sale'
            })
            
        print("Purchase saved successfully")
        return jsonify({
            'success': True,
            'message': 'Purchase saved successfully'
        })
            
    except Exception as e:
        print(f"Error in save_purchase: {str(e)}")
        import traceback
        traceback.print_exc()  # This will show the full stack trace
        return jsonify({
            'success': False,
            'message': f'Error processing purchase: {str(e)}'
        })


@main_bp.route('/edit-product')
@login_required
def edit_product():
    return render_template('edit_product.html')

@main_bp.route('/api/products')
@login_required
def get_products():
    products = db.get_all_products()
    return jsonify([{
        'id': p['id'],
        'name': p['name'],
        'price': float(p['price']),
        'stock': p['stock']
    } for p in products])

@main_bp.route('/api/products/<int:product_id>', methods=['PUT'])
@login_required
def update_product_api(product_id):
    data = request.json
    success = db.update_product(
        product_id,
        name=data.get('name'),
        price=data.get('price'),
        stock=data.get('stock')
    )
    return jsonify({'success': success})

@main_bp.route('/api/products/<int:product_id>', methods=['DELETE'])
@login_required
def delete_product_api(product_id):
    # TODO: Implement product deletion in database.py
    return jsonify({'success': False, 'message': 'Not implemented'})


@main_bp.route('/settings')
@login_required
def settings():
    return render_template('settings.html')

@main_bp.route('/api/dashboard-stats')
@login_required
def get_dashboard_stats():
    """API endpoint to fetch dashboard statistics"""
    return jsonify({
        'total_products': db.get_total_products(),
        'total_scans': db.get_total_scans(),
        'sold_products': db.get_sold_products(),
        'revenue': float(db.get_total_revenue())
    })

@main_bp.route('/api/sales-chart-data')
@login_required
def get_sales_chart_data():
    """API endpoint for chart data"""
    query = """
        SELECT 
            DATE(timestamp) as date,
            SUM(total_amount) as daily_revenue,
            SUM(quantity) as daily_quantity
        FROM sales_log
        WHERE timestamp >= DATE_SUB(NOW(), INTERVAL 7 DAY)
        GROUP BY DATE(timestamp)
        ORDER BY date ASC
    """
    data = db.db.execute_query(query)
    return jsonify(data if data else [])

@main_bp.route('/logout')
@login_required
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.login'))

@main_bp.route('/cost-of-sales')
@login_required
def cost_of_sales():
    cost_data = db.get_cost_of_sales_data()
    return render_template('cost_of_sales.html', cost_data=cost_data)
        
@main_bp.route('/api/revenue-data')
@login_required
def get_revenue_data():
    """API endpoint for revenue chart data"""
    time_range = request.args.get('timeRange', 'month')
    data = db.get_revenue_data(time_range)
    return jsonify(data)

@main_bp.route('/api/sales-data')
@login_required
def get_sales_data():
    """API endpoint for sales chart data"""
    time_range = request.args.get('timeRange', 'month')
    data = db.get_sales_data(time_range)
    return jsonify(data)


@main_bp.route('/api/top-selling-products')
@login_required
def get_top_selling_products_api():
    """API endpoint to fetch the list of top selling products"""
    time_range = request.args.get('timeRange', 'month')
    products = db.get_top_selling_products(time_range)
    return jsonify(products)