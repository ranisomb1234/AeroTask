# This module builds and unpacks messages
# for the DB server side.

SEP = "$"


def unpack(msg: str):
    """
    Split a DB message into opcode, role and params.

    :param msg: Full DB message
    :return: opcode, role, params
    """
    if not msg or len(msg) < 2:
        return "", []

    opcode = msg[:2]
    role = msg[2:3]
    rest = msg[3:]

    if not rest:
        return opcode, role, []

    return opcode, role, rest.split(SEP)


def Build_login_ans(status):
    """
    Build the DB answer for login check.

    :param status: Login result
    :return: Message string
    """
    return f"15D{status}"


def Build_mac_ans(status, ip, mac):
    """
    Build the DB answer for MAC check.

    :param status: MAC result
    :param ip: Client IP
    :param mac: Client MAC
    :return: Message string
    """
    return f"16D{status}{SEP}{ip}{SEP}{mac}"


def Build_add_manager_msg(username: str, password: str, email: str) -> str:
    """
    Build a DB message that adds a manager.

    :param username: Manager username
    :param password: Manager password
    :param email: Manager email
    :return: Message string
    """
    return f"01D{username}{SEP}{password}{SEP}{email}"


def Build_get_manager_msg(username: str, password: str) -> str:
    """
    Build a DB message that asks for manager details.

    :param username: Manager username
    :param password: Manager password
    :return: Message string
    """
    return f"02D{username}{SEP}{password}"


def Build_change_manager_email_msg(username: str, old_email: str, new_email: str) -> str:
    """
    Build a DB message that changes manager email.

    :param username: Manager username
    :param old_email: Old email
    :param new_email: New email
    :return: Message string
    """
    return f"03D{username}{SEP}{old_email}{SEP}{new_email}"


def Build_add_computer_msg(mac: str, name: str, description: str) -> str:
    """
    Build a DB message that adds a computer.

    :param mac: Computer MAC
    :param name: Computer name
    :param description: Computer description
    :return: Message string
    """
    return f"04D{mac}{SEP}{name}{SEP}{description}"


def Build_get_computer_details_msg(mac: str) -> str:
    """
    Build a DB message that asks for computer details.

    :param mac: Computer MAC
    :return: Message string
    """
    return f"05D{mac}"


def Build_change_computer_name_msg(mac: str, new_name: str) -> str:
    """
    Build a DB message that changes computer name.

    :param mac: Computer MAC
    :param new_name: New name
    :return: Message string
    """
    return f"06D{mac}{SEP}{new_name}"


def Build_change_computer_description_msg(mac: str, new_description: str) -> str:
    """
    Build a DB message that changes computer description.

    :param mac: Computer MAC
    :param new_description: New description
    :return: Message string
    """
    return f"07D{mac}{SEP}{new_description}"


def Build_change_limit_msg(hw_code: str, mac: str, limit: str) -> str:
    """
    Build a DB message that changes one limit.

    :param hw_code: Hardware code
    :param mac: Computer MAC
    :param limit: New limit
    :return: Message string
    """
    return f"08D{hw_code}{SEP}{mac}{SEP}{limit}"


def Build_get_limits_msg(mac: str) -> str:
    """
    Build a DB message that asks for all limits.

    :param mac: Computer MAC
    :return: Message string
    """
    return f"09D{mac}"


def Build_add_banned_process_msg(mac, proc, ok):
    """
    Build a DB answer for adding a banned process.

    :param mac: Computer MAC
    :param proc: Process name
    :param ok: Result
    :return: Message string
    """
    return f"10D{mac}{SEP}{proc}{SEP}{ok}"


def Build_del_banned_process_msg(mac, proc, ok):
    """
    Build a DB answer for deleting a banned process.

    :param mac: Computer MAC
    :param proc: Process name
    :param ok: Result
    :return: Message string
    """
    return f"11D{mac}{SEP}{proc}{SEP}{ok}"


def Build_get_all_banned_process_msg() -> str:
    """
    Build a DB message that asks for all banned processes.

    :return: Message string
    """
    return "12D"


def Build_get_all_computers_msg() -> str:
    """
    Build a DB message that asks for all computers.

    :return: Message string
    """
    return "13D"


def Build_fail_msg() -> str:
    """
    Build a generic fail message.

    :return: Message string
    """
    return "00D"


def Build_status_answer_msg(success_code: str, success: bool) -> str:
    """
    Build a simple success or fail answer.

    :param success_code: Success opcode
    :param success: True or False
    :return: Message string
    """
    return f"{success_code}D" if success else "00D"


def Build_get_manager_answer_msg(email: str | None) -> str:
    """
    Build the DB answer for manager details.

    :param email: Manager email
    :return: Message string
    """
    if not email:
        return "00D"
    return f"02D{email}"


def Build_get_computer_details_answer_msg(name: str | None, description: str | None) -> str:
    """
    Build the DB answer for computer details.

    :param name: Computer name
    :param description: Computer description
    :return: Message string
    """
    if not name or description is None:
        return "00D"
    return f"05D{name}{SEP}{description}"


def Build_get_limits_answer_msg(cpu: str | None, memory: str | None, disk: str | None, network: str | None) -> str:
    """
    Build the DB answer for all limits.

    :param cpu: CPU limit
    :param memory: Memory limit
    :param disk: Disk limit
    :param network: Network limit
    :return: Message string
    """
    if cpu is None or memory is None or disk is None or network is None:
        return "00D"
    return f"09D{cpu}{SEP}{memory}{SEP}{disk}{SEP}{network}"


def Build_banned_processes_answer_msg(processes: list[str]) -> str:
    """
    Build the DB answer for banned processes.

    :param processes: List of process names
    :return: Message string
    """
    processes = [p for p in (processes or []) if p]

    if not processes:
        return "12D"

    return "12D" + SEP.join(processes)


def Build_all_computers_answer_msg(computers: list[tuple[str, str, str]]) -> str:
    """
    Build the DB answer for all computers.

    :param computers: List of computers
    :return: Message string
    """
    computers = computers or []
    packed = [f"[{mac},{name},{desc}]" for (mac, name, desc) in computers]

    if not packed:
        return "13D"

    return "13D" + SEP.join(packed)


def Build_delete_manager_answer_msg(success: bool) -> str:
    """
    Build DB answer for deleting a manager.

    :param success: True if deleted
    :return: Message string
    """
    return "18D" if success else "00D"


def Build_update_manager_password_answer_msg(success: bool) -> str:
    """
    Build DB answer for manager password update.

    :param success: True if updated
    :return: Message string
    """
    return "19D" if success else "00D"


def Build_update_manager_email_answer_msg(success: bool) -> str:
    """
    Build DB answer for manager email update.

    :param success: True if updated
    :return: Message string
    """
    return "20D" if success else "00D"


def Build_all_managers_answer_msg(managers: list[tuple[str, str, str]]) -> str:
    """
    Build DB answer for all managers.

    :param managers: List of (username, password, email)
    :return: Message string
    """
    managers = managers or []
    packed = [f"[{username},{password},{email}]" for (username, password, email) in managers]

    if not packed:
        return "21D"

    return "21D" + SEP.join(packed)
