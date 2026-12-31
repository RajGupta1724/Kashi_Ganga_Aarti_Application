import getpass
import re
import sys

from sqlalchemy.exc import IntegrityError

from app.admin_security import hash_password
from app.database import SessionLocal
from app.models import AdminUser


def main() -> int:
    username = input("Administrator username: ").strip()
    email = input("Administrator email: ").strip().lower()
    password = getpass.getpass("Administrator password (12+ characters): ")
    confirmation = getpass.getpass("Confirm password: ")

    if not re.fullmatch(r"[A-Za-z0-9._-]{3,80}", username):
        print("Username must be 3-80 characters using letters, numbers, dots, underscores, or hyphens.", file=sys.stderr)
        return 2
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        print("Enter a valid administrator email address.", file=sys.stderr)
        return 2
    if len(password) < 12:
        print("Password must contain at least 12 characters.", file=sys.stderr)
        return 2
    if password != confirmation:
        print("Passwords do not match.", file=sys.stderr)
        return 2

    with SessionLocal() as db:
        if db.query(AdminUser).filter(AdminUser.role == "administrator").first():
            print("An administrator already exists; use the admin user manager instead.", file=sys.stderr)
            return 2
        db.add(AdminUser(
            username=username,
            email=email,
            password_hash=hash_password(password),
            role="administrator",
            is_active=True,
        ))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            print("That username or email is already in use.", file=sys.stderr)
            return 2
    print("Administrator account created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
