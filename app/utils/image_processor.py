import tensorflow as tf
import cv2
import numpy as np
from app.models import Product
from app import db

from .orb_matcher import ORBMatcher
import os
class ImageProcessor:
    def __init__(self):
        self.matcher = ORBMatcher(
            n_features=2000,          # Number of ORB features to detect
            lowe_ratio=0.75,          # Ratio test threshold
            min_matches=30,           # Minimum good matches required
            min_inliers_ratio=0.5     # Minimum ratio of inliers for homography
        )
        
        # Path for storing precomputed features
        self.features_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            'data',
            'product_features.pkl'
        )
        
        # Create data directory if it doesn't exist
        os.makedirs(os.path.dirname(self.features_path), exist_ok=True)
    
    def precompute_features(self, product_images_dir):
        """Precompute ORB features for all product images"""
        self.matcher.precompute_training_data(product_images_dir, self.features_path)
        
    def save_query_image(self, image_data):
        """Save incoming image data to a temporary file for processing"""
        temp_path = os.path.join(
            os.path.dirname(self.features_path),
            'temp_query.jpg'
        )
        cv2.imwrite(temp_path, image_data)
        return temp_path
    
    def extract_features(self, image):
        # Preprocess image
        processed_image = self.preprocess_image(image)
        # Add batch dimension
        processed_image = np.expand_dims(processed_image, axis=0)
        # Extract features
        features = self.model.predict(processed_image)
        # Normalize the feature vector
        features = features[0]  # Remove batch dimension
        features = features / np.linalg.norm(features)  # L2 normalization
        return features
    
    def compare_features(self, features1, features2, threshold=0.85):
        # Since features are already L2 normalized, we can just compute dot product
        similarity = np.dot(features1, features2)
        # Make comparison more strict for better accuracy
        return similarity > threshold, similarity
    
    def identify_product(self, image):
        try:
            # Save query image
            query_path = self.save_query_image(image)
            
            # Match product using ORB features
            product_id, confidence = self.matcher.match_product(query_path, self.features_path)
            
            if product_id and confidence > 0.6:  # Confidence threshold
                print(f"Found match: Product {product_id} with confidence: {confidence:.3f}")
                # Extract numerical ID from product filename (e.g., "product_1" -> 1)
                numerical_id = int(product_id.split('_')[1])
                return numerical_id
            else:
                print("No match found with sufficient confidence")
                return None
            
        except Exception as e:
            print(f"Error during product identification: {str(e)}")
            return None
        finally:
            # Clean up temporary query image
            if 'query_path' in locals():
                try:
                    os.remove(query_path)
                except:
                    pass
    
    def add_product(self, name, price, image_path):
        # Load and process reference image
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Could not load image from {image_path}")
            
        # Extract features
        features = self.extract_features(image)
        
        # Create new product
        product = Product(
            name=name,
            price=price,
            reference_image_path=image_path,
            feature_vector=features
        )
        
        # Save to database
        db.session.add(product)
        db.session.commit()
        
        return product.id
