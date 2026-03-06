import hashlib
import secrets


def hash_name(fio: str, payment_id: str) -> str:
    salt = secrets.token_hex(16)
    data = f"{fio.lower()}|{payment_id}".encode('utf-8')
    hash_value = hashlib.sha256(data).hexdigest()
    return f'{hash_value}'

