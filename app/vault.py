"""Secrets live in the operating system's credential store (Windows Credential Manager,
macOS Keychain), never in this folder."""
SERVICE = "recovery-dashboard"


def get(name):
    import keyring  # loaded only when a login is read or saved, so the demo runs before Setup has installed it
    return keyring.get_password(SERVICE, name)


def put(name, value):
    import keyring
    keyring.set_password(SERVICE, name, value)
