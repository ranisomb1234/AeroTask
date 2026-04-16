# This module builds and unpacks messages
# for the main server side.

def unpack(msg):
    """
    Split a message into opcode, role and params.

    :param msg: Full message string
    :return: opcode, role, params
    """
    opcode = msg[0:2]
    role = msg[2:3]
    params = msg[3:].split("$") if len(msg) > 2 else []
    return opcode, role, params


def Build_mac_msg(mac, ip):
    """
    Build a message that sends MAC and IP to the DB server.

    :param mac: Computer MAC
    :param ip: Client IP
    :return: Message string
    """
    return "16S" + str(mac) + '$' + ip


def Build_CPU_msg(limit):
    """
    Build a CPU limit message for client.

    :param limit: CPU limit
    :return: Message string
    """
    return "02S" + str(limit)


def Build_Memory_msg(limit):
    """
    Build a memory limit message for client.

    :param limit: Memory limit
    :return: Message string
    """
    return "03S" + str(limit)


def Build_Disk_msg(limit):
    """
    Build a disk limit message for client.

    :param limit: Disk limit
    :return: Message string
    """
    return "04S" + str(limit)


def Build_network_msg(limit):
    """
    Build a network limit message for client.

    :param limit: Network limit
    :return: Message string
    """
    return "05S" + str(limit)


def Build_Close_process_msg(pid):
    """
    Build a message that tells the client to close a process.

    :param pid: Process ID
    :return: Message string
    """
    return "07S" + str(pid)


def Build_banned_process_msg(banned_processes_list):
    """
    Build a message with all banned processes.

    :param banned_processes_list: List of banned process names
    :return: Message string
    """
    if not banned_processes_list:
        return "06S"
    return "06S" + "$".join([str(p) for p in banned_processes_list])


def Build_client_add_banned_process_msg(proc):
    """
    Build a message that adds one banned process on client side.

    :param proc: Process name
    :return: Message string
    """
    return "10S" + proc


def Build_client_del_banned_process_msg(proc):
    """
    Build a message that removes one banned process on client side.

    :param proc: Process name
    :return: Message string
    """
    return "11S" + proc


def Build_add_manager_msg(username, password, email):
    """
    Build a message that adds a manager in DB.

    :param username: Manager username
    :param password: Manager password
    :param email: Manager email
    :return: Message string
    """
    return "01S" + str(username) + "$" + str(password) + "$" + str(email)


def Build_manager_email_msg(username, password):
    """
    Build a message that asks DB for manager details.

    :param username: Manager username
    :param password: Manager password
    :return: Message string
    """
    return "02S" + str(username) + "$" + str(password)


def Build_change_email_manager_msg(username, oldEmail, newEmail):
    """
    Build a message that changes manager email.

    :param username: Manager username
    :param oldEmail: Old email
    :param newEmail: New email
    :return: Message string
    """
    return "03S" + str(username) + "$" + str(oldEmail) + "$" + str(newEmail)


def Build_add_computer_msg(mac, name, description):
    """
    Build a message that adds a computer to DB.

    :param mac: Computer MAC
    :param name: Computer name
    :param description: Computer description
    :return: Message string
    """
    return "04S" + str(mac) + "$" + str(name) + "$" + str(description)


def Build_computer_info_msg(mac):
    """
    Build a message that asks DB for computer details.

    :param mac: Computer MAC
    :return: Message string
    """
    return "05S" + str(mac)


def Build_change_computer_name_msg(mac, newName):
    """
    Build a message that changes computer name.

    :param mac: Computer MAC
    :param newName: New computer name
    :return: Message string
    """
    return "06S" + str(mac) + "$" + str(newName)


def Build_change_computer_description_msg(mac, newDescription):
    """
    Build a message that changes computer description.

    :param mac: Computer MAC
    :param newDescription: New description
    :return: Message string
    """
    return "07S" + str(mac) + "$" + str(newDescription)


def Build_change_limit_msg(hardware, mac, limit):
    """
    Build a message that sends a user limit from main server to client.

    :param hardware: Hardware code
    :param mac: Computer MAC
    :param limit: New limit
    :return: Message string
    """
    return "10S" + str(hardware) + "$" + str(mac) + "$" + str(limit)


def Build_manager_change_limit_msg(hardware, mac, limit):
    """
    Build a message that saves a manager limit in DB.

    :param hardware: Hardware code
    :param mac: Computer MAC
    :param limit: New limit
    :return: Message string
    """
    return "17S" + str(hardware) + "$" + str(mac) + "$" + str(limit)


def Build_get_limits_from_DB_msg(mac):
    """
    Build a message that asks DB for all limits of one computer.

    :param mac: Computer MAC
    :return: Message string
    """
    return "09S" + str(mac)


def Build_add_banned_process_msg(mac, process):
    """
    Build a message that adds a banned process in DB.

    :param mac: Computer MAC
    :param process: Process name
    :return: Message string
    """
    return f"10S{str(mac)}${str(process)}"


def Build_del_banned_process_msg(mac, process):
    """
    Build a message that removes a banned process in DB.

    :param mac: Computer MAC
    :param process: Process name
    :return: Message string
    """
    return f"11S{str(mac)}${str(process)}"


def Build_get_all_banned_proccess_msg(mac_address):
    """
    Build a message that asks DB for all banned processes of one computer.

    :param mac_address: Computer MAC
    :return: Message string
    """
    return "12S" + str(mac_address)


def Build_get_all_computers_msg():
    """
    Build a message that asks DB for all computers.

    :return: Message string
    """
    return "13S"


def Build_delete_computer_msg(mac):
    """
    Build a message that deletes a computer from DB.

    :param mac: Computer MAC
    :return: Message string
    """
    return f"14S{mac}"


def Build_close_computer():
    """
    Build a message that tells the client to shut down.

    :return: Message string
    """
    return "08S"


def Build_login_request(username, password):
    """
    Build a login request message.

    :param username: Manager username
    :param password: Manager password
    :return: Message string
    """
    return f"15S{username}${password}"


def Build_delete_manager_msg(username):
    """
    Build a message that deletes a manager.

    :param username: Manager username
    :return: Message string
    """
    return f"18S{username}"


def Build_update_manager_password_msg(username, new_password):
    """
    Build a message that updates manager password.

    :param username: Manager username
    :param new_password: New manager password
    :return: Message string
    """
    return f"19S{username}${new_password}"


def Build_update_manager_email_msg(username, new_email):
    """
    Build a message that updates manager email.

    :param username: Manager username
    :param new_email: New manager email
    :return: Message string
    """
    return f"20S{username}${new_email}"


def Build_get_all_managers_msg():
    """
    Build a message that asks DB for all managers.

    :return: Message string
    """
    return "21S"
