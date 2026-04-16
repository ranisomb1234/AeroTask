# This module handles the server socket side.

import socket
import threading
from queue import Queue
import select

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


class ServerComm:
    """
    Server communication class.

    This class accepts new clients,
    changes key, receives messages and sends messages.
    """

    def __init__(self, port, recvQ):
        """
        Create the server communication object.

        :param port: Port to listen on
        :param recvQ: Queue for received messages
        :return: None
        """
        self.server_socket = socket.socket()
        self.port = port
        self.recvQ = recvQ

        # Save connected clients.
        # Key = socket, value = [ip, cipher]
        self.open_clients = {}

        threading.Thread(target=self._mainLoop).start()

    def _mainLoop(self):
        """
        Main server loop.

        This loop listens for new clients and messages.

        :return: None
        """
        self.server_socket.bind(('0.0.0.0', self.port))
        self.server_socket.listen(5)
        print(f"Server listening on port {self.port}")

        while True:
            # Listen both to the main server socket and all client sockets.
            rlist, _, _ = select.select(
                [self.server_socket] + list(self.open_clients.keys()),
                [],
                [],
                0.1
            )

            for current_soc in rlist:
                if current_soc is self.server_socket:
                    # New client wants to connect.
                    new_client, addr = self.server_socket.accept()
                    client_ip = addr[0]

                    # if the same computer connects more than once.
                    for soc in self.open_clients.keys():
                        if self.open_clients[soc][0] == client_ip:
                            client_ip = f"{client_ip}:{current_soc}"
                            break

                    print(f"New client connected: {client_ip}")

                    threading.Thread(
                        target=self._change_key,
                        args=(new_client, client_ip,)
                    ).start()
                else:
                    try:
                        # Read size first (exactly 6 bytes).
                        data_size = int(recv_exact(current_soc, 6).decode())
                        # Read the encrypted message (exactly data_size bytes).
                        data = recv_exact(current_soc, data_size)
                        # Decrypt the message with this client cipher.
                        decrypted_msg = self.open_clients[current_soc][1].decrypt(data)
                    except Exception as e:
                        print(f"Error receiving msg - {e}")
                        self._close_client(current_soc)
                    else:
                        # Put (ip, msg) into the queue.
                        self.recvQ.put((self.open_clients[current_soc][0], decrypted_msg))

    def _change_key(self, client_soc, client_ip):
        """
        Do Diffie-Hellman key exchange with one client.

        :param client_soc: Client socket
        :param client_ip: Client IP
        :return: None
        """
        D = DiffieHelman()

        try:
            # Send server public key first.
            client_soc.sendall(str(D.get_public_key()).zfill(32).encode())

            # Receive client public key (exactly 32 bytes).
            other_publicKey = int(recv_exact(client_soc, 32).decode())
        except Exception as e:
            print(f"error in sending public key - {e}")
            try:
                client_soc.close()
            except Exception:
                pass
        else:
            shared_secret = D.get_shared_key(other_publicKey)
            self.open_clients[client_soc] = [client_ip, AESCipher(shared_secret)]
            print(f"{client_ip} - ending change key - {shared_secret}")

    def _close_client(self, client_soc):
        """
        Close one client and remove it from open_clients.

        :param client_soc: Client socket
        :return: None
        """
        if client_soc not in self.open_clients:
            try:
                client_soc.close()
            except Exception:
                pass
            return

        client_ip = self.open_clients[client_soc][0]
        del self.open_clients[client_soc]

        try:
            client_soc.close()
        except Exception:
            pass

        # On the main server port, also send disconnect message to logic.
        if self.port == 1000:
            self.recvQ.put((client_ip, "99"))

    def _find_socket_by_ip(self, client_ip):
        """
        Find client socket by IP.

        :param client_ip: Client IP
        :return: Socket or None
        """
        soc = None

        for sock in self.open_clients.keys():
            if self.open_clients[sock][0] == client_ip:
                soc = sock
                break

        return soc

    def close_client(self, client_ip):
        """
        Close client by IP.

        :param client_ip: Client IP
        :return: None
        """
        client_soc = self._find_socket_by_ip(client_ip)
        if client_soc:
            self._close_client(client_soc)

    def send_msg(self, client_ip, msg):
        """
        Encrypt and send one message to a client.

        :param client_ip: Client IP
        :param msg: Plain text message
        :return: None
        """
        soc = self._find_socket_by_ip(client_ip)

        if soc:
            msg = self.open_clients[soc][1].encrypt(msg)
            try:
                # Send size first, then the encrypted message.
                soc.sendall(str(len(msg)).zfill(6).encode())
                soc.sendall(msg)
            except Exception as e:
                print(f"Error in sending msg - {e}")
                self._close_client(soc)


if __name__ == '__main__':
    """
    Simple test for the server communication class.
    """
    msgQ = Queue()
    port = 12345
    S = ServerComm(port, msgQ)