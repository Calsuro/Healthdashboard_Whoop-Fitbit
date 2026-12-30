"""Secrets live in the operating system's credential store (Windows Credential Manager,
macOS Keychain), never in this folder."""
import keyring

SERVICE = "recovery-dashboard"


def get(name):
    return keyring.get_password(SERVICE, name)


def put(name, value):
    keyring.set_password(SERVICE, name, value)
