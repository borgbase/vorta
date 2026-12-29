import importlib
import logging

from PyQt6.QtCore import QT_TRANSLATE_NOOP

logger = logging.getLogger(__name__)


class VortaKeyring:
    all_keyrings = [
        ('.db', 'VortaDBKeyring'),
        ('.darwin', 'VortaDarwinKeyring'),
        ('.kwallet', 'VortaKWallet5Keyring'),
        ('.secretstorage', 'VortaSecretStorageKeyring'),
    ]

    @classmethod
    def get_keyring(cls):
        """
        Choose available Keyring. First assign a score and then try to initialize it.
        """
        available_keyrings = []
        for _module, _class in cls.all_keyrings:
            try:
                keyring = getattr(importlib.import_module(_module, package='vorta.keyring'), _class)
                available_keyrings.append((keyring, keyring.get_priority()))
            except Exception as e:
                logger.debug(e)
                continue

        for keyring, _ in sorted(available_keyrings, key=lambda k: k[1], reverse=True):
            try:
                instance = keyring()
                logger.debug(f"Using {keyring.__name__}")
                return instance
            except Exception as e:
                logger.debug(e)
                continue

    def get_backend_warning(self):
        if self.is_system:
            return QT_TRANSLATE_NOOP('utils', 'Storing password in your password manager.')
        else:
            return QT_TRANSLATE_NOOP('utils', 'Saving password with Vorta settings.')

    def set_password(self, service, repo_url, password):
        """
        Writes a password to the underlying store.
        """
        raise NotImplementedError

    def get_password_with_fallback(self, service, repo_url):
        """Read from this keyring, then from the DB if this is a system keyring."""
        from .db import VortaDBKeyring  # imported here to avoid a circular import

        password = self.get_password(service, repo_url)

        if password is None and self.is_system:
            logger.debug('Password not found in primary keyring. Falling back to VortaDBKeyring.')
            password = VortaDBKeyring().get_password(service, repo_url)
            if password is not None:
                logger.warning(
                    'Found password in database, but secure storage was available. '
                    'Consider re-adding the repo to use it.'
                )

        return password

    def get_password(self, service, repo_url):
        """
        Retrieve a password from the underlying store. Return None if not found.
        """
        raise NotImplementedError

    def delete_password(self, service, repo_url):
        """
        Delete a password from the underlying store. No error if not found.
        """
        raise NotImplementedError

    @property
    def is_system(self):
        """
        Return True if the current subclass is the system's primary keychain mechanism,
        rather than a fallback (like our own VortaDBKeyring).
        """
        raise NotImplementedError

    @classmethod
    def get_priority(cls):
        """
        Return priority of this keyring on current system. Higher is more important.

        Shout-out to https://github.com/jaraco/keyring for this idea.
        """
        raise NotImplementedError

    @property
    def is_unlocked(self):
        """
        Return True if the keyring is unlocked. Must not prompt.
        """
        raise NotImplementedError

    def try_unlock(self):
        """
        Unlock the keyring if needed. May prompt the user. Return True if it is unlocked.
        """
        return bool(self.is_unlocked)
