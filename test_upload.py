import os
import shutil
from app import db, create_app
from app.utils.image_processor import ImageProcessor

def test_upload(test_image_path, product_name="Test Product", price=9.99):
    """
    Test the product upload flow without using Flask
    """
    print(f"\nTesting upload with:\n- Image: {test_image_path}\n- Name: {product_name}\n- Price: ${price}")
    
    base_dir = os.path.abspath(os.getcwd())
    
    # 1. Verify the image exists
    if not os.path.exists(test_image_path):
        print(f"❌ Test image not found: {test_image_path}")
        return False
    
    print(f"✓ Found test image ({os.path.getsize(test_image_path)} bytes)")
    
    # 2. Verify directories exist
    datasets_dir = os.path.join(base_dir, 'datasets')
    products_dir = os.path.join(base_dir, 'data', 'products')
    
    os.makedirs(datasets_dir, exist_ok=True)
    os.makedirs(products_dir, exist_ok=True)
    print("✓ Verified directories exist")
    
    # 3. Test database connection
    try:
        # Initialize DB if needed
        if hasattr(db, 'db') and hasattr(db.db, 'init_db'):
            db.db.init_db()
        print("✓ Database initialized")
        
        # 4. Add product to database
        product_id = db.add_product(product_name, price)
        if not product_id:
            print("❌ Failed to add product to database")
            return False
        print(f"✓ Added product to database with ID: {product_id}")
        
        # 5. Copy image files
        dataset_path = os.path.join(datasets_dir, f"{product_name.lower().replace(' ', '_')}.jpg")
        product_path = os.path.join(products_dir, f"product_{product_id}.jpg")
        
        shutil.copy2(test_image_path, dataset_path)
        shutil.copy2(test_image_path, product_path)
        
        if not os.path.exists(dataset_path):
            print(f"❌ Failed to copy to datasets: {dataset_path}")
            return False
        if not os.path.exists(product_path):
            print(f"❌ Failed to copy to products: {product_path}")
            return False
        
        print(f"✓ Copied files:\n- {dataset_path}\n- {product_path}")
        
        # 6. Update database with image path
        if not db.update_product(product_id, reference_image_path=product_path):
            print("❌ Failed to update product with image path")
            return False
        print("✓ Updated database with image path")
        
        # 7. Precompute features
        processor = ImageProcessor()
        processor.precompute_features(products_dir)
        print("✓ Precomputed features")
        
        print("\n✅ Upload test completed successfully!")
        return True
        
    except Exception as e:
        print(f"\n❌ Error during test: {str(e)}")
        return False

if __name__ == "__main__":
    # Create a test image if none exists
    test_image = "test_product.jpg"
    if not os.path.exists(test_image):
        print("No test image found, please provide a test image path:")
        print("Usage: python test_upload.py")
        print("First copy a test image to the project directory as test_product.jpg")
    else:
        test_upload(test_image)