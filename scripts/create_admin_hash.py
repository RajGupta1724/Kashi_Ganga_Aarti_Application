import hashlib
import secrets
import getpass


password = getpass.getpass("New admin password: ")
iterations = 390000
salt = secrets.token_hex(16)
digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), iterations).hex()
print(f"{iterations}${salt}${digest}")
