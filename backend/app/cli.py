"""Operational commands.

python -m app.cli create-superuser --email ... [--name ...]
python -m app.cli reset-password --email ...
python -m app.cli import-csv data/demo_opportunities.csv
"""

import argparse
import getpass
import sys
from pathlib import Path

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import User
from app.services.identity import get_user_by_email, normalize_email
from app.services.opportunity_import import import_csv


def create_superuser(email: str, name: str) -> None:
    password = getpass.getpass("Palavra-passe (min. 10 caracteres): ")
    if len(password) < 10:
        sys.exit("Palavra-passe demasiado curta")
    with SessionLocal() as db:
        user = get_user_by_email(db, email)
        if user:
            user.is_superuser = True
            user.password_hash = hash_password(password)
            print(f"Utilizador existente promovido a superuser: {user.email}")
        else:
            db.add(
                User(
                    email=normalize_email(email),
                    full_name=name,
                    password_hash=hash_password(password),
                    is_superuser=True,
                )
            )
            print("Superuser criado.")
        db.commit()


def reset_password(email: str) -> None:
    with SessionLocal() as db:
        user = get_user_by_email(db, email)
        if user is None:
            sys.exit("Utilizador não encontrado")
        password = getpass.getpass("Nova palavra-passe (min. 10 caracteres): ")
        if len(password) < 10:
            sys.exit("Palavra-passe demasiado curta")
        user.password_hash = hash_password(password)
        db.commit()
        print(f"Palavra-passe alterada: {user.email}")


def import_file(path: str) -> None:
    """Import opportunities from a CSV file (same format as the admin upload)."""
    with SessionLocal() as db:
        created, errors = import_csv(db, Path(path).read_bytes(), None)
    print(f"Oportunidades criadas: {created}")
    for e in errors:
        print(f"  - {e}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="app.cli")
    sub = parser.add_subparsers(dest="cmd", required=True)
    su = sub.add_parser("create-superuser")
    su.add_argument("--email", required=True)
    su.add_argument("--name", default="Administrador")
    rp = sub.add_parser("reset-password")
    rp.add_argument("--email", required=True)
    ic = sub.add_parser("import-csv")
    ic.add_argument("path")
    args = parser.parse_args()
    if args.cmd == "create-superuser":
        create_superuser(args.email, args.name)
    elif args.cmd == "reset-password":
        reset_password(args.email)
    elif args.cmd == "import-csv":
        import_file(args.path)


if __name__ == "__main__":
    main()
