# This module builds and unpacks messages
# that the client sends and receives.

def unpack(msg):
    """
    Split a message into opcode, role and params.

    :param msg: Full message string
    :return: opcode, role, params
    """
    print(msg)
    # First 2 chars = opcode.
    opcode = msg[0:2]

    # Third char = role.
    role = msg[2]

    # Everything after that = params.
    params = msg[3:].split("$") if len(msg) > 2 else []

    return opcode, role, params


def Build_mac_msg(mac):
    """
    Build a message that sends the client MAC.

    :param mac: Client MAC address
    :return: Message string
    """
    return "09C" + str(mac)


def Build_processes_msg(processes_list):
    """
    Build a message with the full process list.

    :param processes_list: List of client processes
    :return: Message string
    """
    if not processes_list:
        return "01C"

    # Save all processes as strings.
    processes_strings = []

    for p in processes_list:
        # p format:
        # pid, name, cpu, memory, disk, network
        process_str = (
            str(p[0]) + "," +
            str(p[1]) + "," +
            str(p[2]) + "," +
            str(p[3]) + "," +
            str(p[4]) + "," +
            str(p[5])
        )
        processes_strings.append(process_str)

    return "01C" + "$".join(processes_strings)


def Build_change_limit_msg(hardware, mac, limit):
    """
    Build a message that changes one limit.

    :param hardware: Hardware code
    :param mac: Computer MAC
    :param limit: New limit
    :return: Message string
    """
    return "08C" + str(hardware) + "$" + str(mac) + "$" + str(limit)