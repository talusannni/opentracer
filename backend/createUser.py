import uuid

from app.db.database import SessionLocal
from app.models.user import User
from app.core.auth import get_password_hash

db = SessionLocal()

user = User(
    id=str(uuid.uuid4()),
    username="admin",
    email="admin@cortextrace.local",
    password_hash=get_password_hash("ChangeMe123!"),
    is_active=True,
    is_admin=True
)

db.add(user)
db.commit()

print("created")