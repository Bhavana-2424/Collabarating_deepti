"""Promote an existing account in the local demo database. Never expose this as an API."""
import argparse

from database.connection import SessionLocal
from models.user import User


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email", help="The exact email for your existing local test account")
    args = parser.parse_args()
    with SessionLocal() as db:
        user = db.query(User).filter(User.email == args.email.strip().lower()).one_or_none()
        if user is None:
            parser.exit(1, "Account not found. Register the account on the local site first.\n")
        user.role = "admin"
        db.commit()
    print("Local account is now an administrator. Log out and back in to see Admin Portal.")
