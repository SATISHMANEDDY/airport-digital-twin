import hashlib
import secrets
from sqlalchemy import select
from backend.schema import users


def derive(password, salt):
    return hashlib.scrypt(
        password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1
    ).hex()


def provision(db, role, password):
    if len(password) < 12:
        raise ValueError(role + " passphrase requires 12 or more characters")
    with db.begin() as c:
        row = c.execute(select(users).where(users.c.role == role)).mappings().first()
        if row and secrets.compare_digest(derive(password, row["salt"]), row["digest"]):
            return
        salt = secrets.token_hex(16)
        values = dict(salt=salt, digest=derive(password, salt))
        if row:
            c.execute(users.update().where(users.c.role == role).values(**values))
        else:
            c.execute(users.insert().values(role=role, **values))


def verify(db, role, password):
    with db.connect() as c:
        row = c.execute(select(users).where(users.c.role == role)).mappings().first()
    return bool(
        row and secrets.compare_digest(derive(password, row["salt"]), row["digest"])
    )
