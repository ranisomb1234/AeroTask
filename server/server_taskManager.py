# This file is the task manager window on the server side.

import webbrowser

# pubsub is used to update the GUI from server logic.
from pubsub import pub

import wx

# Both imports are kept because this is how the project is already written.
from server import serverProtocol
import serverProtocol


class SetLimitsDialog(wx.Dialog):
    """
    Small dialog for changing limits of one remote computer.
    """

    def __init__(self, parent, cpu, memory, disk, network):
        """
        Create the limits dialog.

        :param parent: Parent window
        :param cpu: Current CPU limit
        :param memory: Current memory limit
        :param disk: Current disk limit
        :param network: Current network limit
        :return: None
        """
        super().__init__(parent, title="Set Limits", size=(340, 300))

        panel = wx.Panel(self)
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        grid = wx.FlexGridSizer(4, 2, 10, 10)

        self.cpu_txt = wx.TextCtrl(panel, value=str(cpu))
        self.memory_txt = wx.TextCtrl(panel, value=str(memory))
        self.disk_txt = wx.TextCtrl(panel, value=str(disk))
        self.network_txt = wx.TextCtrl(panel, value=str(network))

        grid.Add(wx.StaticText(panel, label="CPU (%)"), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.cpu_txt, 1, wx.EXPAND)

        grid.Add(wx.StaticText(panel, label="Memory (MB)"), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.memory_txt, 1, wx.EXPAND)

        grid.Add(wx.StaticText(panel, label="Disk (MB)"), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.disk_txt, 1, wx.EXPAND)

        grid.Add(wx.StaticText(panel, label="Network"), 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.network_txt, 1, wx.EXPAND)

        grid.AddGrowableCol(1, 1)

        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        ok_btn = wx.Button(panel, wx.ID_OK, "OK")
        cancel_btn = wx.Button(panel, wx.ID_CANCEL, "Cancel")

        btn_sizer.AddStretchSpacer()
        btn_sizer.Add(ok_btn, 0, wx.RIGHT, 10)
        btn_sizer.Add(cancel_btn, 0)
        btn_sizer.AddStretchSpacer()

        main_sizer.Add(grid, 1, wx.ALL | wx.EXPAND, 15)
        main_sizer.Add(btn_sizer, 0, wx.ALL | wx.EXPAND, 10)

        panel.SetSizer(main_sizer)
        self.Centre()

    def get_limits(self):
        """
        Return the 4 values that the user entered.

        :return: Tuple of 4 limits
        """
        return (
            self.cpu_txt.GetValue().strip(),
            self.memory_txt.GetValue().strip(),
            self.disk_txt.GetValue().strip(),
            self.network_txt.GetValue().strip()
        )


class TaskManagerFrame(wx.Frame):
    """
    Remote task manager window for one connected computer.
    """

    def __init__(self, comm, commDB, mac, ip, current_state_list):
        """
        Create the server task manager window.

        :param comm: Communication with client
        :param commDB: Communication with DB
        :param mac: Computer MAC
        :param ip: Computer IP
        :param current_state_list: List of opened monitor windows
        :return: None
        """
        super().__init__(parent=None, title="Task Manager", size=(950, 560))

        self.ip = ip
        self.mac = mac
        self.comm = comm
        self.commDB = commDB
        self.current_state_list = current_state_list

        panel = wx.Panel(self)
        main_sizer = wx.BoxSizer(wx.VERTICAL)

        self.Bind(wx.EVT_CLOSE, self.onClose)

        # Current limits used for painting and sending.
        self.current_cpu_limit = "100"
        self.current_memory_limit = "10000"
        self.current_disk_limit = "10000"
        self.current_network_limit = "100"

        # Limits shown in the server label.
        self.server_cpu_limit = "100"
        self.server_memory_limit = "10000"
        self.server_disk_limit = "10000"
        self.server_network_limit = "100"

        # Table sort settings.
        self.sort_col = 2
        self.sort_reverse = True

        # Save last process list so refresh can reuse it.
        self.last_process_list = []

        title = wx.StaticText(panel, label=f"{self.mac} - process")
        title_font = wx.Font(16, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)

        self.limits_label = wx.StaticText(
            panel,
            label="Server limits -> CPU: 100% | Memory: 100 MB | Disk: 100 MB | Network: 100"
        )

        self.list_ctrl = wx.ListCtrl(panel, style=wx.LC_REPORT | wx.BORDER_SUNKEN)
        self.list_ctrl.InsertColumn(0, 'PID', width=70)
        self.list_ctrl.InsertColumn(1, 'Name', width=220)
        self.list_ctrl.InsertColumn(2, 'CPU (%)', width=90)
        self.list_ctrl.InsertColumn(3, 'Memory (MB)', width=100)
        self.list_ctrl.InsertColumn(4, 'Disk (MB)', width=110)
        self.list_ctrl.InsertColumn(5, 'Network', width=100)

        self.list_ctrl.Bind(wx.EVT_LIST_ITEM_RIGHT_CLICK, self.on_right_click)
        self.list_ctrl.Bind(wx.EVT_LIST_COL_CLICK, self.on_col_click)

        button_sizer = wx.BoxSizer(wx.HORIZONTAL)
        self.set_limits_btn = wx.Button(panel, label="Set Limits")
        self.refresh_btn = wx.Button(panel, label="Refresh")

        button_sizer.Add(self.set_limits_btn, 0, wx.RIGHT, 10)
        button_sizer.Add(self.refresh_btn, 0, wx.RIGHT, 10)

        main_sizer.Add(title, 0, wx.ALL, 10)
        main_sizer.Add(self.limits_label, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        main_sizer.Add(self.list_ctrl, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        main_sizer.Add(button_sizer, 0, wx.ALL | wx.ALIGN_RIGHT, 10)

        panel.SetSizer(main_sizer)

        self.refresh_btn.Bind(wx.EVT_BUTTON, self.update_processes)
        self.set_limits_btn.Bind(wx.EVT_BUTTON, self.on_set_limits)

        self.update_limits_label()
        self.update_processes(None)

        self.Centre()
        self.Show()

        pub.subscribe(self.on_client_limit_update, f"update_limit-{self.mac}")
        pub.subscribe(self.update_processes, f"update_process-{self.mac}")

    def on_client_limit_update(self, data):
        """
        Update the label when a client sends a new limit.

        :param data: Tuple of hardware code and limit
        :return: None
        """
        try:
            hw_code, limit = data
            limit = str(limit)

            if hw_code == "1":
                self.server_cpu_limit = limit
            elif hw_code == "2":
                self.server_memory_limit = limit
            elif hw_code == "3":
                self.server_disk_limit = limit
            elif hw_code == "4":
                self.server_network_limit = limit

            self.update_limits_label()
        except Exception as e:
            print(f"on_limit_update error: {e}")

    def onClose(self, event):
        """
        Remove this computer window from the opened windows list.

        :param event: wx event
        :return: None
        """
        if self.mac in self.current_state_list:
            self.current_state_list.remove(self.mac)

        self.Destroy()

    def update_limits_label(self):
        """
        Update the label that shows current server limits.

        :return: None
        """
        self.limits_label.SetLabel(
            f"Server limits -> CPU: {self.server_cpu_limit}% | "
            f"Memory: {self.server_memory_limit} MB | "
            f"Disk: {self.server_disk_limit} MB | "
            f"Network: {self.server_network_limit}"
        )

    def send_limits_to_client(self):
        """
        Send all current limits to the connected client.

        :return: None
        """
        try:
            msg_cpu = serverProtocol.Build_CPU_msg(self.current_cpu_limit)
            msg_memory = serverProtocol.Build_Memory_msg(self.current_memory_limit)
            msg_disk = serverProtocol.Build_Disk_msg(self.current_disk_limit)
            msg_network = serverProtocol.Build_network_msg(self.current_network_limit)

            self.comm.send_msg(self.ip, msg_cpu)
            self.comm.send_msg(self.ip, msg_memory)
            self.comm.send_msg(self.ip, msg_disk)
            self.comm.send_msg(self.ip, msg_network)
        except Exception as e:
            print(f"failed sending limits to client: {e}")

    def save_limits_to_db(self):
        """
        Save all current limits to DB.

        :return: None
        """
        try:
            msg_cpu = serverProtocol.Build_manager_change_limit_msg("1", self.mac, self.current_cpu_limit)
            msg_memory = serverProtocol.Build_manager_change_limit_msg("2", self.mac, self.current_memory_limit)
            msg_disk = serverProtocol.Build_manager_change_limit_msg("3", self.mac, self.current_disk_limit)
            msg_network = serverProtocol.Build_manager_change_limit_msg("4", self.mac, self.current_network_limit)

            self.commDB.send_msg(msg_cpu)
            self.commDB.send_msg(msg_memory)
            self.commDB.send_msg(msg_disk)
            self.commDB.send_msg(msg_network)
        except Exception as e:
            print(f"failed saving limits to db: {e}")

    def on_set_limits(self, event):
        """
        Open the limit dialog, validate input,
        save to DB, send to client and repaint the table.

        :param event: wx event
        :return: None
        """
        dlg = SetLimitsDialog(
            self,
            self.current_cpu_limit,
            self.current_memory_limit,
            self.current_disk_limit,
            self.current_network_limit
        )

        if dlg.ShowModal() == wx.ID_OK:
            cpu, memory, disk, network = dlg.get_limits()

            try:
                cpu_limit = float(cpu)
                memory_limit = float(memory)
                disk_limit = float(disk)
                network_limit = float(network)
            except ValueError:
                wx.MessageBox("All limits must be numeric values.", "Invalid Input", wx.OK | wx.ICON_ERROR)
                dlg.Destroy()
                return

            if cpu_limit < 0 or memory_limit < 0 or disk_limit < 0 or network_limit < 0:
                wx.MessageBox("Limits must be positive.", "Invalid Input", wx.OK | wx.ICON_ERROR)
                dlg.Destroy()
                return

            if cpu_limit > 100:
                wx.MessageBox("CPU limit cannot be greater than 100%.", "Invalid Input", wx.OK | wx.ICON_ERROR)
                dlg.Destroy()
                return

            self.current_cpu_limit = str(cpu_limit)
            self.current_memory_limit = str(memory_limit)
            self.current_disk_limit = str(disk_limit)
            self.current_network_limit = str(network_limit)

            # Also update the shown server labels.
            self.server_cpu_limit = self.current_cpu_limit
            self.server_memory_limit = self.current_memory_limit
            self.server_disk_limit = self.current_disk_limit
            self.server_network_limit = self.current_network_limit

            self.update_limits_label()

            # Save in DB.
            self.save_limits_to_db()

            # Send to the client.
            self.send_limits_to_client()

            # Repaint rows.
            self.update_processes(None)

        dlg.Destroy()

    def on_col_click(self, event):
        """
        Sort table by clicked column.

        :param event: wx event
        :return: None
        """
        clicked_col = event.GetColumn()

        if self.sort_col == clicked_col:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_col = clicked_col
            self.sort_reverse = True

        self.update_processes(None)

    def on_right_click(self, event):
        """
        Open right-click menu on selected process.

        :param event: wx event
        :return: None
        """
        self.selected_index = event.GetIndex()
        self.selected_pid = int(self.list_ctrl.GetItemText(self.selected_index, 0))
        self.selected_name = self.list_ctrl.GetItemText(self.selected_index, 1)

        menu = wx.Menu()
        kill_item = menu.Append(wx.ID_ANY, f"End Process ({self.selected_name})")
        search_item = menu.Append(wx.ID_ANY, "Search Information on Google")

        self.Bind(wx.EVT_MENU, self.on_kill_process, kill_item)
        self.Bind(wx.EVT_MENU, self.on_search_process, search_item)

        self.PopupMenu(menu)
        menu.Destroy()

    def on_kill_process(self, event):
        """
        Send a kill-process message to the remote client.

        :param event: wx event
        :return: None
        """
        msg2send = serverProtocol.Build_Close_process_msg(self.selected_pid)
        self.comm.send_msg(self.ip, msg2send)

    def on_search_process(self, event):
        """
        Search selected process on Google.

        :param event: wx event
        :return: None
        """
        webbrowser.open(f"https://www.google.com/search?q=what+is+process+{self.selected_name}")

    def process_exceeds_limits(self, item):
        """
        Check if a process is over the current limits.

        :param item: One process row
        :return: True or False
        """
        cpu_val = float(item[2])
        memory_val = float(item[3])
        disk_val = float(item[4])
        network_val = float(item[5])

        return (
            cpu_val > float(self.current_cpu_limit) or
            memory_val > float(self.current_memory_limit) or
            disk_val > float(self.current_disk_limit) or
            network_val > float(self.current_network_limit)
        )

    def update_processes(self, process_list):
        """
        Refresh the process table using the last data we got from client.

        :param process_list: List of processes or wx event or None
        :return: None
        """
        if self.list_ctrl.GetSelectedItemCount() > 0 and wx.GetMouseState().RightIsDown():
            return

        if isinstance(process_list, list):
            self.last_process_list = process_list
        elif process_list is None or isinstance(process_list, wx.CommandEvent):
            process_list = self.last_process_list

        all_procs = process_list if isinstance(process_list, list) else []

        try:
            all_procs = list(all_procs)
            all_procs.sort(key=lambda x: x[self.sort_col], reverse=self.sort_reverse)
            self.list_ctrl.DeleteAllItems()

            for item in all_procs:
                row_index = self.list_ctrl.Append([str(value) for value in item])

                if self.process_exceeds_limits(item):
                    self.list_ctrl.SetItemBackgroundColour(row_index, wx.Colour(255, 210, 210))
                    self.list_ctrl.SetItemTextColour(row_index, wx.BLACK)
        except Exception as e:
            print("in update process ", e)