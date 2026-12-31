import argparse
import getpass
import re
import sys

from sqlalchemy.exc import IntegrityError

from app.admin_security import hash_password
from app.config import get_settings
from app.database import SessionLocal
from app.models import AdminUser


def _validate_credentials(username: str, email: str, password: str) -> str | None:
    if not re.fullmatch(r"[A-Za-z0-9._-]{3,80}", username):
        return "Username must be 3-80 characters using letters, numbers, dots, underscores, or hyphens."
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return "Enter a valid administrator email address."
    if len(password) < 12:
        return "Password must contain at least 12 characters."
    return None


def _create_admin(username: str, email: str, password: str, skip_if_exists: bool) -> int:
    error = _validate_credentials(username, email, password)
    if error:
        print(error, file=sys.stderr)
        return 2
    with SessionLocal() as db:
        if db.query(AdminUser).filter(AdminUser.role == "administrator").first():
            if skip_if_exists:
                print("An administrator already exists; automatic bootstrap skipped.")
                return 0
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
            if skip_if_exists and db.query(AdminUser).filter(AdminUser.role == "administrator").first():
                print("An administrator already exists; automatic bootstrap skipped.")
                return 0
            print("That username or email is already in use.", file=sys.stderr)
            return 2
    print("Administrator account created.")
    return 0


def _bootstrap_from_environment() -> int:
    settings = get_settings()
    with SessionLocal() as db:
        if db.query(AdminUser).filter(AdminUser.role == "administrator").first():
            print("An administrator already exists; automatic bootstrap skipped.")
            return 0

    username = settings.bootstrap_admin_username.strip()
    email = settings.bootstrap_admin_email.strip().lower()
    password = settings.bootstrap_admin_password
    credentials = (username, email, password)
    if not any(credentials):
        print("Automatic admin bootstrap skipped; BOOTSTRAP_ADMIN_* secrets are not configured.")
        return 0
    if not all(credentials):
        print("Set all BOOTSTRAP_ADMIN_USERNAME, BOOTSTRAP_ADMIN_EMAIL, and BOOTSTRAP_ADMIN_PASSWORD secrets.", file=sys.stderr)
        return 2
    return _create_admin(username, email, password, skip_if_exists=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create the first Kashi Ganga administrator.")
    parser.add_argument(
        "--from-env",
        action="store_true",
        help="Create the first administrator from BOOTSTRAP_ADMIN_* environment secrets.",
    )
    args = parser.parse_args(argv)
    if args.from_env:
        return _bootstrap_from_environment()

    username = input("Administrator username: ").strip()
    email = input("Administrator email: ").strip().lower()
    password = getpass.getpass("Administrator password (12+ characters): ")
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        print("Passwords do not match.", file=sys.stderr)
        return 2
    return _create_admin(username, email, password, skip_if_exists=False)


if __name__ == "__main__":
    raise SystemExit(main())
