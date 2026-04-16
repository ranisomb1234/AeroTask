# This module handles a simple Diffie-Hellman key exchange.

import random


class DiffieHelman:
    """
    Simple Diffie-Hellman helper class.

    This class creates a public key and shared key.
    """

    def __init__(self, p=797, g=100):
        """
        Create the Diffie-Hellman object.

        :param p: Prime number
        :param g: Base number
        :return: None
        """
        self.p = p
        self.g = g

        # Private key stays secret on this side only.
        self.privateKey = random.randint(1, self.p - 1)

        # Public key is sent to the other side.
        self.publicKey = self.g ** self.privateKey % self.p

    def get_public_key(self):
        """
        Return this side public key.

        :return: Public key number
        """
        return self.publicKey

    def get_shared_key(self, other_publicKey):
        """
        Build the shared secret using the other side public key.

        :param other_publicKey: Public key from the other side
        :return: Shared secret
        """
        shared_secret = pow(other_publicKey, self.privateKey, self.p)
        return shared_secret