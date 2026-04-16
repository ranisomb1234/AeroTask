import wx

# This import gives us a scrollable panel.
import wx.lib.scrolledpanel as scrolled

# This protocol file builds the messages we send.
from server import serverProtocol

# pubsub is used to send GUI events between files.
from pubsub import pub

# This file opens the server task manager window of a computer.
import server_taskManager


class LoginFrame(wx.Frame):
    """
    This is the login window of the system.

    The manager writes username and password here
    and then sends a login request to the DB.
    """

    def __init__(self, server_comm, db_comm):
        """
        Create the login window.

        :param server_comm: Communication object to clients
        :param db_comm: Communication object to DB
        :return: None
        """
        super().__init__(parent=None, title='Management System - Login', size=(350, 250))

        # Save the communication objects for later use.
        self.comm = server_comm
        self.db_comm = db_comm

        panel = wx.Panel(self)

        # Main vertical sizer for the whole window.
        self.sizer = wx.BoxSizer(wx.VERTICAL)

        # Title and short help text.
        title = wx.StaticText(panel, label="Manager Login")
        title_font = title.GetFont()
        title_font.PointSize += 8
        title_font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)
        self.sizer.Add(title, 0, wx.TOP | wx.LEFT | wx.RIGHT | wx.CENTER, 18)

        subtitle = wx.StaticText(panel, label="Enter your manager credentials to continue")
        self.sizer.Add(subtitle, 0, wx.TOP | wx.LEFT | wx.RIGHT | wx.CENTER, 6)

        form = wx.FlexGridSizer(2, 2, 8, 8)
        form.AddGrowableCol(1, 1)

        form.Add(wx.StaticText(panel, label="Username:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.user_txt = wx.TextCtrl(panel, style=wx.TE_PROCESS_ENTER)
        self.user_txt.SetHint("example: admin")
        form.Add(self.user_txt, 1, wx.EXPAND)

        form.Add(wx.StaticText(panel, label="Password:"), 0, wx.ALIGN_CENTER_VERTICAL)
        self.pass_txt = wx.TextCtrl(panel, style=wx.TE_PASSWORD | wx.TE_PROCESS_ENTER)
        self.pass_txt.SetHint("Enter password")
        form.Add(self.pass_txt, 1, wx.EXPAND)

        self.sizer.Add(form, 0, wx.ALL | wx.EXPAND, 16)

        # Login button.
        login_btn = wx.Button(panel, label='Login')
        login_btn.Bind(wx.EVT_BUTTON, self.on_login)
        self.user_txt.Bind(wx.EVT_TEXT_ENTER, self.on_login)
        self.pass_txt.Bind(wx.EVT_TEXT_ENTER, self.on_login)
        login_btn.SetDefault()
        self.sizer.Add(login_btn, 0, wx.BOTTOM | wx.CENTER, 14)

        panel.SetSizer(self.sizer)
        self.Center()

        # Listen for login answer from the logic file.
        pub.subscribe(self.handle_login_ans, "login_ans")

    def handle_login_ans(self, status):
        """
        Handle the login result from the logic file.

        :param status: Login status from DB
        :return: None
        """
        print("in gui ---handle login", str(status))

        if status and status != 'None':
            self.Hide()
            main_app = MainManagementFrame(self.comm, self.db_comm)
            main_app.Show()
        else:
            wx.MessageBox('Login failed. Check username or password and try again.', 'Error', wx.OK | wx.ICON_ERROR)

    def on_login(self, event):
        """
        Send login request to DB.

        :param event: wx event
        :return: None
        """
        username = self.user_txt.GetValue().strip()
        password = self.pass_txt.GetValue().strip()

        if username and password:
            msg2send = serverProtocol.Build_login_request(username, password)
            self.db_comm.send_msg(msg2send)
        else:
            wx.MessageBox('Please enter both username and password.', 'Error', wx.OK | wx.ICON_ERROR)


class MainManagementFrame(wx.Frame):
    """
    This is the main server window.

    It has tabs for live monitor and admin management.
    """

    def __init__(self, comm, db_comm):
        """
        Create the main management window.

        :param comm: Communication object to clients
        :param db_comm: Communication object to DB
        :return: None
        """
        super().__init__(parent=None, title='Central Control Panel', size=(800, 600))

        self.comm = comm
        self.db_comm = db_comm

        # Notebook creates tabs.
        self.notebook = wx.Notebook(self)

        # Create the two main tabs.
        self.tab_monitor = MonitorPanel(self.comm, self.db_comm, self.notebook)
        self.tab_admin = AdminPanel(self.comm, self.db_comm, self.notebook)
        self.tab_managers = ManagersPanel(self.db_comm, self.notebook)

        self.notebook.AddPage(self.tab_monitor, "Real-Time Monitoring")
        self.notebook.AddPage(self.tab_admin, "Computer Management")
        self.notebook.AddPage(self.tab_managers, "Manager Management")

        self.Center()


class AdminPanel(wx.Panel):
    """
    This tab manages computers and banned processes.
    """

    def __init__(self, comm, db_comm, parent):
        """
        Create the admin panel.

        :param comm: Communication object to clients
        :param db_comm: Communication object to DB
        :param parent: Parent window
        :return: None
        """
        self.comm = comm
        self.db_comm = db_comm

        super().__init__(parent)

        # Main layout of the admin panel.
        main_sizer = wx.BoxSizer(wx.VERTICAL)

        # List of all computers from DB.
        self.list = wx.ListCtrl(self, style=wx.LC_REPORT | wx.BORDER_SUNKEN)
        self.list.InsertColumn(0, 'MAC Address', width=140)
        self.list.InsertColumn(1, 'Computer Name', width=140)
        self.list.InsertColumn(2, 'Description', width=200)

        self.list.Bind(wx.EVT_LIST_ITEM_RIGHT_CLICK, self.on_right_click)
        main_sizer.Add(self.list, 1, wx.ALL | wx.EXPAND, 10)

        # Buttons for adding and deleting computers.
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        add_btn = wx.Button(self, label="Add Computer")
        del_btn = wx.Button(self, label="Delete Selected Computer")

        add_btn.Bind(wx.EVT_BUTTON, self.on_add)
        del_btn.Bind(wx.EVT_BUTTON, self.on_delete)

        btn_sizer.Add(add_btn, 0, wx.ALL, 5)
        btn_sizer.Add(del_btn, 0, wx.ALL, 5)
        main_sizer.Add(btn_sizer, 0, wx.CENTER)

        self.SetSizer(main_sizer)

        # Listen for updated computer list from the logic file.
        pub.subscribe(self.update_computer_list, "load_computers")

        # Load computers when the panel opens.
        self.load_computers_from_db()

    def on_add(self, event):
        """
        Add a new computer using dialog boxes.

        :param event: wx event
        :return: None
        """
        # Step 1: ask for MAC address.
        dlg_mac = wx.TextEntryDialog(self, "Enter MAC address:", "Step 1 of 3")
        if dlg_mac.ShowModal() == wx.ID_OK:
            mac = dlg_mac.GetValue().strip()
            dlg_mac.Destroy()

            # Step 2: ask for computer name.
            dlg_name = wx.TextEntryDialog(self, "Enter computer name:", "Step 2 of 3")
            if dlg_name.ShowModal() == wx.ID_OK:
                name = dlg_name.GetValue().strip()
                dlg_name.Destroy()

                # Step 3: ask for description.
                dlg_desc = wx.TextEntryDialog(self, "Enter description:", "Step 3 of 3")
                if dlg_desc.ShowModal() == wx.ID_OK:
                    desc = dlg_desc.GetValue().strip()
                    dlg_desc.Destroy()

                    if mac and name and desc:
                        msg2send = serverProtocol.Build_add_computer_msg(mac, name, desc)
                        self.db_comm.send_msg(msg2send)
                        self.load_computers_from_db()
                    else:
                        wx.MessageBox("One of the fields was empty, computer was not added.", "Error", wx.ICON_WARNING)
                else:
                    dlg_desc.Destroy()
            else:
                dlg_name.Destroy()
        else:
            dlg_mac.Destroy()

    def update_computer_list(self, computers):
        """
        Update the computer list shown on screen.

        :param computers: List of tuples (mac, name, desc)
        :return: None
        """
        self.list.DeleteAllItems()

        for mac, name, desc in computers:
            self.list.Append([mac, name, desc])

    def load_computers_from_db(self):
        """
        Ask DB for all computers.

        :return: None
        """
        self.list.DeleteAllItems()

        msg2send = serverProtocol.Build_get_all_computers_msg()
        self.db_comm.send_msg(msg2send)

    def on_delete(self, event):
        """
        Delete the selected computer.

        :param event: wx event
        :return: None
        """
        selected = self.list.GetFirstSelected()

        if selected != -1:
            mac = self.list.GetItemText(selected, 0)
            print(mac)

            confirm = wx.MessageDialog(
                self,
                "Are you sure you want to delete?",
                "Confirm Deletion",
                wx.YES_NO | wx.ICON_QUESTION
            )

            if confirm.ShowModal() == wx.ID_YES:
                msg2send = serverProtocol.Build_delete_computer_msg(mac)
                self.db_comm.send_msg(msg2send)

                # Refresh the list after delete.
                self.load_computers_from_db()
        else:
            wx.MessageBox("Please select a computer from the list")

    def on_right_click(self, event):
        """
        Open right-click menu for selected computer.

        :param event: wx event
        :return: None
        """
        index = event.GetIndex()
        self.selected_mac = self.list.GetItemText(index, 0)

        menu = wx.Menu()
        banned_item = menu.Append(wx.ID_ANY, f"Banned Processes ({self.selected_mac})")

        self.Bind(wx.EVT_MENU, self.open_banned_processes, banned_item)

        self.PopupMenu(menu)
        menu.Destroy()

    def open_banned_processes(self, event):
        """
        Open the banned processes window of the selected computer.

        :param event: wx event
        :return: None
        """
        frame = BannedProcessesFrame(self.comm, self.db_comm, self.selected_mac, None)
        frame.Show()


class ManagersPanel(wx.Panel):
    """
    This tab manages manager accounts.
    """

    def __init__(self, db_comm, parent):
        """
        Create the managers panel.

        :param db_comm: Communication object to DB
        :param parent: Parent window
        :return: None
        """
        self.db_comm = db_comm

        super().__init__(parent)

        main_sizer = wx.BoxSizer(wx.VERTICAL)

        self.list = wx.ListCtrl(self, style=wx.LC_REPORT | wx.BORDER_SUNKEN)
        self.list.InsertColumn(0, 'Username', width=180)
        self.list.InsertColumn(1, 'Password', width=180)
        self.list.InsertColumn(2, 'Email', width=230)
        main_sizer.Add(self.list, 1, wx.ALL | wx.EXPAND, 10)

        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        add_btn = wx.Button(self, label="Add Manager")
        del_btn = wx.Button(self, label="Delete Selected Manager")
        update_pass_btn = wx.Button(self, label="Update Password")
        update_email_btn = wx.Button(self, label="Update Email")

        add_btn.Bind(wx.EVT_BUTTON, self.on_add)
        del_btn.Bind(wx.EVT_BUTTON, self.on_delete)
        update_pass_btn.Bind(wx.EVT_BUTTON, self.on_update_password)
        update_email_btn.Bind(wx.EVT_BUTTON, self.on_update_email)

        btn_sizer.Add(add_btn, 0, wx.ALL, 5)
        btn_sizer.Add(del_btn, 0, wx.ALL, 5)
        btn_sizer.Add(update_pass_btn, 0, wx.ALL, 5)
        btn_sizer.Add(update_email_btn, 0, wx.ALL, 5)
        main_sizer.Add(btn_sizer, 0, wx.CENTER)

        self.SetSizer(main_sizer)

        pub.subscribe(self.update_manager_list, "load_managers")

        self.load_managers_from_db()

    def update_manager_list(self, managers):
        """
        Update manager list on screen.

        :param managers: List of tuples (username, email)
        :return: None
        """
        self.list.DeleteAllItems()

        for username, email in managers:
            self.list.Append([username, "********", email])

    def load_managers_from_db(self):
        """
        Ask DB for all managers.

        :return: None
        """
        self.list.DeleteAllItems()
        msg2send = serverProtocol.Build_get_all_managers_msg()
        self.db_comm.send_msg(msg2send)

    def get_selected_username(self):
        """
        Return selected manager username or None.

        :return: Username string or None
        """
        selected = self.list.GetFirstSelected()

        if selected == -1:
            wx.MessageBox("Please select a manager from the list", "Error", wx.OK | wx.ICON_ERROR)
            return None

        return self.list.GetItemText(selected, 0)

    def on_add(self, event):
        """
        Add manager account with username, password and email.

        :param event: wx event
        :return: None
        """
        dlg_user = wx.TextEntryDialog(self, "Enter manager username:", "Step 1 of 3")
        if dlg_user.ShowModal() != wx.ID_OK:
            dlg_user.Destroy()
            return

        username = dlg_user.GetValue().strip()
        dlg_user.Destroy()

        dlg_pass = wx.TextEntryDialog(self, "Enter manager password:", "Step 2 of 3")
        if dlg_pass.ShowModal() != wx.ID_OK:
            dlg_pass.Destroy()
            return

        password = dlg_pass.GetValue().strip()
        dlg_pass.Destroy()

        dlg_email = wx.TextEntryDialog(self, "Enter manager email:", "Step 3 of 3")
        if dlg_email.ShowModal() != wx.ID_OK:
            dlg_email.Destroy()
            return

        email = dlg_email.GetValue().strip()
        dlg_email.Destroy()

        if not username or not password or not email:
            wx.MessageBox("All fields are required.", "Error", wx.OK | wx.ICON_WARNING)
            return

        msg2send = serverProtocol.Build_add_manager_msg(username, password, email)
        self.db_comm.send_msg(msg2send)
        self.load_managers_from_db()

    def on_delete(self, event):
        """
        Delete selected manager account.

        :param event: wx event
        :return: None
        """
        username = self.get_selected_username()
        if not username:
            return

        confirm = wx.MessageDialog(
            self,
            f"Are you sure you want to delete manager '{username}'?",
            "Confirm Deletion",
            wx.YES_NO | wx.ICON_QUESTION
        )

        if confirm.ShowModal() == wx.ID_YES:
            msg2send = serverProtocol.Build_delete_manager_msg(username)
            self.db_comm.send_msg(msg2send)
            self.load_managers_from_db()

        confirm.Destroy()

    def on_update_password(self, event):
        """
        Update selected manager password.

        :param event: wx event
        :return: None
        """
        username = self.get_selected_username()
        if not username:
            return

        dlg = wx.TextEntryDialog(self, f"Enter new password for '{username}':", "Update Password")
        if dlg.ShowModal() == wx.ID_OK:
            new_password = dlg.GetValue().strip()
            dlg.Destroy()

            if not new_password:
                wx.MessageBox("Password cannot be empty.", "Error", wx.OK | wx.ICON_ERROR)
                return

            msg2send = serverProtocol.Build_update_manager_password_msg(username, new_password)
            self.db_comm.send_msg(msg2send)
            self.load_managers_from_db()
        else:
            dlg.Destroy()

    def on_update_email(self, event):
        """
        Update selected manager email.

        :param event: wx event
        :return: None
        """
        username = self.get_selected_username()
        if not username:
            return

        dlg = wx.TextEntryDialog(self, f"Enter new email for '{username}':", "Update Email")
        if dlg.ShowModal() == wx.ID_OK:
            new_email = dlg.GetValue().strip()
            dlg.Destroy()

            if not new_email:
                wx.MessageBox("Email cannot be empty.", "Error", wx.OK | wx.ICON_ERROR)
                return

            msg2send = serverProtocol.Build_update_manager_email_msg(username, new_email)
            self.db_comm.send_msg(msg2send)
            self.load_managers_from_db()
        else:
            dlg.Destroy()


class MonitorPanel(scrolled.ScrolledPanel):
    """
    This tab shows the connected computers in real time.
    """

    def __init__(self, comm, db_comm, parent):
        """
        Create the live monitor panel.

        :param comm: Communication object to clients
        :param db_comm: Communication object to DB
        :param parent: Parent window
        :return: None
        """
        self.comm = comm
        self.db_comm = db_comm

        super().__init__(parent)

        # WrapSizer puts computer icons one after another.
        self.sizer = wx.WrapSizer(wx.HORIZONTAL)
        self.SetSizer(self.sizer)
        self.SetupScrolling()

        # Save computer MAC by IP.
        self.computers = {}  # ip -> mac

        # Save the widget panel of each connected MAC.
        self.connected_devices = {}

        pub.subscribe(self.add_computer_icon, "client_connect")
        pub.subscribe(self.remove_computer, "client_disconnect")
        pub.subscribe(self.get_computers, "all_computers")

        # Save which computer windows are already open.
        self.active_panels = []

        # Ask serverLogic to resend client_connect for any
        # computers that connected before the GUI was ready.
        wx.CallAfter(pub.sendMessage, "gui_ready")

    def get_computers(self, computers):
        """
        Placeholder function.

        :param computers: List of computers
        :return: None
        """
        for computer in computers:
            pass

    def add_computer_icon(self, mac, ip):
        """
        Add one connected computer to the screen.

        :param mac: Computer MAC
        :param ip: Computer IP
        :return: None
        """
        print("in gui - add computer ---------------------", mac)
        self.computers[ip] = mac

        # Small panel for one computer.
        comp_container = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)

        # System icon for a computer.
        bmp = wx.ArtProvider.GetBitmap(wx.ART_HARDDISK, wx.ART_OTHER, (64, 64))

        # Clickable image button.
        img_btn = wx.BitmapButton(comp_container, bitmap=bmp)
        img_btn.Bind(wx.EVT_BUTTON, lambda evt: self.show_details(mac, ip))
        img_btn.Bind(wx.EVT_RIGHT_DOWN, lambda evt: self.on_computer_right_click(evt, mac, ip))
        img_btn.Bind(wx.EVT_BUTTON, lambda evt: self.show_details(mac, ip))

        # Label under the icon.
        lbl = wx.StaticText(comp_container, label=mac)

        vbox.Add(img_btn, 0, wx.CENTER)
        vbox.Add(lbl, 0, wx.CENTER | wx.TOP, 5)

        comp_container.SetSizer(vbox)

        # Add this small panel to the main layout.
        self.sizer.Add(comp_container, 0, wx.ALL, 20)

        self.connected_devices[mac] = comp_container

        self.Layout()
        self.SetupScrolling()

    def on_computer_right_click(self, event, mac, ip):
        """
        Open right-click menu for one connected computer.

        :param event: wx event
        :param mac: Computer MAC
        :param ip: Computer IP
        :return: None
        """
        self.selected_mac = mac
        self.selected_ip = ip

        menu = wx.Menu()
        close_item = menu.Append(wx.ID_ANY, f"Shutdown Computer ({mac})")

        self.Bind(wx.EVT_MENU, self.on_close_computer, close_item)

        self.PopupMenu(menu)
        menu.Destroy()

    def on_close_computer(self, event):
        """
        Send shutdown request to the selected computer.

        :param event: wx event
        :return: None
        """
        confirm = wx.MessageDialog(
            self,
            f"Are you sure you want to shutdown {self.selected_mac}?",
            "Confirm Shutdown",
            wx.YES_NO | wx.ICON_QUESTION
        )

        if confirm.ShowModal() != wx.ID_YES:
            confirm.Destroy()
            return

        confirm.Destroy()

        msg = serverProtocol.Build_close_computer()
        self.comm.send_msg(self.selected_ip, msg)

        wx.MessageBox(
            f"Shutdown command sent to {self.selected_mac}",
            "Success",
            wx.OK | wx.ICON_INFORMATION
        )

        if self.selected_mac in self.active_panels:
            self.active_panels.remove(self.selected_mac)

    def remove_computer(self, ip):
        """
        Remove disconnected computer by IP.

        :param ip: Computer IP
        :return: None
        """
        print("gui in remove computer ", ip)

        if ip in self.computers:
            mac = self.computers[ip]
            del self.computers[ip]
            self.remove_computer_icon(mac)

    def remove_computer_icon(self, mac):
        """
        Remove computer icon by MAC.

        :param mac: Computer MAC
        :return: None
        """
        print("gui in remove computer icon ", mac)

        if mac in self.connected_devices:
            container = self.connected_devices[mac]

            # Remove from layout and destroy the widget.
            self.sizer.Detach(container)
            container.Destroy()

            del self.connected_devices[mac]

            self.Layout()
            self.SetupScrolling()

    def show_details(self, mac, ip):
        """
        Open the task manager window for one computer.

        :param mac: Computer MAC
        :param ip: Computer IP
        :return: None
        """
        if not mac in self.active_panels:
            server_taskManager.TaskManagerFrame(self.comm, self.db_comm, mac, ip, self.active_panels)
            self.active_panels.append(mac)


class BannedProcessesFrame(wx.Frame):
    """
    Window that shows and manages banned processes of one computer.
    """

    def __init__(self, comm, db_comm, mac, ip):
        """
        Create the banned processes window.

        :param comm: Communication object to clients
        :param db_comm: Communication object to DB
        :param mac: Computer MAC
        :param ip: Computer IP
        :return: None
        """
        super().__init__(parent=None, title=f"Banned Processes", size=(500, 400))

        self.comm = comm
        self.db_comm = db_comm
        self.mac = mac
        self.ip = ip
        self.selected_process = None

        panel = wx.Panel(self)
        sizer = wx.BoxSizer(wx.VERTICAL)

        title = wx.StaticText(panel, label=f"Banned Processes List - {mac}")
        font = title.GetFont()
        font.PointSize += 2
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        title.SetFont(font)

        # List of banned process names.
        self.list_ctrl = wx.ListCtrl(
            panel,
            style=wx.LC_REPORT | wx.BORDER_NONE | wx.LC_NO_HEADER
        )
        self.list_ctrl.InsertColumn(0, "Process Name", width=250)

        add_btn = wx.Button(panel, label="Add Banned Process")
        add_btn.Bind(wx.EVT_BUTTON, self.on_add_banned)

        delete_btn = wx.Button(panel, label="Delete Banned Process")
        delete_btn.Bind(wx.EVT_BUTTON, self.on_delete_banned_by_name)

        sizer.Add(title, 0, wx.ALL | wx.CENTER, 10)
        sizer.Add(self.list_ctrl, 1, wx.ALL | wx.EXPAND, 10)
        sizer.Add(add_btn, 0, wx.ALL | wx.CENTER, 5)
        sizer.Add(delete_btn, 0, wx.ALL | wx.CENTER, 5)

        panel.SetSizer(sizer)

        # Listen for banned-process updates of this MAC.
        pub.subscribe(self.load_banned_processes, f"load_banned_processes_{self.mac}")

        self.ask_banned_processes()
        self.Centre()

    def ask_banned_processes(self):
        """
        Ask DB for the banned process list of this computer.

        :return: None
        """
        msg = serverProtocol.Build_get_all_banned_proccess_msg(self.mac)
        self.db_comm.send_msg(msg)

    def load_banned_processes(self, banned):
        """
        Show the banned process list on screen.

        :param banned: List of process names
        :return: None
        """
        print("in load banned in gui")

        self.list_ctrl.DeleteAllItems()
        print(banned)

        for ind in range(len(banned)):
            self.list_ctrl.InsertItem(ind, banned[ind])

    def on_add_banned(self, event):
        """
        Add a banned process by name.

        :param event: wx event
        :return: None
        """
        dlg = wx.TextEntryDialog(self, "Enter process name to ban:", "Add Banned Process")

        if dlg.ShowModal() == wx.ID_OK:
            process_name = dlg.GetValue().strip()
            dlg.Destroy()

            if not process_name:
                wx.MessageBox("You must enter a process name.", "Error", wx.OK | wx.ICON_ERROR)
                return

            try:
                msg = serverProtocol.Build_add_banned_process_msg(self.mac, process_name)
                self.db_comm.send_msg(msg)

                wx.MessageBox("Process added to banned list", "Success", wx.OK | wx.ICON_INFORMATION)
                self.ask_banned_processes()

            except Exception as e:
                wx.MessageBox(
                    f"Error adding process:\n{str(e)}",
                    "Error",
                    wx.OK | wx.ICON_ERROR
                )
        else:
            dlg.Destroy()

    def on_delete_banned_by_name(self, event):
        """
        Delete a banned process by name.

        :param event: wx event
        :return: None
        """
        dlg = wx.TextEntryDialog(self, "Enter process name to delete:", "Delete Banned Process")

        if dlg.ShowModal() == wx.ID_OK:
            process_name = dlg.GetValue().strip()
            dlg.Destroy()

            if not process_name:
                wx.MessageBox("You must enter a process name.", "Error", wx.OK | wx.ICON_ERROR)
                return

            try:
                msg2send = serverProtocol.Build_del_banned_process_msg(self.mac, process_name)
                self.db_comm.send_msg(msg2send)

                wx.MessageBox(
                    f"{process_name} removed from list",
                    "Success",
                    wx.OK | wx.ICON_INFORMATION
                )

                self.ask_banned_processes()

            except Exception as e:
                wx.MessageBox(
                    f"Error deleting:\n{str(e)}",
                    "Error",
                    wx.OK | wx.ICON_ERROR
                )
        else:
            dlg.Destroy()


if __name__ == '__main__':
    """
    Simple test run for the GUI file.

    :return: None
    """
    app = wx.App()
    login = LoginFrame()
    login.Show()
    app.MainLoop()