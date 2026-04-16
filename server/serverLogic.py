import queue
import threading
from queue import Queue
import wx
import ast
from client import clientProtocol
from server.serverComm import ServerComm
from client.clientComm import ClientComm
from server import gui, serverProtocol
from pubsub import pub

# ----------------------------
# Global runtime state
# ----------------------------

# Connection to the DB server
db_comm = None

# Connection to the clients
server_comm = None

# Save data about connected clients
connected_clients = {}

# Save clients that wait for MAC check
pending_mac_check = {}

# Save login request state if needed later
pending_login = None

# Save manager GUI logic if needed later
manager_gui_logic = None

# Save client MAC by IP
# Example: computers["127.0.0.1"] = "AA:BB:CC:DD:EE:FF"
computers = {}  # ip -> mac


# ----------------------------
# DB Handlers
# ----------------------------

def answer_Add_manager(server_comm, db_comm, params):
    """
    Handle answer from DB after trying to add a manager.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data that came back from DB
    :return: None
    """
    status = params[0] if params else ""
    print(f"[DB] Add manager result: {status}")


def answer_Get_Manager(server_comm, db_comm, params):
    """
    Handle DB answer for manager login.

    Right now this function does nothing.
    It is here for future use.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data that came back from DB
    :return: None
    """
    pass


def answer_Change_Manager(server_comm, db_comm, params):
    """
    Handle answer from DB after changing manager data.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data that came back from DB
    :return: None
    """
    status = params[0] if params else ""
    print(f"[DB] Change manager result: {status}")


def answer_Add_comp(server_comm, db_comm, params):
    """
    Handle answer from DB after adding a computer.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data that came back from DB
    :return: None
    """
    status = params[0] if params else ""
    print(f"[DB] Add computer result: {status}")


def answer_Get_Computer(server_comm, db_comm, params):
    """
    Handle answer from DB when asking for computer details.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data that came back from DB
    :return: None
    """
    raw = params[0] if params else ""

    # If there is more than one value, join everything back to one string
    if len(params) > 1:
        raw = "$".join(params)

    print(f"[DB] Get computer details: {raw}")


def answer_Change_Computer_Name(server_comm, db_comm, params):
    """
    Handle answer from DB after changing computer name.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data that came back from DB
    :return: None
    """
    status = params[0] if params else ""
    print(f"[DB] Change computer name result: {status}")


def answer_Change_Computer_Desc(server_comm, db_comm, params):
    """
    Handle answer from DB after changing computer description.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data that came back from DB
    :return: None
    """
    status = params[0] if params else ""
    print(f"[DB] Change computer description result: {status}")


def answer_Change_limit(server_comm, db_comm, params):
    """
    Handle answer from DB after changing a limit.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data that came back from DB
    :return: None
    """
    status = params[0] if params else ""
    print(f"[DB] Change limit result: {status}")


def answer_Get_limits(server_comm, db_comm, params):
    """
    Handle answer from DB when asking for all limits.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data that came back from DB
    :return: Raw limits string
    """
    raw = "$".join(params) if params else ""
    print(f"[DB] Limits: {raw}")
    return raw


def answer_Add_banned_process(server_comm, db_comm, params):
    """
    Handle answer from DB after adding a banned process.

    This sends the banned process to the right client.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data from DB [mac, process_name, ok]
    :return: None
    """
    mac = params[0]
    proc = params[1]
    ok = params[2]

    # Save target IP of the client that belongs to this MAC
    target_ip = ""

    # Find the client IP by the MAC address
    for ip in computers.keys():
        if computers[ip] == mac:
            target_ip = ip

    # Build a message to tell the client to add this banned process
    msg2send = serverProtocol.Build_client_add_banned_process_msg(proc)
    server_comm.send_msg(target_ip, msg2send)


def answer_Del_banned_process(server_comm, db_comm, params):
    """
    Handle answer from DB after deleting a banned process.

    This sends the delete message to the right client.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data from DB [mac, process_name, ok]
    :return: None
    """
    mac = params[0]
    proc = params[1]
    ok = params[2]

    # Save target IP of the client that belongs to this MAC
    target_ip = ""

    # Find the client IP by the MAC address
    for ip in computers.keys():
        if computers[ip] == mac:
            target_ip = ip

    # Build a message to tell the client to remove this banned process
    msg2send = serverProtocol.Build_client_del_banned_process_msg(proc)
    server_comm.send_msg(target_ip, msg2send)


def answer_Get_banned_process(server_comm, db_comm, params):
    """
    Handle answer from DB when asking for banned processes.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data from DB
    :return: None
    """

    print("in server logic get banned", params)
    banned = []
    mac = params[0]

    if len(params) > 1:
        banned = params[1:]

    # Send the banned list to the GUI (even if empty)
    wx.CallAfter(pub.sendMessage, f"load_banned_processes_{mac}", banned=banned)


def answer_Get_all_Computers(server_comm, db_comm, params):
    """
    Handle answer from DB when asking for all computers.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data from DB
    :return: None
    """
    computers = []

    for entry in params:
        # Remove [ ] from string
        entry = entry.strip("[]")

        # Split to mac, name, desc
        # max 3 parts so description can still contain commas after that
        parts = [p.strip() for p in entry.split(",", 2)]

        if len(parts) == 3:
            mac, name, desc = parts
            computers.append((mac, name, desc))

    print("Parsed computers:", computers)

    # Send the computer list to the GUI
    wx.CallAfter(pub.sendMessage, "load_computers", computers=computers)


def handle_Manager_exist(server_comm, db_comm, params):
    """
    Handle DB answer for manager login check.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data from DB
    :return: None
    """
    status = params[0]

    # Send login result to the GUI
    wx.CallAfter(pub.sendMessage, "login_ans", status=status)


def handle_Mac_exist(server_comm, db_comm, params):
    """
    Handle DB answer for MAC check.

    If MAC is not allowed, close the client.
    If MAC is allowed, connect it to the GUI and ask for banned processes.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data from DB [status, ip, mac]
    :return: None
    """
    status, ip, mac = params

    if status == 'None':
        server_comm.close_client(ip)
        print(f"client ip {ip} has unahutorize mac")
    else:
        print("in mac exist - client connect", mac, ip)
        # Tell the GUI that this client connected
        wx.CallAfter(pub.sendMessage, "client_connect", mac=mac, ip=ip)

        # Ask DB for banned processes for this computer
        msg2send = serverProtocol.Build_get_all_banned_proccess_msg(mac)
        db_comm.send_msg(msg2send)


def answer_Delete_manager(server_comm, db_comm, params):
    """
    Handle DB answer after deleting a manager.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data from DB
    :return: None
    """
    print("[DB] Delete manager result: success")


def answer_Update_manager_password(server_comm, db_comm, params):
    """
    Handle DB answer after manager password update.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data from DB
    :return: None
    """
    print("[DB] Update manager password result: success")


def answer_Update_manager_email(server_comm, db_comm, params):
    """
    Handle DB answer after manager email update.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data from DB
    :return: None
    """
    print("[DB] Update manager email result: success")


def answer_Get_all_Managers(server_comm, db_comm, params):
    """
    Handle DB answer for all managers and update GUI.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data from DB
    :return: None
    """
    managers = []

    for entry in params:
        entry = entry.strip("[]")
        parts = [p.strip() for p in entry.split(",", 2)]

        if len(parts) == 3:
            username, password, email = parts
            managers.append((username, password, email))

    wx.CallAfter(pub.sendMessage, "load_managers", managers=managers)


# Save DB opcode to function
commandsDB = {
    '01': answer_Add_manager,
    '02': answer_Get_Manager,
    '03': answer_Change_Manager,
    '04': answer_Add_comp,
    '05': answer_Get_Computer,
    '06': answer_Change_Computer_Name,
    '07': answer_Change_Computer_Desc,
    '08': answer_Change_limit,
    '09': answer_Get_limits,
    '10': answer_Add_banned_process,
    '11': answer_Del_banned_process,
    '12': answer_Get_banned_process,
    '13': answer_Get_all_Computers,
    '15': handle_Manager_exist,
    '16': handle_Mac_exist,
    '18': answer_Delete_manager,
    '19': answer_Update_manager_password,
    '20': answer_Update_manager_email,
    '21': answer_Get_all_Managers
}


# ----------------------------
# Client Handlers
# ----------------------------

def Handle_mac_adrr(server_comm, db_comm, params, ip, computers):
    """
    Handle MAC address sent from a client.

    Save the MAC by the client IP and send it to DB for check.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data from client
    :param ip: Client IP
    :param computers: Dictionary of connected computers
    :return: None
    """
    mac = params[0] if params else ""
    print(f"[SERVER] got MAC from {ip}: {mac}")

    # Save IP -> MAC
    computers[ip] = mac

    # Build DB message to check if this MAC is allowed
    db_msg = serverProtocol.Build_mac_msg(mac, ip)
    db_comm.send_msg(db_msg)


def Handle_get_process(server_comm, db_comm, params, ip, computers):
    """
    Handle process list received from a client.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: List of processes from client
    :param ip: Client IP
    :param computers: Dictionary of connected computers
    :return: None
    """
    processes = []

    # Each process comes as one string, split it by commas
    for p in params:
        p_list = p.split(',')
        processes.append(p_list)

    if ip in computers:
        # Send process list to the right GUI window
        wx.CallAfter(pub.sendMessage, f"update_process-{computers[ip]}", process_list=processes)

        # Save last process list for this client
        connected_clients.setdefault(ip, {})["last_processes"] = processes


def Handle_client_changed_limit(server_comm, db_comm, params, ip, computers):
    """
    Handle limit change sent from a client.

    params format:
    [mac, hw_code, limit]

    hw_code:
    1 = CPU
    2 = Memory
    3 = Disk
    4 = Network

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data from client
    :param ip: Client IP
    :param computers: Dictionary of connected computers
    :return: None
    """
    try:
        mac = params[0]
        hw_code = params[1]
        limit = params[2]

        # Update the GUI label of the right computer
        wx.CallAfter(
            pub.sendMessage,
            f"update_limit-{mac}",
            data=(hw_code, limit)
        )

    except Exception as e:
        print(f"Handle_client_changed_limit error: {e}")


def Handle_disconnected_mac(server_comm, db_comm, params, ip, computers):
    """
    Handle client disconnect.

    Remove the client from the computers dictionary
    and update the GUI.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param params: Data from client
    :param ip: Client IP
    :param computers: Dictionary of connected computers
    :return: None
    """
    print("server logic - disconnected ip =", ip)

    if ip in computers:
        del computers[ip]

    # Tell the GUI that this client disconnected
    wx.CallAfter(pub.sendMessage, "client_disconnect", ip=ip)


# Save client opcode to function
commandsC = {
    '09': Handle_mac_adrr,
    '08': Handle_client_changed_limit,
    '01': Handle_get_process,
    '99': Handle_disconnected_mac
}


# ----------------------------
# Receiver loops
# ----------------------------

def handle_recv_msgs_db(server_comm, db_comm, recvQ_db):
    """
    Read messages from DB server and send each one to the right function.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param recvQ_db: Queue of DB messages
    :return: None
    """
    while True:
        msg = recvQ_db.get()

        # Unpack message to opcode, role and data
        opcode, role, data = clientProtocol.unpack(msg)

        if opcode in commandsDB.keys():
            commandsDB[opcode](server_comm, db_comm, data)
        else:
            print(f"[DB] Unknown opcode: {opcode} data={data}")


def handle_recv_msgs_clients(server_comm, db_comm, recvQ_clients):
    """
    Read messages from clients and send each one to the right function.

    :param server_comm: Main server communication object
    :param db_comm: DB communication object
    :param recvQ_clients: Queue of client messages
    :return: None
    """
    while True:
        ip, msg = recvQ_clients.get()
        # Unpack message to opcode, role and data
        opcode, role, data = serverProtocol.unpack(msg)

        if opcode in commandsC.keys():
            commandsC[opcode](server_comm, db_comm, data, ip, computers)
        else:
            print(f"[CLIENT] Unknown opcode: {opcode} from {ip} data={data}")


# ----------------------------
# GUI ready handler
# ----------------------------

def on_gui_ready():
    """
    Resend client_connect for all already-connected computers.

    This is called when the MonitorPanel is created (after login),
    so that clients who connected before login are shown.

    :return: None
    """
    for ip, mac in computers.items():
        wx.CallAfter(pub.sendMessage, "client_connect", mac=mac, ip=ip)


# Subscribe so the GUI can ask for already-connected computers.
pub.subscribe(on_gui_ready, "gui_ready")


# ----------------------------
# Main
# ----------------------------

if __name__ == "__main__":
    # Queue for messages from clients
    recvQ_clients = Queue()

    # Queue for messages from DB
    recvQ_db = Queue()

    # Queue for banned process requests if needed later
    asked_banned = queue.Queue()

    # Client connection to DB server
    db_comm = ClientComm(2000, recvQ_db, "127.0.0.1")

    # Main server for network clients
    server_comm = ServerComm(1000, recvQ_clients)

    # Thread that listens to DB messages
    threading.Thread(
        target=handle_recv_msgs_db,
        args=(server_comm, db_comm, recvQ_db,),
        daemon=True
    ).start()

    # Thread that listens to client messages
    threading.Thread(
        target=handle_recv_msgs_clients,
        args=(server_comm, db_comm, recvQ_clients,),
        daemon=True
    ).start()

    # Start wxPython app
    app = wx.App()
    login = gui.LoginFrame(server_comm, db_comm)
    login.Show()
    app.MainLoop()