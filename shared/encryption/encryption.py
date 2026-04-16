# This module handles AES encryption and decryption.

import base64

# AES is the encryption algorithm.
from Crypto.Cipher import AES

# Random is used to create a random IV for each message.
from Crypto import Random

# hashlib is used to turn the shared key into a fixed AES key.
import hashlib


class AESCipher(object):
    """
    AES helper class.

    This class encrypts and decrypts messages
    using AES in CBC mode.
    """

    def __init__(self, key):
        """
        Create the AES object.

        :param key: Shared key before hashing
        :return: None
        """
        # AES block size is usually 16 bytes.
        self.bs = AES.block_size

        # Turn the given key into a fixed 32-byte key.
        self.key = hashlib.sha256(str(key).encode()).digest()

    def encrypt(self, raw):
        """
        Encrypt a string message.

        :param raw: Plain text string
        :return: Encrypted bytes in base64
        """
        # Add padding so the text fits AES blocks.
        raw = self._pad(raw)

        # Create a random IV for this message.
        iv = Random.new().read(AES.block_size)

        # Create AES cipher object.
        cipher = AES.new(self.key, AES.MODE_CBC, iv)

        # Return IV + encrypted data as base64.
        return base64.b64encode(iv + cipher.encrypt(raw.encode()))

    def decrypt(self, enc):
        """
        Decrypt encrypted base64 bytes.

        :param enc: Encrypted base64 bytes
        :return: Original plain text string
        """
        # Decode the base64 message.
        enc = base64.b64decode(enc)

        # The first part is the IV.
        iv = enc[:AES.block_size]

        # Create AES cipher object with the same IV.
        cipher = AES.new(self.key, AES.MODE_CBC, iv)

        # Decrypt and remove the padding.
        decrypted_data = cipher.decrypt(enc[AES.block_size:])
        return self._unpad(decrypted_data).decode("utf-8")

    def _pad(self, s):
        """
        Add padding to the string.

        :param s: String before padding
        :return: Padded string
        """
        pad_len = self.bs - len(s) % self.bs
        return s + pad_len * chr(pad_len)

    @staticmethod
    def _unpad(s):
        """
        Remove padding from decrypted bytes.

        :param s: Decrypted bytes with padding
        :return: Bytes without padding
        """
        return s[:-s[-1]]