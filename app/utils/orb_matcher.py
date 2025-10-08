import cv2
import numpy as np
import os
import pickle
from typing import Dict, Tuple, Optional, List
from dataclasses import dataclass
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ProductFeatures:
    """Store precomputed features for a product"""
    product_id: str
    keypoints: List[cv2.KeyPoint]
    descriptors: np.ndarray
    image_shape: Tuple[int, int]  # Store original image dimensions

class ORBMatcher:
    def __init__(self, 
                 n_features: int = 2000,
                 lowe_ratio: float = 0.75,
                 min_matches: int = 30,
                 min_inliers_ratio: float = 0.5):
        """
        Initialize the ORB-based product matcher
        
        Args:
            n_features: Number of features to detect
            lowe_ratio: Ratio test threshold (0.7-0.8 typical)
            min_matches: Minimum number of good matches required
            min_inliers_ratio: Minimum ratio of inliers for homography
        """
        self.orb = cv2.ORB_create(nfeatures=n_features)
        self.bf_matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
        self.lowe_ratio = lowe_ratio
        self.min_matches = min_matches
        self.min_inliers_ratio = min_inliers_ratio

    def precompute_training_data(self, directory: str, output_file: str) -> None:
        """
        Precompute and save ORB features for all product images in directory
        
        Args:
            directory: Path to directory containing product images
            output_file: Path to save the pickle file with features
        """
        features_dict = {}
        
        for filename in os.listdir(directory):
            if not filename.endswith(('.jpg', '.jpeg', '.png')):
                continue
                
            product_id = os.path.splitext(filename)[0]
            image_path = os.path.join(directory, filename)
            
            try:
                # Read and convert image to grayscale
                img = cv2.imread(image_path)
                if img is None:
                    logger.warning(f"Could not read image: {image_path}")
                    continue
                    
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                
                # Detect and compute ORB features
                keypoints, descriptors = self.orb.detectAndCompute(gray, None)
                
                if descriptors is None or len(keypoints) < self.min_matches:
                    logger.warning(f"Not enough features found in {filename}")
                    continue
                
                # Convert keypoints to pickle-friendly format
                keypoints_simplified = [(kp.pt, kp.size, kp.angle, kp.response, kp.octave, kp.class_id) 
                                     for kp in keypoints]
                
                features = ProductFeatures(
                    product_id=product_id,
                    keypoints=keypoints_simplified,
                    descriptors=descriptors,
                    image_shape=gray.shape[:2]
                )
                
                features_dict[product_id] = features
                logger.info(f"Processed {filename}: {len(keypoints)} features detected")
                
            except Exception as e:
                logger.error(f"Error processing {filename}: {str(e)}")
                continue
        
        # Save features to pickle file
        with open(output_file, 'wb') as f:
            pickle.dump(features_dict, f)
        
        logger.info(f"Saved features for {len(features_dict)} products to {output_file}")

    def _reconstruct_keypoints(self, keypoints_simplified: List[Tuple]) -> List[cv2.KeyPoint]:
        """Convert simplified keypoint format back to cv2.KeyPoint objects"""
        return [cv2.KeyPoint(x=kp[0][0], y=kp[0][1], 
                           size=kp[1], angle=kp[2],
                           response=kp[3], octave=kp[4],
                           class_id=kp[5]) for kp in keypoints_simplified]

    def match_product(self, query_img_path: str, pickle_file: str) -> Tuple[Optional[str], float]:
        """
        Match a query image against precomputed product features
        
        Args:
            query_img_path: Path to query image
            pickle_file: Path to pickle file containing precomputed features
            
        Returns:
            Tuple of (product_id, confidence_score) or (None, 0.0) if no match
        """
        try:
            # Load query image
            query_img = cv2.imread(query_img_path)
            if query_img is None:
                raise ValueError(f"Could not read query image: {query_img_path}")
                
            query_gray = cv2.cvtColor(query_img, cv2.COLOR_BGR2GRAY)
            
            # Detect and compute features for query image
            query_keypoints, query_descriptors = self.orb.detectAndCompute(query_gray, None)
            
            if query_descriptors is None or len(query_keypoints) < self.min_matches:
                logger.warning("Not enough features in query image")
                return None, 0.0
            
            # Load precomputed features
            with open(pickle_file, 'rb') as f:
                features_dict = pickle.load(f)
            
            best_match = None
            best_confidence = 0.0
            
            # Match against each product
            for product_id, features in features_dict.items():
                # Reconstruct keypoints
                train_keypoints = self._reconstruct_keypoints(features.keypoints)
                
                # Find matches
                matches = self.bf_matcher.knnMatch(query_descriptors, features.descriptors, k=2)
                
                # Apply Lowe's ratio test
                good_matches = []
                for m, n in matches:
                    if m.distance < self.lowe_ratio * n.distance:
                        good_matches.append(m)
                
                if len(good_matches) < self.min_matches:
                    continue
                
                # Extract matched keypoints for homography
                src_pts = np.float32([query_keypoints[m.queryIdx].pt for m in good_matches]).reshape(-1, 1, 2)
                dst_pts = np.float32([train_keypoints[m.trainIdx].pt for m in good_matches]).reshape(-1, 1, 2)
                
                # Find homography
                H, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)
                
                if H is None:
                    continue
                
                # Count inliers
                inliers = np.sum(mask)
                inliers_ratio = inliers / len(good_matches)
                
                # Calculate confidence score
                confidence = (inliers_ratio * len(good_matches)) / self.min_matches
                
                if (inliers_ratio > self.min_inliers_ratio and 
                    confidence > best_confidence):
                    best_match = product_id
                    best_confidence = confidence
                
                logger.debug(f"Product {product_id}: {len(good_matches)} matches, "
                           f"{inliers} inliers, confidence {confidence:.2f}")
            
            if best_match:
                logger.info(f"Best match: {best_match} with confidence {best_confidence:.2f}")
                return best_match, best_confidence
            else:
                logger.info("No match found")
                return None, 0.0
                
        except Exception as e:
            logger.error(f"Error matching product: {str(e)}")
            return None, 0.0

    def debug_match(self, query_img_path: str, pickle_file: str, 
                   output_path: str = None) -> Optional[np.ndarray]:
        """
        Debug version of match_product that returns a visualization
        """
        query_img = cv2.imread(query_img_path)
        if query_img is None:
            return None
            
        product_id, confidence = self.match_product(query_img_path, pickle_file)
        
        if product_id is None:
            return None
            
        # Load features and create visualization
        with open(pickle_file, 'rb') as f:
            features_dict = pickle.load(f)
            
        if product_id not in features_dict:
            return None
            
        # TODO: Add visualization code here
        # This would draw matches between query and reference image
        
        return None
