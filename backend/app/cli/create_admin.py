"""Create a staff (admin) account, or give an existing one a new password.

    python -m app.cli.create_admin --phone +263771234567 --name "Your Name"

Run it on the server. It is the only way to make a staff account: sign-up
refuses the role. The password is asked for, never passed as an argument, so
it stays out of the shell history.
"""

import argparse
import asyncio
import getpass
import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

# persons.home_suburb points at suburbs, so SQLAlchemy needs that table loaded too.
import app.apps.suburbs.infrastructure.models  # noqa: F401
from app.apps.accounts.infrastructure.models import PersonModel
from app.core.database import AsyncSessionLocal
from app.core.security import hash_password
from app.shared_kernel.enums import RoleEnum

# Longer than the 8 for ordinary accounts: this one can see everybody.
MIN_PASSWORD_LENGTH = 12
_MAX_PASSWORD_BYTES = 72  # bcrypt's own limit
_PHONE = re.compile(r"^\+263\d{9}$")


class CreateAdminError(Exception):
    """Something the person running the command can fix."""


async def create_admin(db: AsyncSession, *, phone: str, name: str, password: str) -> bool:
    """Returns True for a new account, False when an admin's password was replaced."""
    if not _PHONE.match(phone):
        raise CreateAdminError("Write the phone number like +263771234567.")
    if len(name.strip()) < 2:
        raise CreateAdminError("Give the person's name.")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise CreateAdminError(f"Use a password with at least {MIN_PASSWORD_LENGTH} characters.")
    if len(password.encode("utf-8")) > _MAX_PASSWORD_BYTES:
        raise CreateAdminError("That password is too long.")

    person = await db.scalar(select(PersonModel).where(PersonModel.phone == phone))
    if person is not None and person.role != RoleEnum.OPS:
        # An admin account is kept apart from anyone's hiring or working account.
        raise CreateAdminError("That number already has an ordinary account. Use another number.")

    is_new = person is None
    if person is None:
        person = PersonModel(phone=phone, role=RoleEnum.OPS, roles=[RoleEnum.OPS.value])
        db.add(person)
    person.display_name = name.strip()
    person.password_hash = hash_password(password)
    await db.commit()
    return is_new


async def _run(phone: str, name: str, password: str) -> bool:
    async with AsyncSessionLocal() as db:
        return await create_admin(db, phone=phone, name=name, password=password)


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a Maritcho admin account.")
    parser.add_argument("--phone", required=True, help="e.g. +263771234567")
    parser.add_argument("--name", required=True)
    args = parser.parse_args()
    password = getpass.getpass("Password: ")
    if password != getpass.getpass("Password again: "):
        raise SystemExit("The passwords don't match.")
    try:
        is_new = asyncio.run(_run(args.phone, args.name, password))
    except CreateAdminError as exc:
        raise SystemExit(str(exc)) from exc
    print("Admin account created." if is_new else "Admin password changed.")


if __name__ == "__main__":
    main()
