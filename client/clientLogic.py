# This is the main client logic file.

import threading
from queue import Queue
import wx

# Client graphic and protocol helpers.
from client import clientGraphic, clientProtocol

# Communication class for talking to server and DB.
from client.clientComm import ClientComm

# psutil is used to manage local processes.
import psutil

# os is used for shutting down the computer.
import os

# getmac is used to get the computer MAC address.
import getmac

# time is used for small delays.
import time


# Save banned process names here.
banned = []


def get_mac_address():
    """
    Return the current computer MAC address.

    :return: MAC address string
    """
    mac = getmac.get_mac_address()
    return mac.lower().replace('-', ':')


def answer_mac(params):
    """
    Handle MAC answer from server.

    :param params: Message params
    :return: None
    """
    status = params[0] if params else ""
    print(f"MAC status: {status}")


def Get_CPU(params):
    """
    Handle CPU limit from server.

    :param params: Message params
    :return: None
    """
    limit = params[0] if params else ""
    print(f"CPU limit: {limit}")

    # Send the limit to the GUI queue.
    fromServerQ.put(("cpu", limit))


def Get_memory(params):
    """
    Handle memory limit from server.

    :param params: Message params
    :return: None
    """
    limit = params[0] if params else ""
    print(f"Memory limit: {limit}")
    fromServerQ.put(("memory", limit))


def Get_disk(params):
    """
    Handle disk limit from server.

    :param params: Message params
    :return: None
    """
    limit = params[0] if params else ""
    print(f"Disk limit: {limit}")
    fromServerQ.put(("disk", limit))


def Get_network(params):
    """
    Handle network limit from server.

    :param params: Message params
    :return: None
    """
    limit = params[0] if params else ""
    print(f"Network limit: {limit}")
    fromServerQ.put(("network", limit))


def Get_banned_processes(params):
    """
    Handle a full banned process list from server.

    :param params: List of process names
    :return: None
    """
    global banned

    for p in params:
        if p not in banned:
            banned.append(p)


def Add_banned_process(params):
    """
    Add one banned process to the local banned list.

    :param params: Message params
    :return: None
    """
    global banned
    proc = params[0]

    if not proc in banned:
        banned.append(proc)


def Del_banned_process(params):
    """
    Remove one banned process from the local banned list.

    :param params: Message params
    :return: None
    """
    global banned
    proc = params[0]

    if proc in banned:
        banned.remove(proc)


def Close_process(params):
    """
    Close one local process by PID.

    :param params: Message params
    :return: None
    """
    process_pid = params[0] if params else ""
    print(f"Close process request: {process_pid}")

    try:
        psutil.Process(int(process_pid)).terminate()
    except Exception as e:
        print("in close process, ", e)


def Close_Computer(params):
    """
    Shut down the local computer.

    :param params: Message params
    :return: None
    """
    print("Close computer request received")
    os.system("shutdown /s /t 60")


def answer_set_limit(params):
    """
    Handle DB answer after saving a limit.

    :param params: Message params
    :return: None
    """
    status = params[0] if params else ""
    print(f"Set limit result: {status}")


# Save server opcode to function.
commandsS = {
    '09': answer_mac,
    '02': Get_CPU,
    '03': Get_memory,
    '04': Get_disk,
    '05': Get_network,
    '06': Get_banned_processes,
    '07': Close_process,
    '08': Close_Computer,
    '10': Add_banned_process,
    '11': Del_banned_process
}

# Save DB opcode to function.
commandsDB = {
    '08': answer_set_limit
}


def handle_recv_msgsDB(recvQDB, clientDB):
    """
    Read messages from the DB connection.

    :param recvQDB: Queue of DB messages
    :param clientDB: DB communication object
    :return: None
    """
    while True:
        msg = recvQDB.get()
        opcode, role, data = clientProtocol.unpack(msg)

        if opcode in commandsDB:
            commandsDB[opcode](data)


def process_inspector():
    """
    Keep checking local processes and close banned ones.

    :return: None
    """
    global banned

    while True:
        for process_name in banned:
            for proc in psutil.process_iter():
                try:
                    if proc.name() == process_name:
                        psutil.Process(proc.pid).terminate()
                        break
                except Exception:
                    pass

        time.sleep(2)


def handle_recv_msgs(recvQ, clientS):
    """
    Read messages from the main server connection.

    :param recvQ: Queue of server messages
    :param clientS: Main server communication object
    :return: None
    """
    global banned

    # Start the background banned-process checker.
    threading.Thread(target=process_inspector, daemon=True).start()

    while True:
        msg = recvQ.get()
        opcode, role, data = clientProtocol.unpack(msg)

        if opcode in commandsS:
            commandsS[opcode](data)

def send_mac_when_ready():
    """
    Wait for the server key exchange to finish,
    then send the MAC address.
    Runs in a background thread so the GUI is not blocked.
    """
    print("Waiting for server key exchange...")
    while clientS.cipher is None:
        time.sleep(0.1)
    print("Server key exchange done.")

    msg = clientProtocol.Build_mac_msg(mac)
    clientS.send_msg(msg)

if __name__ == '__main__':
    """
    Main start of the client program.
    """
    recvQ = Queue()
    recvQDB = Queue()
    fromServerQ = Queue()
    # Connection to the DB server.
    clientDB = ClientComm(2000, recvQDB, "192.168.4.78")
    # Connection to the main server.
    clientS = ClientComm(1000, recvQ, "192.168.4.78")
    # Thread that reads main server messages.
    threading.Thread(target=handle_recv_msgs, args=(recvQ, clientS), daemon=True).start()
    # Thread that reads DB messages.
    threading.Thread(target=handle_recv_msgsDB, args=(recvQDB, clientDB), daemon=True).start()
    # Get the MAC address right away.
    mac = get_mac_address()
    print(mac)
    # Send MAC in the background once the server is ready.
    threading.Thread(target=send_mac_when_ready, daemon=True).start()
    # Start the client GUI immediately.
    app = wx.App(False)
    myApp = clientGraphic.TaskManagerFrame(clientS, clientDB, mac, fromServerQ)
    myApp.Show()
    app.MainLoop()