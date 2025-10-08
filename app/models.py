from dataclasses import dataclass
from datetime import datetime
import numpy as np

@dataclass
class Product:
    id: int = None
    name: str = None
    price: float = None
    reference_image_path: str = None
    feature_vector: bytes = None

    @staticmethod
    def from_db_row(row):
        if row is None:
            return None
        return Product(
            id=row['id'],
            name=row['name'],
            price=float(row['price']),
            reference_image_path=row['reference_image_path'],
            feature_vector=row['feature_vector']
        )

    def get_feature_vector(self):
        return np.frombuffer(self.feature_vector)

@dataclass
class SalesLog:
    id: int = None
    product_id: int = None
    timestamp: datetime = None

    @staticmethod
    def from_db_row(row):
        if row is None:
            return None
        return SalesLog(
            id=row['id'],
            product_id=row['product_id'],
            timestamp=row['timestamp']
        )


    full_name: str = None
    created_at: datetime = None
    last_login: datetime = None
    failed_login_attempts: int = 0
    account_locked_until: datetime = None

    @staticmethod
    def from_db_row(row):
        if row is None:
            return None
        return User(
            id=row['id'],
            email=row['email'],
            password_hash=row['password_hash'],
            full_name=row['full_name'],
            created_at=row['created_at'],
            last_login=row['last_login'],
            failed_login_attempts=row['failed_login_attempts'],
            account_locked_until=row['account_locked_until']
        )

    def set_password(self, password: str) -> None:
        """Hash a password for storing."""
        salt = bcrypt.gensalt(rounds=12)
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), salt)

    def check_password(self, password: str) -> bool:
        """Check if the provided password matches the hash."""
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))

    @staticmethod
    def is_valid_email(email: str) -> bool:
        """Validate email format."""
        pattern = r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$'
        return bool(re.match(pattern, email))

    @staticmethod
    def is_valid_password(password: str) -> tuple[bool, str]:
        """
        Validate password strength.
        Returns a tuple of (is_valid, error_message)
        """
        if len(password) < 8:
            return False, "Password must be at least 8 characters long"
        if not re.search(r'[A-Z]', password):
            return False, "Password must contain at least one uppercase letter"
        if not re.search(r'[0-9]', password):
            return False, "Password must contain at least one number"
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            return False, "Password must contain at least one special character"
        return True, ""

    @staticmethod
    def is_valid_full_name(full_name: str) -> tuple[bool, str]:
        """
        Validate full name format.
        Returns a tuple of (is_valid, error_message)
        """
        if not 2 <= len(full_name) <= 100:
            return False, "Full name must be between 2 and 100 characters"
        if not re.match(r'^[A-Za-z\s]+$', full_name):
            return False, "Full name can only contain letters and spaces"
        return True, ""
