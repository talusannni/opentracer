from sqlalchemy.orm import Session

from app.models.user import User
from app.core.auth import verify_password


class UserService:

    @staticmethod
    def authenticate(
        db: Session,
        username: str,
        password: str
    ):

        user = (
            db.query(User)
            .filter(User.username == username)
            .first()
        )

        if not user:
            return None

        if not user.is_active:
            return None

        if not verify_password(
            password,
            user.password_hash
        ):
            return None

        return user