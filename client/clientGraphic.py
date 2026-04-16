# This is the main client GUI file.

import wx
import psutil
import webbrowser

# Empty is used when reading from queue without waiting.
from queue import Empty

# Client protocol is used for building messages.
from client import clientProtocol

# pubsub is used for GUI events.
from pubsub import pub


class SetLimitsDialog(wx.Dialog):
    """
    Small dialog window for changing local paint limits.
    """

    def __init__(
        self,
        parent,
        current_cpu="100",
        current_memory="100",
        current_disk="100",
        current_network="100"
    ):
        """
        Create the limits dialog.

        :param parent: Parent window
        :param current_cpu: Current CPU limit
        :param current_memory: Current memory limit
        :param current_disk: Current disk limit
        :param current_network: Current network limit
        :return: None
        """
        super().__init__(parent, title="Set Limits", size=(340, 300))

        panel = wx.Panel(self)
        main_sizer = wx.BoxSizer(wx.VERTICAL)
        grid = wx.FlexGridSizer(4, 2, 10, 10)

        # Input boxes for the 4 limits.
        self.cpu_txt = wx.TextCtrl(panel, value=str(current_cpu))
        self.memory_txt = wx.TextCtrl(panel, value=str(current_memory))
        self.disk_txt = wx.TextCtrl(panel, value=str(current_disk))
        self.network_txt = wx.TextCtrl(panel, value=str(current_network))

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
        Return the values that the user entered.

        :return: Dictionary with 4 limits
        """
        return {
            "cpu": self.cpu_txt.GetValue().strip(),
            "memory": self.memory_txt.GetValue().strip(),
            "disk": self.disk_txt.GetValue().strip(),
            "network": self.network_txt.GetValue().strip()
        }


class TaskManagerFrame(wx.Frame):
    """
    Main client task manager window.
    """

    def __init__(self, comm, commDB, mac, fromServerQ):
        """
        Create the client task manager window.

        :param comm: Communication with main server
        :param commDB: Communication with DB server
        :param mac: Client MAC
        :param fromServerQ: Queue of limits that came from server
        :return: None
        """
        super().__init__(parent=None, title="Task Manager", size=(950, 560))

        self.mac = mac
        self.comm = comm
        self.commDB = commDB
        self.fromServerQ = fromServerQ

        panel = wx.Panel(self)
        main_sizer = wx.BoxSizer(wx.VERTICAL)

        # These are the current limits used for painting rows.
        self.current_cpu_limit = "100"
        self.current_memory_limit = "10000"
        self.current_disk_limit = "10000"
        self.current_network_limit = "100"

        # These are the last limits that came from the server.
        self.server_cpu_limit = "100"
        self.server_memory_limit = "10000"
        self.server_disk_limit = "10000"
        self.server_network_limit = "100"

        # Default sort = CPU descending.
        self.sort_col = 2
        self.sort_reverse = True

        title = wx.StaticText(panel, label=f"My processes")
        title_font = wx.Font(16, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD)
        title.SetFont(title_font)

        self.limits_label = wx.StaticText(
            panel,
            label="Server limits -> CPU: 100% | Memory: 10000 MB | Disk: 10000 MB | Network: 100"
        )

        self.paint_limits_label = wx.StaticText(
            panel,
            label="Paint limits -> CPU: 100% | Memory: 10000 MB | Disk: 10000 MB | Network: 100"
        )

        # Main process list.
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

        self.set_limits_btn.SetToolTip("Set local paint limits and send them to the DB server.")
        self.refresh_btn.SetToolTip("Refresh the process list immediately.")

        button_sizer.Add(self.set_limits_btn, 0, wx.RIGHT, 10)
        button_sizer.Add(self.refresh_btn, 0)

        main_sizer.Add(title, 0, wx.ALL, 10)
        main_sizer.Add(self.limits_label, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        main_sizer.Add(self.paint_limits_label, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        main_sizer.Add(self.list_ctrl, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        main_sizer.Add(button_sizer, 0, wx.ALL | wx.ALIGN_RIGHT, 10)

        panel.SetSizer(main_sizer)

        self.refresh_btn.Bind(wx.EVT_BUTTON, self.update_processes)
        self.set_limits_btn.Bind(wx.EVT_BUTTON, self.on_set_limits)

        # Timer refreshes queue + process list every 5 seconds.
        self.timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self.on_timer, self.timer)
        self.timer.Start(5000)

        self.update_limits_from_server_queue()
        self.update_limits_label()
        self.update_paint_limits_label()
        self.update_processes(None)

        self.Centre()
        self.Show()

        pub.subscribe(self.on_kill_process, "kill_process")

    def on_timer(self, event):
        """
        Handle timer refresh.

        :param event: wx event
        :return: None
        """
        self.update_limits_from_server_queue()
        self.update_processes(None)

    def update_limits_from_server_queue(self):
        """
        Read all waiting server limit messages from the queue.

        :return: None
        """
        changed_current = False

        try:
            while True:
                item = self.fromServerQ.get_nowait()

                if not isinstance(item, tuple) or len(item) != 2:
                    continue

                limit_type, value = item
                value = str(value)

                if limit_type == "cpu":
                    self.server_cpu_limit = value
                    if float(self.current_cpu_limit) > float(self.server_cpu_limit):
                        self.current_cpu_limit = value
                        changed_current = True

                elif limit_type == "memory":
                    self.server_memory_limit = value
                    if float(self.current_memory_limit) > float(self.server_memory_limit):
                        self.current_memory_limit = value
                        changed_current = True

                elif limit_type == "disk":
                    self.server_disk_limit = value
                    if float(self.current_disk_limit) > float(self.server_disk_limit):
                        self.current_disk_limit = value
                        changed_current = True

                elif limit_type == "network":
                    self.server_network_limit = value
                    if float(self.current_network_limit) > float(self.server_network_limit):
                        self.current_network_limit = value
                        changed_current = True

        except Empty:
            pass

        self.update_limits_label()
        self.update_paint_limits_label()

        if changed_current:
            self.update_processes(None)

    def update_limits_label(self):
        """
        Update the label that shows server limits.

        :return: None
        """
        self.limits_label.SetLabel(
            f"Server limits -> "
            f"CPU: {self.server_cpu_limit}% | "
            f"Memory: {self.server_memory_limit} MB | "
            f"Disk: {self.server_disk_limit} MB | "
            f"Network: {self.server_network_limit}"
        )

    def update_paint_limits_label(self):
        """
        Update the label that shows current paint limits.

        :return: None
        """
        self.paint_limits_label.SetLabel(
            f"Paint limits -> "
            f"CPU: {self.current_cpu_limit}% | "
            f"Memory: {self.current_memory_limit} MB | "
            f"Disk: {self.current_disk_limit} MB | "
            f"Network: {self.current_network_limit}"
        )

    def process_exceeds_limits(self, item):
        """
        Check if one process is over the current paint limits.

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

    def on_set_limits(self, event):
        """
        Open the local limits dialog and send new limits to server and DB.

        :param event: wx event
        :return: None
        """
        dialog = SetLimitsDialog(
            self,
            current_cpu=self.current_cpu_limit,
            current_memory=self.current_memory_limit,
            current_disk=self.current_disk_limit,
            current_network=self.current_network_limit
        )

        if dialog.ShowModal() == wx.ID_OK:
            limits = dialog.get_limits()

            try:
                cpu_limit = float(limits["cpu"])
                memory_limit = float(limits["memory"])
                disk_limit = float(limits["disk"])
                network_limit = float(limits["network"])
            except ValueError:
                wx.MessageBox("All limits must be numbers.", "Error", wx.OK | wx.ICON_ERROR)
                dialog.Destroy()
                return

            if cpu_limit < 0 or memory_limit < 0 or disk_limit < 0 or network_limit < 0:
                wx.MessageBox("Limits must be positive.", "Error", wx.OK | wx.ICON_ERROR)
                dialog.Destroy()
                return

            if cpu_limit > 100:
                wx.MessageBox("CPU limit cannot be greater than 100%.", "Error", wx.OK | wx.ICON_ERROR)
                dialog.Destroy()
                return

            if cpu_limit > float(self.server_cpu_limit):
                wx.MessageBox(
                    f"CPU limit cannot be greater than server limit ({self.server_cpu_limit}%).",
                    "Error",
                    wx.OK | wx.ICON_ERROR
                )
                dialog.Destroy()
                return

            if memory_limit > float(self.server_memory_limit):
                wx.MessageBox(
                    f"Memory limit cannot be greater than server limit ({self.server_memory_limit} MB).",
                    "Error",
                    wx.OK | wx.ICON_ERROR
                )
                dialog.Destroy()
                return

            if disk_limit > float(self.server_disk_limit):
                wx.MessageBox(
                    f"Disk limit cannot be greater than server limit ({self.server_disk_limit} MB).",
                    "Error",
                    wx.OK | wx.ICON_ERROR
                )
                dialog.Destroy()
                return

            if network_limit > float(self.server_network_limit):
                wx.MessageBox(
                    f"Network limit cannot be greater than server limit ({self.server_network_limit}).",
                    "Error",
                    wx.OK | wx.ICON_ERROR
                )
                dialog.Destroy()
                return

            self.current_cpu_limit = str(cpu_limit)
            self.current_memory_limit = str(memory_limit)
            self.current_disk_limit = str(disk_limit)
            self.current_network_limit = str(network_limit)

            self.update_paint_limits_label()
            self.update_processes(None)

            # Build one message for each hardware type.
            msg_cpu = clientProtocol.Build_change_limit_msg("1", self.mac, self.current_cpu_limit)
            msg_memory = clientProtocol.Build_change_limit_msg("2", self.mac, self.current_memory_limit)
            msg_disk = clientProtocol.Build_change_limit_msg("3", self.mac, self.current_disk_limit)
            msg_network = clientProtocol.Build_change_limit_msg("4", self.mac, self.current_network_limit)


            # Send to DB server.
            self.commDB.send_msg(msg_cpu)
            self.commDB.send_msg(msg_memory)
            self.commDB.send_msg(msg_disk)
            self.commDB.send_msg(msg_network)

            wx.MessageBox("Limits sent to server and DB successfully.", "Success", wx.OK | wx.ICON_INFORMATION)

        dialog.Destroy()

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
        Open right-click menu for selected process.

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
        Close the selected process on this computer.

        :param event: wx event
        :return: None
        """
        try:
            psutil.Process(self.selected_pid).terminate()
            wx.CallLater(500, self.update_processes, None)
        except Exception as e:
            wx.MessageBox(f"Cannot close process: {str(e)}", "Error", wx.OK | wx.ICON_ERROR)

    def on_search_process(self, event):
        """
        Search the selected process on Google.

        :param event: wx event
        :return: None
        """
        webbrowser.open(f"https://www.google.com/search?q=what+is+process+{self.selected_name}")

    def on_end_task(self, event):
        """
        Close the selected task from the selected row.

        :param event: wx event
        :return: None
        """
        selected_index = self.list_ctrl.GetFirstSelected()

        if selected_index == -1:
            wx.MessageBox("Please select a process first.", "Info", wx.OK | wx.ICON_INFORMATION)
            return

        pid = int(self.list_ctrl.GetItemText(selected_index, 0))
        process_name = self.list_ctrl.GetItemText(selected_index, 1)

        try:
            psutil.Process(pid).terminate()
            wx.MessageBox(f"{process_name} was terminated.", "Task Ended", wx.OK | wx.ICON_INFORMATION)
            wx.CallLater(500, self.update_processes, None)
        except Exception as e:
            wx.MessageBox(f"Failed to terminate process: {str(e)}", "Error", wx.OK | wx.ICON_ERROR)

    def update_processes(self, event):
        """
        Rebuild the local process table and send it to the server.

        :param event: wx event or None
        :return: None
        """
        # Do not refresh while right-click menu is active.
        if self.list_ctrl.GetSelectedItemCount() > 0 and wx.GetMouseState().RightIsDown():
            return

        all_procs = []

        # Read process data from psutil.
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info', 'io_counters']):
            try:
                pinfo = proc.info

                # Memory in MB.
                mem_mb = pinfo['memory_info'].rss / (1024 * 1024)

                # Disk read + write in MB.
                io = pinfo['io_counters']
                disk_mb = (io.read_bytes + io.write_bytes) / (1024 * 1024) if io else 0

                network_count = 0

                all_procs.append([
                    pinfo['pid'],
                    pinfo['name'],
                    pinfo['cpu_percent'],
                    round(mem_mb, 2),
                    round(disk_mb, 2),
                    network_count
                ])

            except (psutil.NoSuchProcess, psutil.AccessDenied, AttributeError):
                continue

        # Sort by the selected column.
        all_procs.sort(key=lambda x: x[self.sort_col], reverse=self.sort_reverse)

        self.list_ctrl.DeleteAllItems()

        for item in all_procs:
            index = self.list_ctrl.Append([str(value) for value in item])

            if self.process_exceeds_limits(item):
                self.list_ctrl.SetItemBackgroundColour(index, wx.Colour(255, 210, 210))
                self.list_ctrl.SetItemTextColour(index, wx.BLACK)

        # Send the full process list to the server.
        msg2send = clientProtocol.Build_processes_msg(all_procs)
        self.comm.send_msg(msg2send)