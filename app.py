from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Callable
import random
import time
import tkinter as tk
from tkinter import messagebox, ttk


@dataclass(frozen=True)
class ProcessDefinition:
    name: str
    category: str
    base_cpu: int
    description: str


@dataclass
class ProcessInstance:
    pid: int
    definition: ProcessDefinition
    status: str = "Running"


class MiniOSApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Мини-ОС")
        self.root.geometry("1180x720")
        self.root.minsize(1024, 640)
        self.root.configure(bg="#1d4f91")

        self.process_catalog = [
            ProcessDefinition("Диспетчер задач", "Система", 18, "Список и управление процессами"),
            ProcessDefinition("Монитор системы", "Система", 16, "Отображение загрузки CPU"),
            ProcessDefinition("Журнал событий", "Система", 7, "Логи действий пользователя и системы"),
            ProcessDefinition("Браузер", "Приложение", 11, "Простейший просмотр страницы"),
            ProcessDefinition("Калькулятор", "Приложение", 9, "Базовые арифметические операции"),
            ProcessDefinition("Персонализация", "Система", 6, "Смена фона рабочего стола"),
        ]

        self.users_file = Path(__file__).with_name("users.json")
        self.background_presets = {
            "Классический": {"sky": "#1d4f91", "ground": "#21446b", "sun_1": "#79b4ff", "sun_2": "#5a9eff"},
            "Закат": {"sky": "#8b3f5c", "ground": "#56324b", "sun_1": "#ffb07c", "sun_2": "#ff845c"},
            "Лес": {"sky": "#365f4a", "ground": "#2a4838", "sun_1": "#98d28a", "sun_2": "#6fb976"},
            "Ночь": {"sky": "#18253d", "ground": "#111827", "sun_1": "#5f7cc2", "sun_2": "#324d85"},
        }
        self.users_data = self._load_users()

        self.running_processes: list[ProcessInstance] = []
        self.pid_counter = 1000
        self.cpu_usage = tk.IntVar(value=8)
        self.clock_text = tk.StringVar(value="--:--:--")
        self.summary_text = tk.StringVar(value="Активных процессов: 0")
        self.desktop_selection = tk.StringVar(value="Диспетчер задач")
        self.browser_address = tk.StringVar(value="https://mini-os.local")
        self.calculator_display = tk.StringVar(value="0")
        self.current_user = tk.StringVar(value="Гость")
        self.current_background = tk.StringVar(value="Классический")
        self.current_wallpaper_shape = tk.StringVar(value="Круги")
        self.login_username = tk.StringVar()
        self.login_password = tk.StringVar()
        self.register_username = tk.StringVar()
        self.register_password = tk.StringVar()

        self.desktop_area: tk.Frame | None = None
        self.wallpaper_canvas: tk.Canvas | None = None
        self.auth_overlay: tk.Frame | None = None
        self.start_menu: tk.Frame | None = None
        self.start_menu_visible = False
        self.desktop_icons: dict[str, ttk.Frame] = {}
        self.window_states: dict[str, dict[str, object]] = {}
        self.process_window_keys: dict[str, str] = {}
        self.taskbar_buttons: dict[str, ttk.Button] = {}
        self.window_counter = 0
        self.drag_data = {"key": None, "x": 0, "y": 0}
        self.log_messages: list[str] = []
        self.window_bar: ttk.Frame | None = None
        self.window_maximize_buttons: dict[str, tk.Button] = {}

        self.process_tree: ttk.Treeview | None = None
        self.log_text: tk.Text | None = None
        self.cpu_value_label: ttk.Label | None = None
        self.monitor_processes_label: ttk.Label | None = None
        self.background_status_label: ttk.Label | None = None
        self._configure_style()
        self._build_shell()
        self._seed_initial_state()
        self._show_auth_screen()
        self._update_clock()
        self._schedule_cpu_update()

    def _configure_style(self) -> None:
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("Desktop.TFrame", background="#1d4f92")
        style.configure("Window.TFrame", background="#e7edf4")
        style.configure("Card.TFrame", background="#f8fbff")
        style.configure("Taskbar.TFrame", background="#0f1722")
        style.configure("Taskbar.TLabel", background="#0f1722", foreground="#eff6ff", font=("Segoe UI", 10))
        style.configure("TaskbarWindow.TButton", font=("Segoe UI", 9), padding=(10, 4), background="#253241", foreground="#eff6ff", borderwidth=0)
        style.map("TaskbarWindow.TButton", background=[("active", "#334659")])
        style.configure("DesktopIcon.TFrame", background="#1d4f91")
        style.configure("DesktopIconTitle.TLabel", background="#1d4f91", foreground="#ffffff", font=("Segoe UI", 11))
        style.configure("DesktopGlyph.TLabel", background="#dce9fb", foreground="#18365d", font=("Segoe UI", 17, "bold"), anchor="center")
        style.configure("WindowTitle.TLabel", background="#e7edf4", foreground="#1c2a39", font=("Segoe UI", 13, "bold"))
        style.configure("Info.TLabel", background="#f8fbff", foreground="#233548", font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background="#e7edf4", foreground="#5f7187", font=("Segoe UI", 10))
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 7), background="#2f77ff", foreground="#ffffff", borderwidth=0)
        style.map("Accent.TButton", background=[("active", "#4d8dff")])
        style.configure("Soft.TButton", font=("Segoe UI", 10), padding=(12, 7), background="#d8e4f2", foreground="#1b2b3c", borderwidth=0)
        style.map("Soft.TButton", background=[("active", "#c6d8ef")])
        style.configure("Danger.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 7), background="#d9534f", foreground="#ffffff", borderwidth=0)
        style.map("Danger.TButton", background=[("active", "#c9433f")])
        style.configure("Start.TButton", font=("Segoe UI", 10, "bold"), padding=(14, 6), background="#1d8f4e", foreground="#ffffff", borderwidth=0)
        style.map("Start.TButton", background=[("active", "#23a65a")])
        style.configure(
            "Treeview",
            background="#ffffff",
            fieldbackground="#ffffff",
            foreground="#1d2a38",
            rowheight=28,
            bordercolor="#c7d6e6",
            font=("Segoe UI", 10),
        )
        style.configure("Treeview.Heading", background="#dce7f4", foreground="#243548", font=("Segoe UI", 10, "bold"))
        style.map("Treeview", background=[("selected", "#d7e8ff")], foreground=[("selected", "#173457")])
        style.configure("Horizontal.TProgressbar", troughcolor="#d5dfeb", bordercolor="#d5dfeb", background="#2f77ff", lightcolor="#2f77ff", darkcolor="#2f77ff")

    def _build_shell(self) -> None:
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(0, weight=1)

        desktop = tk.Frame(self.root, bg="#1d4f91")
        desktop.grid(row=0, column=0, sticky="nsew")
        self.desktop_area = desktop
        self.wallpaper_canvas = tk.Canvas(self.desktop_area, bg="#1d4f91", highlightthickness=0, bd=0)
        self.wallpaper_canvas.place(relx=0, rely=0, relwidth=1, relheight=1)
        self._draw_wallpaper()
        self._build_desktop_icons()
        self._build_start_menu()
        self.root.bind("<Button-1>", self._handle_root_click, add="+")

        taskbar = ttk.Frame(self.root, style="Taskbar.TFrame", padding=(12, 8))
        taskbar.grid(row=1, column=0, sticky="ew")
        ttk.Button(taskbar, text="Пуск", style="Start.TButton", command=self.toggle_start_menu).pack(side="left")
        ttk.Label(taskbar, text="Mini-OS Desktop", style="Taskbar.TLabel").pack(side="left", padx=(14, 0))
        self.window_bar = ttk.Frame(taskbar, style="Taskbar.TFrame")
        self.window_bar.pack(side="left", padx=(18, 0))
        ttk.Label(taskbar, textvariable=self.current_user, style="Taskbar.TLabel").pack(side="right", padx=(0, 18))
        ttk.Label(taskbar, textvariable=self.clock_text, style="Taskbar.TLabel").pack(side="right")

    def _draw_wallpaper(self) -> None:
        if self.wallpaper_canvas is None:
            return
        preset = self.background_presets.get(self.current_background.get(), self.background_presets["Классический"])
        self.wallpaper_canvas.delete("all")
        self.wallpaper_canvas.configure(bg=preset["sky"])
        self.wallpaper_canvas.create_rectangle(0, 0, 1800, 1200, fill=preset["sky"], outline="")
        self.wallpaper_canvas.create_rectangle(0, 520, 1800, 1200, fill=preset["ground"], outline="")
        if self.current_wallpaper_shape.get() == "Квадраты":
            self.wallpaper_canvas.create_rectangle(830, 80, 1100, 350, fill=preset["sun_1"], outline="")
            self.wallpaper_canvas.create_rectangle(740, 120, 1080, 420, fill=preset["sun_2"], outline="")
        else:
            self.wallpaper_canvas.create_oval(830, 80, 1100, 350, fill=preset["sun_1"], outline="")
            self.wallpaper_canvas.create_oval(740, 120, 1080, 420, fill=preset["sun_2"], outline="")

    def _build_desktop_icons(self) -> None:
        if self.desktop_area is None:
            return
        icon_specs = [
            ("Диспетчер задач", "task-manager", self.open_task_manager),
            ("Монитор системы", "system-monitor", self.open_system_monitor),
            ("Журнал событий", "logs", self.open_log_window),
            ("Браузер", "browser", self.open_browser_window),
            ("Калькулятор", "calculator", self.open_calculator_window),
        ]
        for index, (title, icon_kind, action) in enumerate(icon_specs):
            x_pos = 28
            y_pos = 26 + index * 122
            icon_frame = ttk.Frame(self.desktop_area, style="DesktopIcon.TFrame", padding=(8, 8))
            icon_frame.place(x=x_pos, y=y_pos, width=150, height=98)
            icon_canvas = tk.Canvas(icon_frame, width=76, height=48, bg="#1d4f91", highlightthickness=0, bd=0)
            icon_canvas.pack()
            self._draw_icon(icon_canvas, icon_kind)
            caption = ttk.Label(icon_frame, text=title, style="DesktopIconTitle.TLabel", wraplength=132, justify="center")
            caption.pack(pady=(6, 0))
            for widget in (icon_frame, icon_canvas, caption):
                widget.bind("<Button-1>", lambda _event, current=title: self.desktop_selection.set(current))
                widget.bind("<Double-Button-1>", lambda _event, current=action: current())
            self.desktop_icons[title] = icon_frame

    def _draw_icon(self, canvas: tk.Canvas, kind: str) -> None:
        canvas.delete("all")
        if kind == "task-manager":
            canvas.create_rectangle(8, 6, 68, 42, fill="#dce9fb", outline="#9db5d8")
            canvas.create_line(18, 34, 18, 18, 28, 26, 38, 14, 48, 24, 58, 12, fill="#1d4f91", width=3)
        elif kind == "system-monitor":
            canvas.create_rectangle(8, 6, 68, 42, fill="#dce9fb", outline="#9db5d8")
            canvas.create_arc(18, 14, 58, 42, start=0, extent=180, style="arc", outline="#1d4f91", width=3)
            canvas.create_line(38, 28, 50, 18, fill="#d9534f", width=3)
        elif kind == "logs":
            canvas.create_rectangle(14, 6, 62, 42, fill="#fff7d6", outline="#c8b87b")
            for y_pos in (15, 22, 29, 36):
                canvas.create_line(22, y_pos, 54, y_pos, fill="#6d5d2a", width=2)
        elif kind == "browser":
            canvas.create_oval(16, 7, 60, 41, fill="#dce9fb", outline="#9db5d8")
            canvas.create_line(38, 8, 38, 40, fill="#1d4f91", width=2)
            canvas.create_line(18, 24, 58, 24, fill="#1d4f91", width=2)
            canvas.create_arc(18, 12, 58, 36, start=0, extent=180, style="arc", outline="#1d4f91", width=2)
            canvas.create_arc(18, 12, 58, 36, start=180, extent=180, style="arc", outline="#1d4f91", width=2)
        elif kind == "calculator":
            canvas.create_rectangle(18, 6, 58, 42, fill="#dce9fb", outline="#9db5d8")
            canvas.create_rectangle(24, 12, 52, 20, fill="#ffffff", outline="#9db5d8")
            for row in range(2):
                for column in range(3):
                    x_pos = 24 + column * 10
                    y_pos = 24 + row * 8
                    canvas.create_rectangle(x_pos, y_pos, x_pos + 6, y_pos + 4, fill="#1d4f91", outline="#1d4f91")

    def _build_start_menu(self) -> None:
        if self.desktop_area is None:
            return
        self.start_menu = tk.Frame(self.desktop_area, bg="#e7edf4", bd=1, relief="solid")
        header = tk.Frame(self.start_menu, bg="#d7e3f3")
        header.pack(fill="x")
        tk.Label(header, text="Пуск", bg="#d7e3f3", fg="#173457", font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=12, pady=(10, 0))
        tk.Label(header, text="Системные инструменты", bg="#d7e3f3", fg="#5f7187", font=("Segoe UI", 10)).pack(anchor="w", padx=12, pady=(0, 10))
        actions = ttk.Frame(self.start_menu, style="Window.TFrame", padding=12)
        actions.pack(fill="both", expand=True)
        ttk.Button(actions, text="Диспетчер задач", style="Soft.TButton", command=self.open_task_manager).pack(fill="x", pady=4)
        ttk.Button(actions, text="Монитор системы", style="Soft.TButton", command=self.open_system_monitor).pack(fill="x", pady=4)
        ttk.Button(actions, text="Журнал событий", style="Soft.TButton", command=self.open_log_window).pack(fill="x", pady=4)
        ttk.Button(actions, text="Браузер", style="Soft.TButton", command=self.open_browser_window).pack(fill="x", pady=4)
        ttk.Button(actions, text="Калькулятор", style="Soft.TButton", command=self.open_calculator_window).pack(fill="x", pady=4)
        ttk.Button(actions, text="Персонализация", style="Soft.TButton", command=self.open_personalization_window).pack(fill="x", pady=4)
        ttk.Button(actions, text="Выйти из системы", style="Danger.TButton", command=self.logout_user).pack(fill="x", pady=(12, 0))

    def _load_users(self) -> dict[str, dict[str, str]]:
        if not self.users_file.exists():
            return {}
        try:
            with self.users_file.open("r", encoding="utf-8") as file_handle:
                data = json.load(file_handle)
            return data if isinstance(data, dict) else {}
        except (OSError, json.JSONDecodeError):
            return {}

    def _save_users(self) -> None:
        with self.users_file.open("w", encoding="utf-8") as file_handle:
            json.dump(self.users_data, file_handle, ensure_ascii=False, indent=2)

    def _show_auth_screen(self) -> None:
        self.start_menu_visible = False
        if self.start_menu is not None:
            self.start_menu.place_forget()
        if self.auth_overlay is not None:
            self.auth_overlay.destroy()

        self.auth_overlay = tk.Frame(self.root, bg="#11243d")
        self.auth_overlay.place(relx=0, rely=0, relwidth=1, relheight=1)

        panel = ttk.Frame(self.auth_overlay, style="Card.TFrame", padding=24)
        panel.place(relx=0.5, rely=0.5, anchor="center", width=760, height=420)
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_columnconfigure(1, weight=1)

        left = ttk.Frame(panel, style="Card.TFrame", padding=(0, 0, 18, 0))
        left.grid(row=0, column=0, sticky="nsew")
        right = ttk.Frame(panel, style="Card.TFrame", padding=(18, 0, 0, 0))
        right.grid(row=0, column=1, sticky="nsew")

        ttk.Label(left, text="Вход в систему", style="WindowTitle.TLabel").pack(anchor="w")
        ttk.Label(left, text="Авторизация пользователя перед загрузкой рабочего стола.", style="Info.TLabel", wraplength=300, justify="left").pack(anchor="w", pady=(6, 18))
        ttk.Label(left, text="Имя пользователя", style="Info.TLabel").pack(anchor="w")
        ttk.Entry(left, textvariable=self.login_username).pack(fill="x", pady=(6, 12))
        ttk.Label(left, text="Пароль", style="Info.TLabel").pack(anchor="w")
        ttk.Entry(left, textvariable=self.login_password, show="*").pack(fill="x", pady=(6, 16))
        ttk.Button(left, text="Войти", style="Accent.TButton", command=self.login_user).pack(anchor="w")

        ttk.Label(right, text="Создание пользователя", style="WindowTitle.TLabel").pack(anchor="w")
        ttk.Label(right, text="Новый пользователь будет сохранён для следующих запусков приложения.", style="Info.TLabel", wraplength=300, justify="left").pack(anchor="w", pady=(6, 18))
        ttk.Label(right, text="Имя пользователя", style="Info.TLabel").pack(anchor="w")
        ttk.Entry(right, textvariable=self.register_username).pack(fill="x", pady=(6, 12))
        ttk.Label(right, text="Пароль", style="Info.TLabel").pack(anchor="w")
        ttk.Entry(right, textvariable=self.register_password, show="*").pack(fill="x", pady=(6, 16))
        ttk.Button(right, text="Создать пользователя", style="Soft.TButton", command=self.register_user).pack(anchor="w")

    def register_user(self) -> None:
        username = self.register_username.get().strip()
        password = self.register_password.get().strip()
        if not username or not password:
            messagebox.showinfo("Создание пользователя", "Введите имя пользователя и пароль.")
            return
        if username in self.users_data:
            messagebox.showinfo("Создание пользователя", "Пользователь с таким именем уже существует.")
            return
        self.users_data[username] = {"password": password, "background": "Классический"}
        self._save_users()
        self.register_username.set("")
        self.register_password.set("")
        self.login_username.set(username)
        messagebox.showinfo("Создание пользователя", "Пользователь создан. Теперь можно войти в систему.")

    def login_user(self) -> None:
        username = self.login_username.get().strip()
        password = self.login_password.get().strip()
        user = self.users_data.get(username)
        if user is None or user.get("password") != password:
            messagebox.showerror("Вход", "Неверное имя пользователя или пароль.")
            return
        self.current_user.set(username)
        self.current_background.set(user.get("background", "Классический"))
        self.current_wallpaper_shape.set(user.get("shape", "Круги"))
        self._draw_wallpaper()
        self.login_password.set("")
        if self.auth_overlay is not None:
            self.auth_overlay.destroy()
            self.auth_overlay = None
        self._log(f"Вход пользователя: {username}")

    def logout_user(self) -> None:
        self._close_all_windows_for_logout()
        self.current_user.set("Гость")
        self.login_password.set("")
        self._show_auth_screen()

    def _close_all_windows_for_logout(self) -> None:
        for key in list(self.window_states.keys()):
            process_name = self.window_states[key].get("process_name")
            self._remove_internal_window(key, process_name if isinstance(process_name, str) else None)
        self.running_processes.clear()
        self._refresh_process_views()

    def _persist_current_background(self) -> None:
        username = self.current_user.get()
        user = self.users_data.get(username)
        if user is None:
            return
        user["background"] = self.current_background.get()
        user["shape"] = self.current_wallpaper_shape.get()
        self._save_users()

    def _seed_initial_state(self) -> None:
        self._log("Система инициализирована. Рабочий стол готов.")
        self._refresh_process_views()

    def toggle_start_menu(self) -> None:
        if self.start_menu is None or self.desktop_area is None:
            return
        if self.start_menu_visible:
            self.start_menu.place_forget()
            self.start_menu_visible = False
            return
        self.root.update_idletasks()
        desktop_height = max(self.desktop_area.winfo_height(), 640)
        menu_height = min(max(self.start_menu.winfo_reqheight() + 12, 300), desktop_height - 24)
        self.start_menu.place(x=12, y=desktop_height - menu_height - 12, width=260, height=menu_height)
        self.start_menu.lift()
        self.start_menu_visible = True

    def _handle_root_click(self, event: tk.Event) -> None:
        if not self.start_menu_visible or self.start_menu is None:
            return
        current: tk.Misc | None = event.widget
        while current is not None:
            if current == self.start_menu:
                return
            current = current.master
        self.start_menu.place_forget()
        self.start_menu_visible = False

    def _find_process_definition(self, process_name: str) -> ProcessDefinition | None:
        return next((item for item in self.process_catalog if item.name == process_name), None)

    def _find_running_process(self, process_name: str) -> ProcessInstance | None:
        return next((process for process in self.running_processes if process.definition.name == process_name), None)

    def _sync_taskbar_button(self, key: str) -> None:
        if self.window_bar is None:
            return
        state = self.window_states.get(key)
        if state is None:
            return
        title = str(state["title"])
        button = self.taskbar_buttons.get(key)
        if button is None:
            button = ttk.Button(
                self.window_bar,
                text=title,
                style="TaskbarWindow.TButton",
                command=lambda current=key: self.toggle_window_from_taskbar(current),
            )
            button.pack(side="left", padx=(0, 6))
            self.taskbar_buttons[key] = button
        suffix = " [ ]" if state.get("minimized") else ""
        button.configure(text=f"{title}{suffix}")

    def toggle_window_from_taskbar(self, key: str) -> None:
        state = self.window_states.get(key)
        if state is None:
            return
        if state.get("visible") and not state.get("minimized"):
            self.minimize_internal_window(key)
        else:
            self.restore_internal_window(key)

    def start_process_by_name(self, process_name: str, log_action: bool = True) -> ProcessInstance | None:
        existing = self._find_running_process(process_name)
        if existing is not None:
            return existing
        definition = self._find_process_definition(process_name)
        if definition is None:
            messagebox.showerror("Ошибка", "Процесс не найден в каталоге.")
            return None
        self.pid_counter += 1
        instance = ProcessInstance(pid=self.pid_counter, definition=definition)
        self.running_processes.append(instance)
        self._refresh_process_views()
        if log_action:
            self._log(f"Запуск процесса: {definition.name} (PID {instance.pid})")
        return instance

    def stop_process_by_name(self, process_name: str, log_action: bool = True, hide_window: bool = True) -> None:
        instance = self._find_running_process(process_name)
        if instance is None:
            return
        self.running_processes = [process for process in self.running_processes if process.definition.name != process_name]
        if hide_window:
            window_key = self.process_window_keys.get(process_name)
            if window_key is not None:
                self._remove_internal_window(window_key, process_name)
        self._refresh_process_views()
        if log_action:
            self._log(f"Остановка процесса: {instance.definition.name} (PID {instance.pid})")

    def stop_selected_process(self) -> None:
        selected_instance = self._get_selected_running_process()
        if selected_instance is None:
            messagebox.showinfo("Остановка процесса", "Выберите активный процесс в диспетчере задач или приложение на рабочем столе.")
            return
        self.stop_process_by_name(selected_instance.definition.name)

    def _get_selected_running_process(self) -> ProcessInstance | None:
        if self.process_tree is not None and self.process_tree.winfo_exists() and self.process_tree.selection():
            selected_pid = int(self.process_tree.selection()[0])
            return next((process for process in self.running_processes if process.pid == selected_pid), None)
        return self._find_running_process(self.desktop_selection.get())

    def _next_window_geometry(self, width: int, height: int) -> tuple[int, int, int, int]:
        if self.desktop_area is None:
            return 160, 100, width, height
        self.root.update_idletasks()
        desktop_width = max(self.desktop_area.winfo_width(), 1000)
        desktop_height = max(self.desktop_area.winfo_height(), 620)
        self.window_counter += 1
        x_pos = 160 + ((self.window_counter - 1) % 4) * 36
        y_pos = 80 + ((self.window_counter - 1) % 4) * 28
        x_pos = min(x_pos, max(80, desktop_width - width - 40))
        y_pos = min(y_pos, max(60, desktop_height - height - 40))
        return x_pos, y_pos, width, height

    def _show_internal_window(
        self,
        key: str,
        title: str,
        width: int,
        height: int,
        builder: Callable[[ttk.Frame], None],
        process_name: str | None = None,
        maximized: bool = False,
    ) -> None:
        if self.desktop_area is None:
            return
        state = self.window_states.get(key)
        if state is None:
            frame = tk.Frame(self.desktop_area, bg="#7f8ea3", bd=1, relief="solid")
            titlebar = tk.Frame(frame, bg="#d7e3f3", height=34)
            titlebar.pack(fill="x")
            title_label = tk.Label(titlebar, text=title, bg="#d7e3f3", fg="#173457", font=("Segoe UI", 10, "bold"))
            title_label.pack(side="left", padx=10)
            close_button = tk.Button(titlebar, text="X", width=4, bd=0, bg="#d9534f", fg="#ffffff", activebackground="#c9433f", command=lambda current=key: self.close_internal_window(current))
            close_button.pack(side="right", padx=6, pady=4)
            maximize_button = tk.Button(titlebar, text="[]", width=4, bd=0, bg="#d7e3f3", fg="#173457", activebackground="#c4d6ed", command=lambda current=key: self.toggle_maximize_internal_window(current))
            maximize_button.pack(side="right", padx=(0, 4), pady=4)
            minimize_button = tk.Button(titlebar, text="_", width=4, bd=0, bg="#d7e3f3", fg="#173457", activebackground="#c4d6ed", command=lambda current=key: self.minimize_internal_window(current))
            minimize_button.pack(side="right", padx=(0, 4), pady=4)
            body = ttk.Frame(frame, style="Window.TFrame", padding=14)
            body.pack(fill="both", expand=True)
            builder(body)
            state = {
                "frame": frame,
                "body": body,
                "process_name": process_name,
                "visible": True,
                "minimized": False,
                "maximized": False,
                "title": title,
                "default_size": (width, height),
                "normal_geometry": None,
            }
            self.window_states[key] = state
            self.window_maximize_buttons[key] = maximize_button
            if process_name is not None:
                self.process_window_keys[process_name] = key
            for widget in (frame, titlebar, title_label):
                widget.bind("<Button-1>", lambda event, current=key: self._start_drag_window(event, current))
                widget.bind("<B1-Motion>", self._drag_window)
                widget.bind("<ButtonRelease-1>", self._stop_drag_window)
                widget.bind("<Button-1>", lambda _event, current=key: self.bring_window_to_front(current), add="+")
            titlebar.bind("<Double-Button-1>", lambda _event, current=key: self.toggle_maximize_internal_window(current), add="+")
            title_label.bind("<Double-Button-1>", lambda _event, current=key: self.toggle_maximize_internal_window(current), add="+")
        else:
            state["visible"] = True
            state["minimized"] = False
        frame = state["frame"]
        if maximized:
            self._maximize_internal_window(key, remember_current=False)
        elif state.get("maximized"):
            self._maximize_internal_window(key, remember_current=False)
        else:
            x_pos, y_pos, actual_width, actual_height = self._next_window_geometry(width, height)
            frame.place(x=x_pos, y=y_pos, width=actual_width, height=actual_height)
            state["normal_geometry"] = (x_pos, y_pos, actual_width, actual_height)
        self._sync_taskbar_button(key)
        self._sync_maximize_button(key)
        self.bring_window_to_front(key)

    def _hide_internal_window(self, key: str) -> None:
        state = self.window_states.get(key)
        if state is None:
            return
        state["frame"].place_forget()
        state["visible"] = False
        state["minimized"] = True
        self._sync_taskbar_button(key)

    def minimize_internal_window(self, key: str) -> None:
        state = self.window_states.get(key)
        if state is None:
            return
        self._hide_internal_window(key)

    def restore_internal_window(self, key: str) -> None:
        state = self.window_states.get(key)
        if state is None:
            return
        frame = state["frame"]
        geometry = state.get("normal_geometry")
        if state.get("maximized"):
            self._maximize_internal_window(key, remember_current=False)
            state["visible"] = True
            state["minimized"] = False
            self._sync_taskbar_button(key)
            self._sync_maximize_button(key)
            self.bring_window_to_front(key)
            return
        if isinstance(geometry, tuple) and len(geometry) == 4:
            x_pos, y_pos, actual_width, actual_height = geometry
        else:
            default_width, default_height = state.get("default_size", (480, 320))
            if not isinstance(default_width, int) or not isinstance(default_height, int):
                default_width, default_height = 480, 320
            x_pos, y_pos, actual_width, actual_height = self._next_window_geometry(default_width, default_height)
        frame.place(x=x_pos, y=y_pos, width=actual_width, height=actual_height)
        state["visible"] = True
        state["minimized"] = False
        self._sync_taskbar_button(key)
        self._sync_maximize_button(key)
        self.bring_window_to_front(key)

    def toggle_maximize_internal_window(self, key: str) -> None:
        state = self.window_states.get(key)
        if state is None:
            return
        if state.get("maximized"):
            self._restore_internal_window_size(key)
        else:
            self._maximize_internal_window(key)
        state["visible"] = True
        state["minimized"] = False
        self._sync_taskbar_button(key)
        self._sync_maximize_button(key)
        self.bring_window_to_front(key)

    def _maximize_internal_window(self, key: str, remember_current: bool = True) -> None:
        state = self.window_states.get(key)
        if state is None or self.desktop_area is None:
            return
        self.root.update_idletasks()
        frame = state["frame"]
        if remember_current and frame.winfo_manager() == "place":
            state["normal_geometry"] = (frame.winfo_x(), frame.winfo_y(), frame.winfo_width(), frame.winfo_height())
        desktop_width = max(self.desktop_area.winfo_width(), 1000)
        desktop_height = max(self.desktop_area.winfo_height(), 620)
        frame.place(x=6, y=6, width=desktop_width - 12, height=desktop_height - 12)
        state["maximized"] = True

    def _restore_internal_window_size(self, key: str) -> None:
        state = self.window_states.get(key)
        if state is None:
            return
        frame = state["frame"]
        geometry = state.get("normal_geometry")
        if isinstance(geometry, tuple) and len(geometry) == 4:
            x_pos, y_pos, actual_width, actual_height = geometry
        else:
            default_width, default_height = state.get("default_size", (480, 320))
            if not isinstance(default_width, int) or not isinstance(default_height, int):
                default_width, default_height = 480, 320
            x_pos, y_pos, actual_width, actual_height = self._next_window_geometry(default_width, default_height)
            state["normal_geometry"] = (x_pos, y_pos, actual_width, actual_height)
        frame.place(x=x_pos, y=y_pos, width=actual_width, height=actual_height)
        state["maximized"] = False

    def _sync_maximize_button(self, key: str) -> None:
        button = self.window_maximize_buttons.get(key)
        state = self.window_states.get(key)
        if button is None or state is None:
            return
        button.configure(text="o" if state.get("maximized") else "[]")

    def bring_window_to_front(self, key: str) -> None:
        state = self.window_states.get(key)
        if state is not None:
            state["frame"].lift()

    def close_internal_window(self, key: str) -> None:
        state = self.window_states.get(key)
        if state is None:
            return
        process_name = state.get("process_name")
        self._remove_internal_window(key, process_name if isinstance(process_name, str) else None)
        if isinstance(process_name, str):
            self.stop_process_by_name(process_name, hide_window=False)

    def _remove_internal_window(self, key: str, process_name: str | None = None) -> None:
        state = self.window_states.pop(key, None)
        if state is not None:
            state["frame"].destroy()
        self.window_maximize_buttons.pop(key, None)
        button = self.taskbar_buttons.pop(key, None)
        if button is not None:
            button.destroy()
        if process_name is not None:
            self.process_window_keys.pop(process_name, None)

    def _start_drag_window(self, event: tk.Event, key: str) -> None:
        self.drag_data["key"] = key
        self.drag_data["x"] = event.x_root
        self.drag_data["y"] = event.y_root

    def _drag_window(self, event: tk.Event) -> None:
        key = self.drag_data.get("key")
        if key is None:
            return
        state = self.window_states.get(str(key))
        if state is None:
            return
        if state.get("maximized"):
            return
        frame = state["frame"]
        delta_x = event.x_root - int(self.drag_data["x"])
        delta_y = event.y_root - int(self.drag_data["y"])
        new_x = max(0, frame.winfo_x() + delta_x)
        new_y = max(0, frame.winfo_y() + delta_y)
        frame.place(x=new_x, y=new_y)
        state["normal_geometry"] = (new_x, new_y, frame.winfo_width(), frame.winfo_height())
        self.drag_data["x"] = event.x_root
        self.drag_data["y"] = event.y_root

    def _stop_drag_window(self, _event: tk.Event) -> None:
        self.drag_data["key"] = None

    def open_task_manager(self) -> None:
        self.desktop_selection.set("Диспетчер задач")
        self.start_process_by_name("Диспетчер задач")
        self._show_internal_window("task-manager", "Диспетчер задач", 760, 430, self._build_task_manager_window, "Диспетчер задач")
        self._refresh_process_views()
        self._log("Открыт диспетчер задач.")

    def open_browser_window(self) -> None:
        self.desktop_selection.set("Браузер")
        self.start_process_by_name("Браузер")
        self._show_internal_window("browser", "Браузер", 620, 360, self._build_browser_window, "Браузер")
        self._log("Открыт браузер.")

    def _build_browser_window(self, body: ttk.Frame) -> None:
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)
        toolbar = ttk.Frame(body, style="Window.TFrame")
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.grid_columnconfigure(0, weight=1)
        ttk.Entry(toolbar, textvariable=self.browser_address).grid(row=0, column=0, sticky="ew")
        ttk.Button(toolbar, text="Открыть", style="Accent.TButton", command=self._open_browser_page).grid(row=0, column=1, padx=(10, 0))
        page = ttk.Frame(body, style="Card.TFrame", padding=16)
        page.grid(row=1, column=0, sticky="nsew", pady=(14, 0))
        ttk.Label(page, text="Страница браузера", style="WindowTitle.TLabel").pack(anchor="w")
        ttk.Label(page, text="Это встроенное окно браузера внутри мини-ОС. Оно нужно как пример простого пользовательского приложения.", style="Info.TLabel", wraplength=520, justify="left").pack(anchor="w", pady=(8, 10))
        ttk.Label(page, textvariable=self.browser_address, style="Info.TLabel").pack(anchor="w")

    def _open_browser_page(self) -> None:
        self._log(f"Браузер открыл адрес: {self.browser_address.get()}")

    def open_calculator_window(self) -> None:
        self.desktop_selection.set("Калькулятор")
        self.start_process_by_name("Калькулятор")
        self._show_internal_window("calculator", "Калькулятор", 320, 360, self._build_calculator_window, "Калькулятор")
        self._log("Открыт калькулятор.")

    def _build_calculator_window(self, body: ttk.Frame) -> None:
        display = ttk.Entry(body, textvariable=self.calculator_display, justify="right", font=("Segoe UI", 16))
        display.pack(fill="x", pady=(0, 12))
        grid = ttk.Frame(body, style="Window.TFrame")
        grid.pack(fill="both", expand=True)
        buttons = [
            "7", "8", "9", "/",
            "4", "5", "6", "*",
            "1", "2", "3", "-",
            "0", "C", "=", "+",
        ]
        for index, value in enumerate(buttons):
            row = index // 4
            column = index % 4
            grid.grid_columnconfigure(column, weight=1)
            style_name = "Accent.TButton" if value == "=" else "Soft.TButton"
            ttk.Button(grid, text=value, style=style_name, command=lambda current=value: self._handle_calculator_input(current)).grid(row=row, column=column, sticky="nsew", padx=4, pady=4)

    def _handle_calculator_input(self, value: str) -> None:
        if value == "C":
            self.calculator_display.set("0")
            return
        if value == "=":
            expression = self.calculator_display.get()
            try:
                result = eval(expression, {"__builtins__": {}}, {})
                self.calculator_display.set(str(result))
            except Exception:
                self.calculator_display.set("Ошибка")
            return
        current = self.calculator_display.get()
        if current in {"0", "Ошибка"}:
            current = ""
        self.calculator_display.set(current + value)

    def _build_task_manager_window(self, body: ttk.Frame) -> None:
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(0, weight=1)
        self.process_tree = ttk.Treeview(body, columns=("pid", "name", "category", "status", "cpu"), show="headings", selectmode="browse")
        self.process_tree.grid(row=0, column=0, sticky="nsew")
        self.process_tree.heading("pid", text="PID")
        self.process_tree.heading("name", text="Процесс")
        self.process_tree.heading("category", text="Категория")
        self.process_tree.heading("status", text="Состояние")
        self.process_tree.heading("cpu", text="CPU")
        self.process_tree.column("pid", width=80, anchor="center")
        self.process_tree.column("name", width=220, anchor="w")
        self.process_tree.column("category", width=140, anchor="center")
        self.process_tree.column("status", width=120, anchor="center")
        self.process_tree.column("cpu", width=80, anchor="center")
        actions = ttk.Frame(body, style="Window.TFrame", padding=(0, 12, 0, 0))
        actions.grid(row=1, column=0, sticky="ew")
        ttk.Button(actions, text="Запустить выбранное приложение", style="Accent.TButton", command=self.start_selected_from_desktop).pack(side="left")
        ttk.Button(actions, text="Остановить выбранный процесс", style="Danger.TButton", command=self.stop_selected_process).pack(side="left", padx=10)
        ttk.Button(actions, text="Обновить", style="Soft.TButton", command=self._refresh_process_views).pack(side="left")

    def open_system_monitor(self) -> None:
        self.desktop_selection.set("Монитор системы")
        self.start_process_by_name("Монитор системы")
        self._show_internal_window("system-monitor", "Монитор системы", 430, 280, self._build_system_monitor_window, "Монитор системы")
        self._refresh_process_views()
        self._log("Открыт монитор системы.")

    def _build_system_monitor_window(self, body: ttk.Frame) -> None:
        ttk.Label(body, text="Состояние системы", style="WindowTitle.TLabel").pack(anchor="w")
        ttk.Label(body, text="Эмуляция загрузки процессора и текущих процессов", style="Info.TLabel").pack(anchor="w", pady=(4, 14))
        self.cpu_value_label = ttk.Label(body, text=f"{self.cpu_usage.get()}%", style="WindowTitle.TLabel")
        self.cpu_value_label.pack(anchor="w")
        ttk.Progressbar(body, style="Horizontal.TProgressbar", maximum=100, variable=self.cpu_usage, length=340).pack(fill="x", pady=(10, 12))
        ttk.Label(body, textvariable=self.summary_text, style="Info.TLabel").pack(anchor="w")
        self.monitor_processes_label = ttk.Label(body, text="", style="Info.TLabel", wraplength=360, justify="left")
        self.monitor_processes_label.pack(anchor="w", pady=(12, 0))

    def open_log_window(self) -> None:
        self.desktop_selection.set("Журнал событий")
        self.start_process_by_name("Журнал событий")
        self._show_internal_window("logs", "Журнал событий", 680, 320, self._build_log_window, "Журнал событий")
        self._refresh_log_view()
        self._log("Открыт журнал событий.")

    def open_personalization_window(self) -> None:
        self.desktop_selection.set("Персонализация")
        self.start_process_by_name("Персонализация")
        self._show_internal_window("personalization", "Персонализация", 430, 320, self._build_personalization_window, "Персонализация", maximized=True)
        self._log("Открыто окно персонализации.")

    def _build_personalization_window(self, body: ttk.Frame) -> None:
        ttk.Label(body, text="Фон рабочего стола", style="WindowTitle.TLabel").pack(anchor="w")
        ttk.Label(body, text="Выберите тему оформления и примените её для текущего пользователя.", style="Info.TLabel", wraplength=340, justify="left").pack(anchor="w", pady=(6, 14))
        for theme_name in self.background_presets:
            ttk.Radiobutton(body, text=theme_name, value=theme_name, variable=self.current_background).pack(anchor="w", pady=4)
        ttk.Label(body, text="Фигуры на фоне", style="WindowTitle.TLabel").pack(anchor="w", pady=(12, 0))
        ttk.Radiobutton(body, text="Круги", value="Круги", variable=self.current_wallpaper_shape).pack(anchor="w", pady=4)
        ttk.Radiobutton(body, text="Квадраты", value="Квадраты", variable=self.current_wallpaper_shape).pack(anchor="w", pady=4)
        actions = ttk.Frame(body, style="Window.TFrame", padding=(0, 14, 0, 0))
        actions.pack(fill="x")
        ttk.Button(actions, text="Применить", style="Accent.TButton", command=self.apply_selected_background).pack(side="left")
        self.background_status_label = ttk.Label(actions, text="", style="Info.TLabel")
        self.background_status_label.pack(side="left", padx=(12, 0))

    def apply_selected_background(self) -> None:
        self._draw_wallpaper()
        self._persist_current_background()
        if self.background_status_label is not None and self.background_status_label.winfo_exists():
            self.background_status_label.configure(text="Фон обновлён")
        self._log(f"Пользователь сменил фон: {self.current_background.get()}, фигуры: {self.current_wallpaper_shape.get()}")

    def _build_log_window(self, body: ttk.Frame) -> None:
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(0, weight=1)
        self.log_text = tk.Text(body, wrap="word", bg="#0f1a28", fg="#e8f1ff", insertbackground="#ffffff", relief="flat", font=("Consolas", 10), padx=12, pady=10)
        self.log_text.grid(row=0, column=0, sticky="nsew")
        self.log_text.configure(state="disabled")

    def start_selected_from_desktop(self) -> None:
        action = {
            "Монитор системы": self.open_system_monitor,
            "Диспетчер задач": self.open_task_manager,
            "Журнал событий": self.open_log_window,
            "Браузер": self.open_browser_window,
            "Калькулятор": self.open_calculator_window,
            "Персонализация": self.open_personalization_window,
        }.get(self.desktop_selection.get())
        if action is not None:
            action()

    def _refresh_process_views(self) -> None:
        self.summary_text.set(f"Активных процессов: {len(self.running_processes)}")
        if self.process_tree is not None and self.process_tree.winfo_exists():
            self.process_tree.delete(*self.process_tree.get_children())
            for process in self.running_processes:
                self.process_tree.insert("", "end", iid=str(process.pid), values=(process.pid, process.definition.name, process.definition.category, process.status, f"{process.definition.base_cpu}%"))
        if self.monitor_processes_label is not None and self.monitor_processes_label.winfo_exists():
            names = ", ".join(process.definition.name for process in self.running_processes) or "Нет активных процессов"
            self.monitor_processes_label.configure(text=f"Активные процессы: {names}")
        self._update_cpu_display()

    def _refresh_log_view(self) -> None:
        if self.log_text is None or not self.log_text.winfo_exists():
            return
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        if self.log_messages:
            self.log_text.insert("end", "\n".join(self.log_messages) + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _update_clock(self) -> None:
        self.clock_text.set(time.strftime("%H:%M:%S"))
        self.root.after(1000, self._update_clock)

    def _schedule_cpu_update(self) -> None:
        active_load = sum(process.definition.base_cpu for process in self.running_processes)
        variation = random.randint(-6, 8)
        self.cpu_usage.set(max(3, min(96, active_load + variation)))
        self._update_cpu_display()
        self.root.after(1500, self._schedule_cpu_update)

    def _update_cpu_display(self) -> None:
        if self.cpu_value_label is not None and self.cpu_value_label.winfo_exists():
            self.cpu_value_label.configure(text=f"{self.cpu_usage.get()}%")

    def _log(self, message: str) -> None:
        timestamp = self.clock_text.get() if self.clock_text.get() != "--:--:--" else time.strftime("%H:%M:%S")
        self.log_messages.append(f"[{timestamp}] {message}")
        self._refresh_log_view()


def main() -> None:
    root = tk.Tk()
    MiniOSApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()