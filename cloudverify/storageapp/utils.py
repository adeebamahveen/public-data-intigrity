import hashlib
from pathlib import Path
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

def compute_file_hash(file_path):
    """Compute SHA256 hash for a file."""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            sha256_hash.update(chunk)
    return sha256_hash.hexdigest()

def save_rsa_keys(private_key, public_key, key_dir):
    key_dir = Path(key_dir)
    key_dir.mkdir(parents=True, exist_ok=True)

    private_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption()
    )
    public_bytes = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )

    (key_dir / 'private_key.pem').write_bytes(private_bytes)
    (key_dir / 'public_key.pem').write_bytes(public_bytes)

def load_or_generate_rsa_keys(key_dir):
    key_dir = Path(key_dir)
    private_path = key_dir / 'private_key.pem'
    public_path = key_dir / 'public_key.pem'

    if private_path.exists() and public_path.exists():
        private_key = serialization.load_pem_private_key(private_path.read_bytes(), password=None)
        public_key = serialization.load_pem_public_key(public_path.read_bytes())
        return private_key, public_key

    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    save_rsa_keys(private_key, public_key, key_dir)
    return private_key, public_key

def sign_hash(private_key, hash_value):
    signature = private_key.sign(
        hash_value.encode(),
        padding.PKCS1v15(),
        hashes.SHA256()
    )
    return signature.hex()

def verify_signature(public_key, hash_value, signature_hex):
    try:
        signature = bytes.fromhex(signature_hex)
        public_key.verify(
            signature,
            hash_value.encode(),
            padding.PKCS1v15(),
            hashes.SHA256()
        )
        return True
    except Exception:
        return False
