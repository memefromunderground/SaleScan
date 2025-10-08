from app import db, create_app
from app.models.product import Product
from app.utils.image_processor import ImageProcessor
import argparse
import os

def update_product(product_id, name=None, price=None, image_path=None):
    app = create_app()
    with app.app_context():
        # Find the product
        product = Product.query.get(product_id)
        if not product:
            print(f"Error: Product with ID {product_id} not found")
            return False
        
        print(f"Current product details:")
        print(f"Name: {product.name}")
        print(f"Price: ${product.price:.2f}")
        print(f"Reference Image: {product.reference_image_path}")
        
        # Update name if provided
        if name:
            product.name = name
            print(f"Updated name to: {name}")
        
        # Update price if provided
        if price is not None:
            product.price = price
            print(f"Updated price to: ${price:.2f}")
        
        # Update image and retrain if new image provided
        if image_path:
            if not os.path.exists(image_path):
                print(f"Error: Image file {image_path} does not exist")
                return False
            
            try:
                processor = ImageProcessor()
                # Extract new features
                image = cv2.imread(image_path)
                if image is None:
                    print(f"Error: Could not load image from {image_path}")
                    return False
                
                features = processor.extract_features(image)
                product.reference_image_path = image_path
                product.feature_vector = features
                print(f"Updated reference image and retrained features")
            except Exception as e:
                print(f"Error processing new image: {str(e)}")
                return False
        
        try:
            db.session.commit()
            print("\nProduct updated successfully!")
            return True
        except Exception as e:
            print(f"Error saving to database: {str(e)}")
            db.session.rollback()
            return False

def list_products():
    app = create_app()
    with app.app_context():
        products = Product.query.all()
        print("\nAvailable Products:")
        print("------------------")
        for product in products:
            print(f"ID: {product.id}")
            print(f"Name: {product.name}")
            print(f"Price: ${product.price:.2f}")
            print(f"Image: {product.reference_image_path}")
            print("------------------")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Update existing product information')
    parser.add_argument('--list', action='store_true', help='List all available products')
    parser.add_argument('--id', type=int, help='ID of the product to update')
    parser.add_argument('--name', help='New name for the product')
    parser.add_argument('--price', type=float, help='New price for the product')
    parser.add_argument('--image', help='Path to new reference image')
    
    args = parser.parse_args()
    
    if args.list:
        list_products()
    elif args.id:
        if not any([args.name, args.price, args.image]):
            print("Error: Please provide at least one field to update (name, price, or image)")
        else:
            update_product(args.id, args.name, args.price, args.image)
    else:
        print("Please either use --list to see all products or provide a product ID to update")
