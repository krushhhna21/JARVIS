import keyring

SERVICE_NAME = 'jarvis'


def set_secret(key: str, secret: str):
    """Store a secret in the OS keyring under the jarvis service."""
    keyring.set_password(SERVICE_NAME, key, secret)


def get_secret(key: str):
    """Retrieve a secret from the OS keyring."""
    return keyring.get_password(SERVICE_NAME, key)


def delete_secret(key: str):
    return keyring.delete_password(SERVICE_NAME, key)
