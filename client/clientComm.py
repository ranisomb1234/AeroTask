# This module handles the client socket connection.

import socket
import threading
from queue import Queue
import time

# AES encryption helper.
from shared.encryption.encryption import AESCipher

# Diffie-Hellman key exchange helper.
from shared.encryption.KeySwitch import DiffieHelman


def recv_exact(sock, size):
    """
    Receive exactly 'size' bytes from the socket.

    :param sock: Connected socket
    :param size: Number of bytes to read
    :return: Exact bytes that were received
    """
    data = b""
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            raise ConnectionError("Socket closed while receiving data")
        data += chunk
    return data


class ClientComm:
    """
    Client communication class.

    This class connects to a server,
    changes key, receives messages and sends messages.
    """

    def __init__(self, port, recvQ, ip):
        """
        Create the client communication object.

        :param port: Server port
        :param recvQ: Queue for received messages
        :param ip: Server IP
        :return: None
        """
        self.client_socket = None
        self.connecting = False
        self.port = port
        self.recvQ = recvQ
        self.ip = ip
        self.cipher = None

        # Start the communication loop in a new thread.
        threading.Thread(target=self._mainLoop, daemon=True).start()

    def _mainLoop(self):
        """
        Main communication loop.

        It keeps trying to connect,
        changes key and then keeps reading messages.

        :return: None
        """
        while True:
            while not self.connecting:
                try:
                    # Create socket and connect to the server.
                    self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    self.client_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                    self.client_socket.connect((self.ip, self.port))
                except Exception as e:
                    print(f"Connection failed - {e}")
                    self._close_client()
                    time.sleep(1)
                else:
                    self.connecting = True
                    print("Client connected to server")

            # After connection, do key exchange.
            try:
                self._change_key(self.client_socket)
            except Exception as e:
                print(f"Key exchange failed - {e}")
                self._close_client()
                continue

            while self.connecting:
                try:
                    # First read the message size exactly.
                    data_size = recv_exact(self.client_socket, 6).decode()

                    # Convert the size to int.
                    msg_size = int(data_size)

                    # Then read the full encrypted message exactly.
                    data = recv_exact(self.client_socket, msg_size)

                    # Decrypt the message.
                    decrypted_msg = self.cipher.decrypt(data)
                except Exception as e:
                    print(f"Error receiving msg - {e}")
                    self._close_client()
                    break
                else:
                    # Put the message into the queue for the logic code.
                    self.recvQ.put(decrypted_msg)

    def _change_key(self, client_soc):
        """
        Do Diffie-Hellman key exchange.

        :param client_soc: Connected socket
        :return: None
        """
        D = DiffieHelman()

        # Receive the server public key exactly.
        other_publicKey = int(recv_exact(client_soc, 32).decode())

        # Send this side public key.
        client_soc.sendall(str(D.get_public_key()).zfill(32).encode())

        # Build the shared secret and AES object.
        shared_secret = D.get_shared_key(other_publicKey)
        self.cipher = AESCipher(shared_secret)
        print("client ending change key", shared_secret)

    def _close_client(self):
        """
        Close the client socket and mark it as disconnected.

        :return: None
        """
        if self.client_socket:
            try:
                self.client_socket.close()
            except Exception:
                pass

        self.client_socket = None
        self.connecting = False
        self.cipher = None

    def send_msg(self, msg):
        """
        Encrypt and send one message.

        :param msg: Plain text message
        :return: None
        """
        if self.cipher and self.client_socket:
            enc_msg = self.cipher.encrypt(msg)

            try:
                # Send size first, then the encrypted message.
                self.client_socket.sendall(str(len(enc_msg)).zfill(6).encode())
                self.client_socket.sendall(enc_msg)
            except Exception as e:
                print(f"Error in sending msg - {e}")
                self._close_client()


if __name__ == '__main__':
    """
    Simple test for the communication class.
    """
    msgQ = Queue()
    port = 12345
    C = ClientComm(port, msgQ, "127.0.0.1")

    # Wait until the key exchange is done.
    while C.cipher is None:
        time.sleep(0.01)

    C.send_msg("00")
    print("sent 00")