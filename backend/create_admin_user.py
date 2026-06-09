"""
Script to create an admin user in the database.
Username: admin
Password: ChangeMe123! (Example credentials only - change in production)
"""

import sys
import uuid
from app.db.database import SessionLocal
from app.models.user import User
from app.core.auth import get_password_hash


def create_admin_user():
    """Create admin user with username 'admin' and password 'ChangeMe123!' (Example credentials only)"""
    db = SessionLocal()
    
    try:
        # Check if admin user already exists
        existing_user = db.query(User).filter(User.username == "admin").first()
        if existing_user:
            print("Admin user already exists. Skipping creation.")
            return
        
        # Create admin user
        admin_user = User(
            id=str(uuid.uuid4()),
            username="admin",
            email="admin@cortextrace.com",
            password_hash=get_password_hash("ChangeMe123!"),
            full_name="Admin User",
            is_active=True,
            is_verified=True,
            is_admin=True
        )
        
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
        
        print(f"Admin user created successfully!")
        print(f"Username: admin")
        print(f"Password: ChangeMe123! (Example credentials only - change in production)")
        print(f"User ID: {admin_user.id}")
        
    except Exception as e:
        db.rollback()
        print(f"Error creating admin user: {e}")
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    create_admin_user()
