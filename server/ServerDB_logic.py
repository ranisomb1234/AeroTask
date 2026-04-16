# This file is the logic of the DB server.

import threading
from queue import Queue

# DB server protocol and communication helpers.
from server import serverDBProtocol
from server.serverComm import ServerComm
from shared.DB_section.DB import DB


def handle_Manager_exist(ip, comm, db, role, params):
    """
    Check if manager login exists in DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    if role == 'S':
        username, password = params
        status = "OK" if db.Manager_exist(username, password) else "None"
        msg2send = serverDBProtocol.Build_login_ans(status)
        comm.send_msg(ip, msg2send)
        print(f"[DB] handle_manager_exist ---2 --- {msg2send}")


def Manager_Handle_add_manager(ip, comm, db, role, params):
    """
    Add a manager to DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    if role == 'S':
        try:
            username, password, email = params
            ok = db.Manager_Add_Manager(username, password, email)
            comm.send_msg(ip, "01D" if ok else "00D")
        except Exception as e:
            print(f"[DB] add_manager error: {e}")
            comm.send_msg(ip, "00D")


def Manager_Handle_Get_Manager(ip, comm, db, role, params):
    """
    Get manager email from DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    if role == 'S':
        try:
            username, password = params
            email = db.Manager_Get_Email(username, password)
            comm.send_msg(ip, f"02D{email}" if email else "00D")
        except Exception as e:
            print(f"[DB] get_manager error: {e}")
            comm.send_msg(ip, "00D")


def Manager_Handle_Change_Manager(ip, comm, db, role, params):
    """
    Change manager email in DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    if role == 'S':
        try:
            username, old_email, new_email = params
            ok = db.Manager_Change_Email(username, old_email, new_email)
            comm.send_msg(ip, "03D" if ok else "00D")
        except Exception as e:
            print(f"[DB] change_manager error: {e}")
            comm.send_msg(ip, "00D")


def Handle_Add_comp(ip, comm, db, role, params):
    """
    Add a computer to DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    if role == 'S':
        try:
            mac, name, desc = params
            ok = db.Manager_add_Computer(mac, name, desc)
            comm.send_msg(ip, "04D" if ok else "00D")
        except Exception as e:
            print(f"[DB] add_computer error: {e}")
            comm.send_msg(ip, "00D")


def Handle_Get_Computer_details(ip, comm, db, role, params):
    """
    Get computer details from DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    if role == 'S':
        try:
            mac = params[0]
            details = db.Manager_Get_Computer(mac)

            if details:
                name, desc = details
                comm.send_msg(ip, f"05D{name}${desc}")
            else:
                comm.send_msg(ip, "00D")
        except Exception as e:
            print(f"[DB] get_computer error: {e}")
            comm.send_msg(ip, "00D")


def Handle_Change_Computer_Name(ip, comm, db, role, params):
    """
    Change computer name in DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    if role == 'S':
        try:
            mac, new_name = params
            ok = db.Manager_Change_Computer_Name(mac, new_name)
            comm.send_msg(ip, "06D" if ok else "00D")
        except Exception as e:
            print(f"[DB] change_name error: {e}")
            comm.send_msg(ip, "00D")


def Handle_Change_Computer_Desc(ip, comm, db, role, params):
    """
    Change computer description in DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    if role == 'S':
        try:
            mac, new_desc = params
            ok = db.Manager_Change_Computer_Desc(mac, new_desc)
            comm.send_msg(ip, "07D" if ok else "00D")
        except Exception as e:
            print(f"[DB] change_desc error: {e}")
            comm.send_msg(ip, "00D")


def Handle_Change_limit(ip, comm, db, role, params):
    """
    Save user limit in DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    try:
        hw, mac, limit = params

        if hw == "1":
            db.Client_Change_CPU_limit(limit, mac)
        elif hw == "2":
            db.Client_Change_memory_limit(limit, mac)
        elif hw == "3":
            db.Client_Change_disk_limit(limit, mac)
        elif hw == "4":
            db.Client_Change_network_limit(limit, mac)
        comm.send_msg(ip, "08D")
    except Exception as e:
        print(f"[DB] change_limit error: {e}")
        comm.send_msg(ip, "00D")


def Manager_change_limits(ip, comm, db, role, params):
    """
    Save manager limit in DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    if role == 'S':
        try:
            hw, mac, limit = params

            if hw == "1":
                db.Manager_Change_CPU_limit(limit, mac)
            elif hw == "2":
                db.Manager_Change_memory_limit(limit, mac)
            elif hw == "3":
                db.Manager_Change_disk_limit(limit, mac)
            elif hw == "4":
                db.Manager_Change_network_limit(limit, mac)
        except Exception as e:
            print(f"[DB] change_limit error: {e}")
            comm.send_msg(ip, "00D")


def Handle_Get_limits(ip, comm, db, role, params):
    """
    Get all manager limits from DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    try:
        mac = params[0]
        limits = db.Manager_Get_limits(mac)

        if limits:
            cpu, mem, disk, net = limits
            comm.send_msg(ip, f"09D{cpu}${mem}${disk}${net}")
        else:
            comm.send_msg(ip, "09D")
    except Exception as e:
        print(f"[DB] get_limits error: {e}")
        comm.send_msg(ip, "00D")


def Manager_Handle_Add_banned_process(ip, comm, db, role, params):
    """
    Add banned process in DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    if role == 'S':
        try:
            mac = params[0]
            proc = params[1]
            ok = db.Manager_Add_banned_process(mac, proc)

            msg2send = serverDBProtocol.Build_add_banned_process_msg(mac, proc, ok)
            comm.send_msg(ip, msg2send)
        except Exception as e:
            print(f"[DB] add_banned error: {e}")
            comm.send_msg(ip, "00D")


def Manager_Handle_Del_banned_process(ip, comm, db, role, params):
    """
    Delete banned process from DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    if role == 'S':
        try:
            mac = params[0]
            proc = params[1]
            ok = db.Manager_Del_banned_process(mac, proc)

            msg2send = serverDBProtocol.Build_del_banned_process_msg(mac, proc, ok)
            comm.send_msg(ip, msg2send)
        except Exception as e:
            print(f"[DB] del_banned error: {e}")
            comm.send_msg(ip, "00D")


def Manager_Handle_Get_banned_process(ip, comm, db, role, params):
    """
    Get all banned processes of one computer.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """

    print(f"in db role {role}")

    if role == 'S':

        mac = params[0]

        try:
            banned = db.Manager_Get_banned_process(mac)
            payload = "$".join(banned)

            print(f"in db {payload}")

            comm.send_msg(ip, f"12D{mac}${payload}" if payload else f"12D{mac}")
        except Exception as e:
            print(f"[DB] get_banned error: {e}")
            comm.send_msg(ip, "12D")


def Manager_Handle_Get_all_Computers(ip, comm, db, role, params):
    """
    Get all computers from DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    if role == 'S':

        try:
            comps = db.Manager_Get_all_Computers()
            packed = [f"[{mac},{name},{desc}]" for (mac, name, desc) in comps]
            payload = "$".join(packed)
            print(payload)
            comm.send_msg(ip, f"13D{payload}" if payload else "13D")
        except Exception as e:
            print(f"[DB] get_all_computers error: {e}")
            comm.send_msg(ip, "13D")


def Manager_Handle_del_computer(ip, comm, db, role, params):
    """
    Delete computer from DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    if role == 'S':
        try:
            mac = params[0]
            ok = db.Manager_del_Computer(mac)
            comm.send_msg(ip, "04D" if ok else "00D")
        except Exception as e:
            print(f"[DB] add_computer error: {e}")
            comm.send_msg(ip, "00D")


def Manager_Handle_Delete_manager(ip, comm, db, role, params):
    """
    Delete a manager account from DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    if role == 'S':
        try:
            username = params[0]
            ok = db.Manager_Delete_Manager(username)
            comm.send_msg(ip, serverDBProtocol.Build_delete_manager_answer_msg(ok))
        except Exception as e:
            print(f"[DB] delete_manager error: {e}")
            comm.send_msg(ip, "00D")


def Manager_Handle_Update_manager_password(ip, comm, db, role, params):
    """
    Update manager password in DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    if role == 'S':
        try:
            username, new_password = params
            ok = db.Manager_Change_Password(username, new_password)
            comm.send_msg(ip, serverDBProtocol.Build_update_manager_password_answer_msg(ok))
        except Exception as e:
            print(f"[DB] update_manager_password error: {e}")
            comm.send_msg(ip, "00D")


def Manager_Handle_Update_manager_email(ip, comm, db, role, params):
    """
    Update manager email in DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    if role == 'S':
        try:
            username, new_email = params
            ok = db.Manager_Update_Email(username, new_email)
            comm.send_msg(ip, serverDBProtocol.Build_update_manager_email_answer_msg(ok))
        except Exception as e:
            print(f"[DB] update_manager_email error: {e}")
            comm.send_msg(ip, "00D")


def Manager_Handle_Get_all_Managers(ip, comm, db, role, params):
    """
    Get all managers from DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    if role == 'S':
        try:
            managers = db.Manager_Get_all_Managers()
            managers = [(str(u), str(e)) for (u, e) in managers]
            comm.send_msg(ip, serverDBProtocol.Build_all_managers_answer_msg(managers))
        except Exception as e:
            print(f"[DB] get_all_managers error: {e}")
            comm.send_msg(ip, "21D")


def handle_mac_address(ip, comm, db, role, params):
    """
    Check if MAC exists in DB.

    :param ip: Sender IP
    :param comm: Communication object
    :param db: DB object
    :param role: Sender role
    :param params: Message params
    :return: None
    """
    mac, user_ip = params
    print("db in handle mac ", mac, ip)

    status = db.Manager_mac_exist(mac)
    msg2send = serverDBProtocol.Build_mac_ans(status, user_ip, mac)
    comm.send_msg(ip, msg2send)

    print("db in handle mac ", mac, ip, status)


# Save opcode to handler.
commands = {
    '01': Manager_Handle_add_manager,
    '02': Manager_Handle_Get_Manager,
    '03': Manager_Handle_Change_Manager,
    '04': Handle_Add_comp,
    '05': Handle_Get_Computer_details,
    '06': Handle_Change_Computer_Name,
    '07': Handle_Change_Computer_Desc,
    '08': Handle_Change_limit,
    '09': Handle_Get_limits,
    '10': Manager_Handle_Add_banned_process,
    '11': Manager_Handle_Del_banned_process,
    '12': Manager_Handle_Get_banned_process,
    '13': Manager_Handle_Get_all_Computers,
    '14': Manager_Handle_del_computer,
    '15': handle_Manager_exist,
    '16': handle_mac_address,
    '17': Manager_change_limits,
    '18': Manager_Handle_Delete_manager,
    '19': Manager_Handle_Update_manager_password,
    '20': Manager_Handle_Update_manager_email,
    '21': Manager_Handle_Get_all_Managers
}


def handle_recv_msgs(recvQ, comm, db):
    """
    Read messages that came into the DB server.

    :param recvQ: Receive queue
    :param comm: Communication object
    :param db: DB object
    :return: None
    """
    while True:
        ip, msg = recvQ.get()
        opcode, role, params = serverDBProtocol.unpack(msg)

        if opcode in commands:
            commands[opcode](ip, comm, db, role, params)
            print(f"[DB] {opcode} from {ip} role {role} params={params}")
        else:
            print(f"[DB] Unknown opcode: {opcode} from {ip} params={params}")


if __name__ == "__main__":
    """
    Main start of the DB server.
    """
    recvQ = Queue()
    comm = ServerComm(2000, recvQ)
    db = DB()

    threading.Thread(
        target=handle_recv_msgs,
        args=(recvQ, comm, db),
        daemon=True
    ).start()

    while True:
        pass
