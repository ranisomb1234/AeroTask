# This file handles all SQL work with the database.

import pyodbc
import bcrypt


class DB:
    """
    Database helper class.

    This class connects to SQL Server,
    creates tables if needed and runs DB actions.
    """

    def __init__(self):
        """
        Create the DB object and connect to SQL Server.

        :return: None
        """
        self.conn = None
        self.cursor = None
        self._connectDB()

    def _connectDB(self):
        """
        Connect to SQL Server and create missing tables.

        :return: None
        """
        self.conn = pyodbc.connect(
            'Driver={SQL Server};'
            'Server=81.218.143.204;'
            'port=1433;'
            'Database=TaskManagerDB;'
            'UID=RaniDB;'
            'PWD=RaniDBTM;'
        )

        self.cursor = self.conn.cursor()

        # Create managers table.
        try:
            sql = "CREATE TABLE managers (username VARCHAR(50) PRIMARY KEY, password_hash VARCHAR(200), email VARCHAR(200));"
            self.cursor.execute((sql))
            self.conn.commit()
        except Exception as e:
            pass

        # Create computers table.
        try:
            sql = "CREATE TABLE computers (mac_address CHAR(17) PRIMARY KEY, name VARCHAR(100), description VARCHAR(300));"
            self.cursor.execute((sql))
            self.conn.commit()
        except Exception as e:
            pass

        # Create manager limits table.
        try:
            sql = "CREATE TABLE managerLimits (mac_address CHAR(17) PRIMARY KEY, cpu FLOAT, memory FLOAT, disk FLOAT, network FLOAT);"
            self.cursor.execute((sql))
            self.conn.commit()
        except Exception as e:
            pass

        # Create user limits table.
        try:
            sql = "CREATE TABLE usersLimits (mac_address CHAR(17) PRIMARY KEY, cpu FLOAT, memory FLOAT, disk FLOAT, network FLOAT);"
            self.cursor.execute((sql))
            self.conn.commit()
        except Exception as e:
            pass

        # Create banned process table.
        try:
            sql = "CREATE TABLE BanProcess (mac_address CHAR(17), process_name VARCHAR(50));"
            self.cursor.execute((sql))
            self.conn.commit()
        except Exception as e:
            pass

    def Manager_Get_Computer(self, mac):
        """
        Get one computer description by MAC.

        :param mac: Computer MAC
        :return: One DB row
        """
        self.cursor.execute(
            "SELECT description FROM computers WHERE mac_address=?",
            (mac,)
        )
        return self.cursor.fetchone()

    def Manager_add_Computer(self, mac, name, description):
        """
        Add a computer to DB if it does not exist.

        :param mac: Computer MAC
        :param name: Computer name
        :param description: Computer description
        :return: None
        """
        self.cursor.execute(
            "SELECT * FROM computers WHERE mac_address=?",
            (mac,)
        )

        if not self.cursor.fetchone():
            self.cursor.execute(
                "INSERT INTO computers (mac_address, name, description) VALUES (?,?,?)",
                (mac, name, description,)
            )
            self.conn.commit()

            # Create default limits for this computer.
            self._add_to_userLimits(mac)
            self._add_to_managerLimits(mac)

    def _add_to_userLimits(self, mac):
        """
        Create default user limits for a new computer.

        :param mac: Computer MAC
        :return: None
        """
        self.cursor.execute(
            "INSERT INTO usersLimits (mac_address, cpu, memory, disk, network) VALUES (?,?,?,?,?)",
            (mac, 100.0, 100.0, 100.0, 100.0,)
        )
        self.conn.commit()

    def _add_to_managerLimits(self, mac):
        """
        Create default manager limits for a new computer.

        :param mac: Computer MAC
        :return: None
        """
        self.cursor.execute(
            "INSERT INTO managerLimits (mac_address, cpu, memory, disk, network) VALUES (?,?,?,?,?)",
            (mac, 100.0, 100.0, 100.0, 100.0,)
        )
        self.conn.commit()

    def Manager_del_Computer(self, mac):
        """
        Delete a computer and its related rows.

        :param mac: Computer MAC
        :return: None
        """
        self.cursor.execute(
            "SELECT * FROM computers WHERE mac_address=?",
            (mac,)
        )

        if self.cursor.fetchone():
            self.cursor.execute(
                "DELETE FROM computers WHERE mac_address=?",
                (mac,)
            )
            self.conn.commit()

            self.cursor.execute(
                "DELETE FROM usersLimits WHERE mac_address=?",
                (mac,)
            )
            self.conn.commit()

            self.cursor.execute(
                "DELETE FROM managerLimits WHERE mac_address=?",
                (mac,)
            )
            self.conn.commit()

            self.cursor.execute(
                "DELETE FROM BanProcess WHERE mac_address=?",
                (mac,)
            )
            self.conn.commit()

    def Manager_exist(self, username, password):
        """
        Check if a manager login exists.

        :param username: Manager username
        :param password: Manager password
        :return: One DB row or None
        """
        self.cursor.execute(
            "SELECT username, password_hash FROM managers WHERE username=?",
            (username,)
        )
        row = self.cursor.fetchone()

        if not row:
            return None

        stored_hash = row[1]
        if not stored_hash:
            return None

        # Backward compatibility: migrate old plaintext passwords on next successful login.
        if stored_hash.startswith("$2"):
            ok = bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("utf-8"))
            return row[0] if ok else None

        if stored_hash == password:
            new_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
            self.cursor.execute(
                "UPDATE managers SET password_hash=? WHERE username=?",
                (new_hash, username)
            )
            self.conn.commit()
            return row[0]

        return None

    def Manager_Add_Manager(self, username, password, email):
        """
        Add a manager account if username does not exist.

        :param username: Manager username
        :param password: Manager password
        :param email: Manager email
        :return: True if inserted, otherwise False
        """
        self.cursor.execute(
            "SELECT 1 FROM managers WHERE username=?",
            (username,)
        )

        if self.cursor.fetchone():
            return False

        password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

        self.cursor.execute(
            "INSERT INTO managers (username, password_hash, email) VALUES (?,?,?)",
            (username, password_hash, email)
        )
        self.conn.commit()
        return True

    def Manager_Get_all_Managers(self):
        """
        Get all manager accounts.

        :return: List of tuples (username, email)
        """
        self.cursor.execute("SELECT username, email FROM managers ORDER BY username")
        return self.cursor.fetchall()

    def Manager_Delete_Manager(self, username):
        """
        Delete one manager account.

        :param username: Manager username
        :return: True if deleted, otherwise False
        """
        self.cursor.execute("DELETE FROM managers WHERE username=?", (username,))
        self.conn.commit()
        return self.cursor.rowcount > 0

    def Manager_Change_Password(self, username, new_password):
        """
        Change manager password.

        :param username: Manager username
        :param new_password: New manager password
        :return: True if updated, otherwise False
        """
        password_hash = bcrypt.hashpw(new_password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        self.cursor.execute(
            "UPDATE managers SET password_hash=? WHERE username=?",
            (password_hash, username)
        )
        self.conn.commit()
        return self.cursor.rowcount > 0

    def Manager_Change_Email(self, username, old_email, new_email):
        """
        Change manager email when old email is known.

        :param username: Manager username
        :param old_email: Current email
        :param new_email: New email
        :return: True if updated, otherwise False
        """
        self.cursor.execute(
            "UPDATE managers SET email=? WHERE username=? AND email=?",
            (new_email, username, old_email)
        )
        self.conn.commit()
        return self.cursor.rowcount > 0

    def Manager_Update_Email(self, username, new_email):
        """
        Change manager email by username.

        :param username: Manager username
        :param new_email: New email
        :return: True if updated, otherwise False
        """
        self.cursor.execute(
            "UPDATE managers SET email=? WHERE username=?",
            (new_email, username)
        )
        self.conn.commit()
        return self.cursor.rowcount > 0

    def Manager_Get_Email(self, username, password):
        """
        Get manager email by login credentials.

        :param username: Manager username
        :param password: Manager password
        :return: Email string or None
        """
        self.cursor.execute(
            "SELECT password_hash, email FROM managers WHERE username=?",
            (username,)
        )
        row = self.cursor.fetchone()

        if not row:
            return None

        stored_hash, email = row
        if stored_hash and stored_hash.startswith("$2"):
            return email if bcrypt.checkpw(password.encode("utf-8"), stored_hash.encode("utf-8")) else None

        return email if stored_hash == password else None

    def Manager_mac_exist(self, mac):
        """
        Check if a computer MAC exists in DB.

        :param mac: Computer MAC
        :return: One DB row or None
        """
        self.cursor.execute(
            "SELECT * FROM computers WHERE mac_address=?",
            (mac,)
        )
        return self.cursor.fetchone()

    def Manager_Change_CPU_limit(self, Limit, mac):
        """
        Change manager CPU limit.

        :param Limit: New CPU limit
        :param mac: Computer MAC
        :return: None
        """
        self.cursor.execute(
            "UPDATE managerLimits SET cpu=? WHERE mac_address=?",
            (Limit, mac)
        )
        self.conn.commit()

    def Manager_Change_memory_limit(self, Limit, mac):
        """
        Change manager memory limit.

        :param Limit: New memory limit
        :param mac: Computer MAC
        :return: None
        """
        self.cursor.execute(
            "UPDATE managerLimits SET memory=? WHERE mac_address=?",
            (Limit, mac)
        )
        self.conn.commit()

    def Manager_Change_disk_limit(self, Limit, mac):
        """
        Change manager disk limit.

        :param Limit: New disk limit
        :param mac: Computer MAC
        :return: None
        """
        self.cursor.execute(
            "UPDATE managerLimits SET disk=? WHERE mac_address=?",
            (Limit, mac)
        )
        self.conn.commit()

    def Manager_Change_network_limit(self, Limit, mac):
        """
        Change manager network limit.

        :param Limit: New network limit
        :param mac: Computer MAC
        :return: None
        """
        self.cursor.execute(
            "UPDATE managerLimits SET network=? WHERE mac_address=?",
            (Limit, mac)
        )
        self.conn.commit()

    def Manager_get_CPU_limit(self, mac):
        """
        Get manager CPU limit.

        :param mac: Computer MAC
        :return: One DB row
        """
        self.cursor.execute(
            "SELECT cpu FROM managerLimits WHERE mac_address=?",
            (mac,)
        )
        return self.cursor.fetchone()

    def Manager_get_memory_limit(self, mac):
        """
        Get manager memory limit.

        :param mac: Computer MAC
        :return: One DB row
        """
        self.cursor.execute(
            "SELECT memory FROM managerLimits WHERE mac_address=?",
            (mac,)
        )
        return self.cursor.fetchone()

    def Manager_get_disk_limit(self, mac):
        """
        Get manager disk limit.

        :param mac: Computer MAC
        :return: One DB row
        """
        self.cursor.execute(
            "SELECT disk FROM managerLimits WHERE mac_address=?",
            (mac,)
        )
        return self.cursor.fetchone()

    def Manager_get_network_limit(self, mac):
        """
        Get manager network limit.

        :param mac: Computer MAC
        :return: One DB row
        """
        self.cursor.execute(
            "SELECT network FROM managerLimits WHERE mac_address=?",
            (mac,)
        )
        return self.cursor.fetchone()

    def Client_Change_CPU_limit(self, Limit, mac):
        """
        Change user CPU limit.

        :param Limit: New CPU limit
        :param mac: Computer MAC
        :return: None
        """
        self.cursor.execute(
            "UPDATE usersLimits SET cpu=? WHERE mac_address=?",
            (Limit, mac)
        )
        self.conn.commit()

    def Client_Change_memory_limit(self, Limit, mac):
        """
        Change user memory limit.

        :param Limit: New memory limit
        :param mac: Computer MAC
        :return: None
        """
        self.cursor.execute(
            "UPDATE usersLimits SET memory=? WHERE mac_address=?",
            (Limit, mac)
        )
        self.conn.commit()

    def Client_Change_disk_limit(self, Limit, mac):
        """
        Change user disk limit.

        :param Limit: New disk limit
        :param mac: Computer MAC
        :return: None
        """
        self.cursor.execute(
            "UPDATE usersLimits SET disk=? WHERE mac_address=?",
            (Limit, mac)
        )
        self.conn.commit()

    def Client_Change_network_limit(self, Limit, mac):
        """
        Change user network limit.

        :param Limit: New network limit
        :param mac: Computer MAC
        :return: None
        """
        self.cursor.execute(
            "UPDATE usersLimits SET network=? WHERE mac_address=?",
            (Limit, mac)
        )
        self.conn.commit()

    def Client_get_CPU_limit(self, mac):
        """
        Get user CPU limit.

        :param mac: Computer MAC
        :return: One DB row
        """
        self.cursor.execute(
            "SELECT cpu FROM usersLimits WHERE mac_address=?",
            (mac,)
        )
        return self.cursor.fetchone()

    def Client_get_memory_limit(self, mac):
        """
        Get user memory limit.

        :param mac: Computer MAC
        :return: One DB row
        """
        self.cursor.execute(
            "SELECT memory FROM usersLimits WHERE mac_address=?",
            (mac,)
        )
        return self.cursor.fetchone()

    def Client_get_disk_limit(self, mac):
        """
        Get user disk limit.

        :param mac: Computer MAC
        :return: One DB row
        """
        self.cursor.execute(
            "SELECT disk FROM usersLimits WHERE mac_address=?",
            (mac,)
        )
        return self.cursor.fetchone()

    def Client_get_network_limit(self, mac):
        """
        Get user network limit.

        :param mac: Computer MAC
        :return: One DB row
        """
        self.cursor.execute(
            "SELECT network FROM usersLimits WHERE mac_address=?",
            (mac,)
        )
        return self.cursor.fetchone()

    def Manager_Add_banned_process(self, mac, process_name):
        """
        Add a banned process for one computer.

        :param mac: Computer MAC
        :param process_name: Process name
        :return: None
        """
        self.cursor.execute(
            "SELECT * FROM BanProcess WHERE mac_address=? AND process_name=?",
            (mac, process_name,)
        )

        if not self.cursor.fetchone():
            self.cursor.execute(
                "INSERT INTO BanProcess(mac_address, process_name) VALUES (?,?)",
                (mac, process_name,)
            )
            self.conn.commit()

    def Manager_Del_banned_process(self, mac, process_name):
        """
        Delete a banned process for one computer.

        :param mac: Computer MAC
        :param process_name: Process name
        :return: None
        """
        self.cursor.execute(
            "SELECT * FROM BanProcess WHERE mac_address=? AND process_name=?",
            (mac, process_name,)
        )

        if self.cursor.fetchone():
            self.cursor.execute(
                "DELETE FROM BanProcess WHERE mac_address=? AND process_name=?",
                (mac, process_name,)
            )
            self.conn.commit()

    def Manager_Get_banned_process(self, mac):
        """
        Get all banned processes of one computer.

        :param mac: Computer MAC
        :return: List of process names
        """
        self.cursor.execute(
            "SELECT process_name FROM BanProcess WHERE mac_address=?",
            (mac,)
        )

        banned = []

        for item in self.cursor.fetchall():
            banned.append(item[0])

        return banned

    def Manager_Get_all_Computers(self):
        """
        Get all computers from DB.

        :return: List of DB rows
        """
        self.cursor.execute("SELECT mac_address, name, description FROM computers")
        return self.cursor.fetchall()


if __name__ == '__main__':
    """
    Simple test for DB connection.
    """
    db = DB()
    print("Connected + ensured tables exist.")