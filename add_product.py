import os
import shutil
import cv2
from app import db
from app.utils.image_processor import ImageProcessor

def add_product(name: str, price: float, image_path: str, product_stock: int) -> int:
    """
    Add a new product to the system with enhanced error handling
    """
    try:
        print(f"=== DEBUG: Starting add_product function ===")
        print(f"DEBUG: name='{name}', price={price}, image_path='{image_path}'")
        
        # Verify input file exists and is readable
        if not os.path.exists(image_path):
            raise ValueError(f"Image file does not exist: {image_path}")
            
        if not os.access(image_path, os.R_OK):
            raise ValueError(f"Image file is not readable: {image_path}")
        
        # Load and verify image
        print(f"DEBUG: Loading image with OpenCV...")
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"OpenCV could not load image from {image_path}")
        print(f"DEBUG: Image loaded successfully, shape: {image.shape}")
        
        # Add product to database
        print(f"DEBUG: Adding to database...")
        product_id = db.add_product(name, price, None, product_stock)
        if not product_id:
            raise ValueError("Database operation failed - no product ID returned")
        print(f"DEBUG: Database returned product_id: {product_id}")
        
        # Verify datasets directory
        datasets_dir = os.path.abspath('datasets')
        os.makedirs(datasets_dir, exist_ok=True)
        print(f"DEBUG: Using datasets directory: {datasets_dir}")
        
        if not os.access(datasets_dir, os.W_OK):
            raise ValueError(f"No write permission for datasets directory: {datasets_dir}")
        
        # Copy image to datasets directory
        dataset_filename = f"{name.lower().replace(' ', '_')}.jpg"
        dataset_image_path = os.path.join(datasets_dir, dataset_filename)
        print(f"DEBUG: Copying to datasets: {dataset_image_path}")
        shutil.copy2(image_path, dataset_image_path)
        
        if not os.path.exists(dataset_image_path):
            raise ValueError(f"Failed to copy image to datasets directory")
        print(f"DEBUG: Successfully copied to datasets")
        
        # Copy image to products directory
        products_dir = os.path.abspath('data/products')
        os.makedirs(products_dir, exist_ok=True)
        product_image_path = os.path.join(products_dir, f"product_{product_id}.jpg")
        print(f"DEBUG: Copying to products: {product_image_path}")
        shutil.copy2(image_path, product_image_path)
        
        if not os.path.exists(product_image_path):
            raise ValueError(f"Failed to copy image to products directory")
        print(f"DEBUG: Successfully copied to products")
        
        # Update database with image path
        print(f"DEBUG: Updating database with image path...")
        db.update_product(product_id, reference_image_path=product_image_path)
        
        # Precompute features
        print(f"DEBUG: Precomputing features...")
        processor = ImageProcessor()
        processor.precompute_features(products_dir)
        
        print(f"DEBUG: Product {name} added successfully with ID {product_id}")
        return product_id
        
    except Exception as e:
        print(f"ERROR in add_product function: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

# if __name__ == "__main__":
    # import argparse
    
    # parser = argparse.ArgumentParser(description='Add a new product to the system')
    # parser.add_argument('name', help='Name of the product')
    # parser.add_argument('price', type=float, help='Price of the product')
    # parser.add_argument('image_path', help='Path to the product image')
    
    # args = parser.parse_args()
    
    # if not os.path.exists(args.image_path):
    #     print(f"Error: Image file {args.image_path} does not exist")
    # else:
    #     add_product(args.name, args.price, args.image_path)

# python add_product.py "Product Name" 19.99 "path/to/reference/image.jpg"