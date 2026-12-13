from __future__ import annotations
from collections import deque
from dataclasses import replace
from component.input import TextInput
from component.menu import MenuBar
from component.modal.MessageDialog import MessageDialog
from component.render import CursorRenderer, TextRenderer
from component.app import GameWorld, ModalGate, TextPane, InputCommand, Divider, UIOverlay, Cursor
from component.app.TerminalState import TerminalState
from component.app.TerminalFocus import TerminalFocus
from component.geometry.Rect import Rect
from engine import MudClientApp
from net.telnet import TelnetClient, TelnetConfig
from net.rest import AuthResponse
from net.rest.CharacterClient import CharacterClient
from domain import CharacterCreation, PlayerCharacter
from ui.layout import Layout
from ui.layout.DisplayMode import DisplayMode
from ui.layout.DisplayPreferences import DisplayPreferences
from ui.agent.AgentRuntimeController import AgentRuntimeController
from ui.agent.AgentCommandHandler import AgentCommandHandler
from ui.agent.AgentSession import AgentSession
from ui.agent.AgentIntegrationError import AgentIntegrationError
from ui.panes.AgentSettingsPane import AgentSettingsPane
from ui.ClientShutdown import ClientShutdown
from ui.panes import ConnectionSettings, DisplaySettings

import time
import json
from requests import HTTPError
from queue import Queue, Empty
from urllib.parse import urlparse


class MudClientUI:
    API_VERSION = "/api/v1"
    ENDPOINTS = { "characters": "/characters"}

    def __init__(self, install_dir: str, verbose: bool = False) -> None:
        self.verbose = verbose
        self.install_dir = install_dir

        if self.verbose:
            print(f"[MudClientUI] Using installation directory: {self.install_dir}")

        self._telnet_host:str = "localhost"
        self._telnet_port: int = 6969
        self._api_base_url: str = "http://localhost:9080"
        self._telnet: TelnetClient | None = None
        self._auth_data: AuthResponse | None = None
        self._human_character_name = None
        self._status_messages = Queue()
        self._character_client: CharacterClient | None = None
        self._character_creation: CharacterCreation | None = None
        self.text_font_name = None
        self.layout = Layout()
        self._show_graphics = True
        try:
            self.display_preferences = DisplayPreferences.load(install_dir)
        except (OSError, ValueError, TypeError):
            self.display_preferences = DisplayPreferences()
        self.layout.mode = self.display_preferences.display_mode
        self._configured_gutter = self.layout.gutter
        self._toggle_graphics_menu_item = None
        # Create DisplaySettings with install_dir so it can load from the correct location
        self.settings = DisplaySettings(0, 0, 100, 100, None, None, install_dir=self.install_dir)
        self._configured_game_w = int(self.settings.game_pane_width)
        self._configured_ui_w = int(self.settings.text_pane_width)
        self._canvas_width = self._configured_game_w + self._configured_ui_w + self._configured_gutter
        self.layout.game_w = self._configured_game_w
        self.layout.ui_w = self._configured_ui_w
        self.layout.h = int(self.settings.window_height)
        self.layout.game_h = int(self.settings.window_height)
        self.scroll_buffer_size = int(self.settings.scroll_buffer)
        self.human_terminal = TerminalState(text_input=TextInput(max_len=2000), scrollback=deque(maxlen=self.scroll_buffer_size), chars_per_line=int(self.settings.chars_per_line), visible_lines=int(self.settings.visible_lines), font_scale=int(self.settings.font_scale), line_spacing=int(self.settings.line_spacing))
        self.agents = {}
        for slot in ("agent", "agent2"):
            terminal = TerminalState(text_input=TextInput(max_len=2000, clipboard=self.text_input.clipboard), scrollback=deque(maxlen=self.scroll_buffer_size), chars_per_line=self.human_terminal.chars_per_line, visible_lines=self.human_terminal.visible_lines, font_scale=self.human_terminal.font_scale, line_spacing=self.human_terminal.line_spacing)
            terminal.append_text(f"Use {'Agent' if slot == 'agent' else 'Agent 2'} -> Settings, then Start Agent. Type ui-help for operator commands.")
            session = AgentSession(AgentRuntimeController(), terminal)
            session.commands = AgentCommandHandler(session.controller, terminal, install_dir, start=lambda slot=slot: self.start_agent(slot), stop=lambda slot=slot: self.stop_agent(slot), before_submit=lambda verb, argument, slot=slot: self._guard_agent_command(verb, argument, slot), on_submitted=lambda future, verb, argument, slot=slot: self._on_agent_submitted(future, verb, argument, slot), default_output_file="session.txt" if slot == "agent" else "session-agent2.txt")
            self.agents[slot] = session
        self.terminal_focus = TerminalFocus()
        self.human_bounds = Rect(self.layout.ui_x, 10, self.layout.ui_w, self.layout.h - 10)
        self.agent_bounds = Rect(0, 10, 0, self.layout.h - 10)
        self.agent2_bounds = Rect(0, 10, 0, self.layout.h - 10)
        self.menu_bar = MenuBar(x=0, y=0, width=self.layout.w, height=10)
        self._setup_menus()
        self.chars_per_line = int(self.display_settings.chars_per_line)
        self.visible_lines = int(self.display_settings.visible_lines)
        self.font_scale = int(self.display_settings.font_scale)
        self.line_spacing = int(self.display_settings.line_spacing)
        self.scroll_offset = 0
        self._refresh_render_mode_layout()
        self.app = MudClientApp(title="Pyxel MUD Client", layout=self.layout, terminals={"human": self.human_terminal, **{slot: session.terminal for slot, session in self.agents.items()}}, apply_display_settings=self.apply_display_settings, poll_callback=self._poll_sessions, request_close=self.close_app, suspend_input=lambda: self.shutdown.closing)
        self.shutdown = ClientShutdown(self.agent_controller, self._close_human_connection, self.app.driver.quit, additional_controllers=(self.agents["agent2"].controller,))
        self.gate = ModalGate([self.connection_settings, self.display_settings, *(session.settings_pane for session in self.agents.values()), self.message_dialog])
        self._mount_components()

        self.log("Connected. Type 'help' and press Enter.")
        self.log("Left pane is your render surface; right pane is scrollback + clipboard.")
        self.log("Drag over output, Ctrl+C to copy. Click command box, Ctrl+V to paste.")
        self.log(f"Scroll buffer initialized: {self.scrollback.maxlen} lines")
        self.log(f"Text wrapping at: {self.chars_per_line} chars per line")
        self.log(f"Text pane width: {self.layout.ui_w}px (~{self.layout.ui_w // 4} chars visible)")

        try:
            self.app.run()
        except KeyboardInterrupt:
            self.shutdown.request()
        except SystemExit as error:
            code = error.code if type(error.code) is int else int(bool(error.code))
            if code:
                self.shutdown.exit_code = max(1, code, self.shutdown.exit_code)
        finally:
            self._finish_shutdown()

    @property
    def agent_controller(self):
        return self.agents["agent"].controller

    @agent_controller.setter
    def agent_controller(self, value) -> None:
        self.agents["agent"].controller = value

    @property
    def agent_terminal(self):
        return self.agents["agent"].terminal

    @agent_terminal.setter
    def agent_terminal(self, value) -> None:
        self.agents["agent"].terminal = value

    @property
    def agent_commands(self):
        return self.agents["agent"].commands

    @agent_commands.setter
    def agent_commands(self, value) -> None:
        self.agents["agent"].commands = value

    @property
    def agent_settings(self):
        return self.agents["agent"].settings_pane

    @agent_settings.setter
    def agent_settings(self, value) -> None:
        self.agents["agent"].settings_pane = value

    @property
    def _agent_character_name(self):
        return self.agents["agent"].character_name

    @_agent_character_name.setter
    def _agent_character_name(self, value) -> None:
        self.agents["agent"].character_name = value

    @property
    def _agent_logon_requests(self):
        return self.agents["agent"].logon_requests

    @_agent_logon_requests.setter
    def _agent_logon_requests(self, value) -> None:
        self.agents["agent"].logon_requests = value

    @property
    def _agent_settings_in_use(self):
        return self.agents["agent"].settings_in_use

    @_agent_settings_in_use.setter
    def _agent_settings_in_use(self, value) -> None:
        self.agents["agent"].settings_in_use = value

    @property
    def _show_graphics(self) -> bool:
        return self.layout.mode == DisplayMode.HUMAN_GRAPHICS

    @_show_graphics.setter
    def _show_graphics(self, value: bool) -> None:
        self.layout.mode = DisplayMode.HUMAN_GRAPHICS if value else DisplayMode.HUMAN_TEXT

    @property
    def text_input(self):
        return self.human_terminal.text_input

    @text_input.setter
    def text_input(self, value) -> None:
        self.human_terminal.text_input = value

    @property
    def scrollback(self):
        return self.human_terminal.scrollback

    @scrollback.setter
    def scrollback(self, value) -> None:
        self.human_terminal.scrollback = value

    @property
    def scroll_offset(self) -> int:
        return self.human_terminal.scroll_offset

    @scroll_offset.setter
    def scroll_offset(self, value: int) -> None:
        self.human_terminal.scroll_offset = value

    @property
    def chars_per_line(self) -> int:
        return self.human_terminal.chars_per_line

    @chars_per_line.setter
    def chars_per_line(self, value: int) -> None:
        self.human_terminal.chars_per_line = value

    @property
    def visible_lines(self) -> int:
        return self.human_terminal.visible_lines

    @visible_lines.setter
    def visible_lines(self, value: int) -> None:
        self.human_terminal.visible_lines = value

    @property
    def line_spacing(self) -> int:
        return self.human_terminal.line_spacing

    @line_spacing.setter
    def line_spacing(self, value: int) -> None:
        self.human_terminal.line_spacing = value

    @property
    def font_scale(self) -> int:
        return self.human_terminal.font_scale

    @font_scale.setter
    def font_scale(self, value: int) -> None:
        self.human_terminal.font_scale = value

    def _poll_telnet_messages(self) -> None:
        for _ in range(100):
            try:
                self.log(self._status_messages.get_nowait())
            except Empty:
                break
        if self._telnet:
            for _ in range(100):
                line = self._telnet.poll_line()
                if line is None:
                    break
                self.log(line)
            if not self._telnet.connected:
                self._human_character_name = None

    def _poll_sessions(self, *, quit_window: bool = True) -> None:
        self._poll_telnet_messages()
        for session in self.agents.values():
            for update in session.controller.poll(max_events=32, max_completions=4):
                if update.generation != session.controller.generation:
                    continue
                if update.kind in {"command_result", "command_failed", "command_cancelled"}:
                    session.logon_requests.pop(update.request_id, None)
                if update.kind == "command_result" and update.operation in {"connect", "logon"}:
                    session.character_name = update.data.get("character_name")
                session.commands.render_update(update)
        self._update_agent_menu()
        self.shutdown.poll(quit_window=quit_window)

    def start_agent(self, slot: str = "agent") -> None:
        session = self.agents[slot]
        try:
            if self.shutdown.closing:
                raise AgentIntegrationError("client_closing", "The client is closing.")
            if slot == "agent2":
                self.set_display_mode(DisplayMode.AGENT_AGENT)
            elif self.layout.mode not in (DisplayMode.HUMAN_AGENT, DisplayMode.AGENT_AGENT):
                self.set_display_mode(DisplayMode.HUMAN_AGENT)
            settings = replace(session.settings_pane.settings, connections_path=self.connection_settings.connections_path)
            for other in self.agents.values():
                if other is not session and other.controller.active and other.settings_in_use is not None and settings.agent_name.casefold() == other.settings_in_use.agent_name.casefold() and settings.api_base_url.rstrip("/").casefold() == other.settings_in_use.api_base_url.rstrip("/").casefold():
                    raise AgentIntegrationError("session_busy", "That agent is already running in the other pane. Configure a different agent name.")
            session.controller.start(settings, self.install_dir)
            session.settings_in_use = settings
            session.character_name = None
            session.logon_requests.clear()
            session.terminal.append_text(f"Starting agent {settings.agent_name}.")
        except AgentIntegrationError as error:
            session.terminal.append_text(str(error))
        except Exception as error:
            session.terminal.append_text(f"Agent configuration could not start ({type(error).__name__}). Check Agent Settings.")
        self._update_agent_menu()

    def stop_agent(self, slot: str = "agent") -> None:
        self.agents[slot].controller.request_stop()
        self._update_agent_menu()

    def _guard_agent_command(self, verb: str, argument: str, slot: str = "agent") -> None:
        if self.shutdown.closing:
            raise AgentIntegrationError("client_closing", "The client is closing.")
        if verb != "logon":
            return
        session = self.agents[slot]
        if self._same_game_endpoint(slot) and self._human_character_name and argument.casefold() == self._human_character_name.casefold():
            raise AgentIntegrationError("session_busy", "That character is already selected in the human pane.")
        settings = session.settings_in_use
        for other in self.agents.values():
            if other is session or not other.controller.active or settings is None or other.settings_in_use is None:
                continue
            same_endpoint = settings.telnet_host.casefold() == other.settings_in_use.telnet_host.casefold() and settings.telnet_port == other.settings_in_use.telnet_port
            characters = {name.casefold() for name in (other.character_name, *other.logon_requests.values()) if name}
            if same_endpoint and argument.strip().casefold() in characters:
                raise AgentIntegrationError("session_busy", "That character is already selected in the other agent pane.")

    def _same_game_endpoint(self, slot: str = "agent") -> bool:
        settings = self.agents[slot].settings_in_use
        return settings is not None and settings.telnet_host.casefold() == self._telnet_host.casefold() and settings.telnet_port == self._telnet_port

    def _on_agent_submitted(self, future, verb: str, argument: str, slot: str = "agent") -> None:
        if verb == "logon":
            self.agents[slot].logon_requests[future.request_id] = argument.strip()

    def _agent_header(self, slot: str = "agent") -> str:
        label = "AGENT 1" if slot == "agent" else "AGENT 2"
        if self.shutdown.closing:
            return f"{label} / STOPPING CLIENT"
        controller = self.agents[slot].controller
        status = controller.status
        if status is None:
            return f"{label} / STARTING" if controller.active else f"{label} / NOT STARTED"
        return f"{label} {status.agent_name} {status.state}/{status.mode} {'online' if status.logged_on else 'offline'}"

    def _update_agent_menu(self) -> None:
        for slot, (menu, start_item, stop_item) in self._agent_menu_items.items():
            controller = self.agents[slot].controller
            label = "Agent" if slot == "agent" else "Agent 2"
            menu.label = f"{label} (stopping)" if self.shutdown.closing or (controller.active and controller.stopping) else (f"{label}*" if controller.active else label)
            start_item.enabled = not controller.active and not controller.pending_count and not self.shutdown.closing
            stop_item.enabled = controller.active and not controller.stopping and not self.shutdown.closing

    def show_agent_settings(self, slot: str = "agent") -> None:
        for session in self.agents.values():
            session.settings_pane.hide()
        self.agents[slot].settings_pane.show()

    def show_agent_status(self, slot: str = "agent") -> None:
        if slot == "agent2":
            self.set_display_mode(DisplayMode.AGENT_AGENT)
        elif self.layout.mode != DisplayMode.AGENT_AGENT:
            self.set_display_mode(DisplayMode.HUMAN_AGENT)
        self.terminal_focus.focused = slot
        self.agents[slot].commands.show_status()

    def _close_human_connection(self) -> None:
        if self._telnet is not None:
            self._telnet.close()
            self._telnet = None

    def _finish_shutdown(self) -> None:
        self.shutdown.request()
        while not self.shutdown.finished:
            self._poll_sessions(quit_window=False)
            if not self.shutdown.finished:
                time.sleep(0.05)

    def _on_connection_established(self, connection_info: dict) -> None:
        self._auth_data = connection_info["auth_data"]
        self._telnet_host = connection_info["telnet_host"]
        self._telnet_port = connection_info["telnet_port"]
        self._api_base_url = self._build_api_base_url( server_url=connection_info.get("server_url", self._api_base_url), api_port=connection_info.get("api_port"))
        self._close_human_connection()
        self._human_character_name = None
        self._character_client = CharacterClient(self._api_base_url, auth_client=self.connection_settings.auth_client)
        self.log(f"Authenticated as {self._auth_data.firstName} {self._auth_data.lastName}")
        if self._prepare_character_creation():
            self._refresh_player_character_list()
        self.log(f"Telnet server: {self._telnet_host}:{self._telnet_port}")
        self.log(f"Loaded {len(self._auth_data.playerCharacterList)} character(s)")
        self.log("Type 'ui-list' to see your characters, then 'logon <name>' to play")
        self.log("Use 'create-char help' for ROM-style character creation commands.")
        self.log(f"Create-character API base: {self._api_base_url}")

    def _prepare_character_creation(self) -> bool:
        self._character_creation = None
        try:
            self._character_creation = CharacterCreation(fetch_json=self._character_client.fetch_content, account_id=self._auth_data.id)
        except Exception as error:
            self.log(f"Character creation data could not load from {self._api_base_url} ({type(error).__name__}). Authentication succeeded; ui-list and logon remain available for existing characters.")
            return False
        return True

    @staticmethod
    def _build_api_base_url(server_url: str, api_port) -> str:
        parsed = urlparse(server_url if "://" in server_url else f"http://{server_url}")
        scheme = parsed.scheme or "http"
        netloc = parsed.netloc or parsed.path
        host = (netloc.split("@")[-1].split(":")[0] if netloc else "").strip()
        port_value = str(api_port).strip() if api_port is not None else ""

        if not host:
            print(f"Server URL: {server_url}")
            return server_url
        if not port_value:
            print(f"Port value: {scheme}://{host} (no port specified in URL or in settings")
            return f"{scheme}://{host}"
        print(f"API url: {scheme}://{host}:{port_value}")
        return f"{scheme}://{host}:{port_value}"

    def show_connection_settings(self) -> None:
        self.connection_settings.show()

    def show_display_settings(self) -> None:
        self.display_settings.show()

    def close_app(self) -> None:
        self.shutdown.request()

    def apply_display_settings(self, chars_per_line: int, visible_lines: int, font_scale: int, line_spacing: int, window_height: int = None, scroll_buffer: int = None, game_pane_width: int = None, text_pane_width: int = None, font_name: str = None) -> None:
        self.chars_per_line = chars_per_line
        self.visible_lines = visible_lines
        self.font_scale = font_scale
        self.line_spacing = line_spacing
        self.text_input.max_len = 2000

        if scroll_buffer and scroll_buffer != self.scrollback.maxlen:
            self.human_terminal.resize_buffer(scroll_buffer)
            self.scroll_buffer_size = scroll_buffer

        for session in self.agents.values():
            terminal = session.terminal
            terminal.chars_per_line, terminal.visible_lines, terminal.font_scale, terminal.line_spacing = chars_per_line, visible_lines, font_scale, line_spacing
            if scroll_buffer:
                terminal.resize_buffer(scroll_buffer)

        if window_height and window_height != self.layout.h:
            self.log("Restart the client to apply the new window height.")

        if game_pane_width:
            self._configured_game_w = game_pane_width

        if text_pane_width:
            self._configured_ui_w = text_pane_width

        if self._configured_game_w + self._configured_ui_w + self._configured_gutter != self._canvas_width:
            self.log("Restart the client to apply the new window width.")

        if font_name:
            self.text_font_name = font_name

        self._refresh_render_mode_layout()
        self.log(f"Settings applied: {chars_per_line} chars/line, game_w={game_pane_width}px, text_w={text_pane_width}px")

    def log(self, msg: str) -> None:
        self.human_terminal.append_text(msg)

    def handle_command(self, cmd: str) -> None:
        if self.shutdown.closing:
            return
        self.log(f"{cmd}")
        raw = cmd.strip()
        if self._character_creation and self._character_creation.active and raw:
            low = raw.lower()
            if low not in ("close-ui", "ui-help") and not low.startswith("create-char"):
                for line in self._character_creation.handle_input(raw):
                    self.log(line)
                return

        parts = raw.split()
        if not parts:
            if self._telnet and self._telnet.connected:
                try:
                    self._telnet.send_line("")
                except Exception as e:
                    self.log(f"Send failed: {e}")
            else:
                self.log("")  # Just show a blank line
            return

        verb = parts[0].lower()
        if verb == "ui-help":
            self.log("Commands: ui-help, list-connections, connect <name>, ui-list, logon <name>, create-char <...>, close-ui")
            self.log("Use Settings -> Connections to authenticate first")
            self.log("Display selects graphics, human text, human + agent, or agent + agent. Agent* means the agent is still running, even when hidden.")
            return
        if verb == "list-connections":
            self._handle_list_connections_command()
            return
        if verb == "connect":
            self._handle_connect_command(parts[1:])
            return
        if verb == "create-char":
            self._handle_create_character_command(parts[1:])
            return

        if verb == "ui-list":
            if not self._auth_data:
                self.log("Please authenticate first via Settings -> Connections")
                return

            self.log(" ")
            self.log("Available characters:")
            for character in self._auth_data.playerCharacterList:
                character_class = getattr(character, "characterClass", getattr(character, "character_class", "Unknown"))
                self.log(f"- {character.name} (Level {character.level} {character.race} {character_class})")
            return

        if verb == "logon":
            if len(parts) < 2:
                self.log("Usage: logon <characterName>")
                return

            if not self._auth_data:
                self.log("Please authenticate first via Settings -> Connections")
                return

            char_name = parts[1]
            agent_characters = {name.casefold() for slot, session in self.agents.items() if session.controller.active and self._same_game_endpoint(slot) for name in (session.character_name, *session.logon_requests.values()) if name}
            if char_name.casefold() in agent_characters:
                self.log("That character is already selected by the agent runtime.")
                return
            selected_char = None
            for char in self._auth_data.playerCharacterList:
                if char.name.lower() == char_name.lower():
                    selected_char = char
                    break

            if not selected_char:
                self.log(f"Character '{char_name}' not found. Use 'ui-list' to see available characters.")
                return

            try:
                t = self._ensure_telnet()
                self.log(f"Connecting to {self._telnet_host}:{self._telnet_port} as {selected_char.name}...")

                # Build payload for server
                payload = { "accountId": self._auth_data.id, "characterId": selected_char.id, "characterName": selected_char.name }

                # Send as "logon <JSON>"
                payload_json = json.dumps(payload)
                t.send_line(f"logon {payload_json}")
                self._human_character_name = selected_char.name

            except Exception as e:
                self.log(f"Logon failed: {e}")
            return

        if verb == "close-ui":
            self.log("Quitting the game. Goodbye!")
            self.close_app()
            return

        if self._telnet and self._telnet.connected:
            try:
                self._telnet.send_line(cmd)
            except Exception as e:
                self.log(f"Send failed: {e}")
        else:
            self.log("Unknown command. Type 'help'. (Not connected to telnet session.)")

    def _create_char_help(self) -> None:
        if not self._character_creation:
            self.log("Please authenticate first via Settings -> Connections")
            return
        for line in self._character_creation.help_lines():
            self.log(line)

    def _handle_list_connections_command(self) -> None:
        connections = self.connection_settings.list_saved_connections()
        if not connections:
            self.log("No saved connections found.")
            return

        self.log("Saved connections:")
        for connection in connections:
            name = str(connection.get("name", "Unnamed")).strip() or "Unnamed"
            server_url = str(connection.get("server_url", "")).strip()
            api_port = str(connection.get("api_port", "")).strip()
            telnet_host = str(connection.get("telnet_host", "")).strip()
            telnet_port = str(connection.get("telnet_port", "")).strip()
            self.log(f"- {name} | auth={server_url}:{api_port} | telnet={telnet_host}:{telnet_port}")

    def _handle_connect_command(self, args: list[str]) -> None:
        if not args:
            self.log("Usage: connect <connection-name>")
            return

        connection_name = " ".join(args).strip()
        try:
            self.connection_settings.connect_saved_connection(connection_name)
            self.log(f"Connected using saved connection '{connection_name}'.")
        except Exception as e:
            self.log(f"Connect failed: {e}")

    def _handle_create_character_command(self, args: list[str]) -> None:
        if not self._auth_data:
            self.log("Please authenticate first via Settings -> Connections")
            return
        if not self._character_creation:
            self._character_client = CharacterClient(self._api_base_url, auth_client=self.connection_settings.auth_client)
            if not self._prepare_character_creation():
                return

        action = args[0].lower() if args else "help"
        if action == "help":
            self._create_char_help()
            return
        if action == "cancel":
            for line in self._character_creation.cancel():
                self.log(line)
            return
        if action == "show":
            for line in self._character_creation.show_lines():
                self.log(line)
            return
        if action == "submit":
            character = self._character_creation.build_player_character()
            if character is None:
                self.log("Character creation is not complete yet.")
                return
            payload = self._character_creation.build_payload_dict()
            if payload is None:
                self.log("Character creation payload could not be built.")
                return
            self.log("Character creation payload:")
            self.log(json.dumps(payload))
            self._submit_character_payload(payload)
            return
        if action == "start":
            for line in self._character_creation.start():
                self.log(line)
            return
        self._create_char_help()

    def _submit_character_payload(self, payload: PlayerCharacter | dict) -> None:
        payload_json = payload.to_json() if isinstance(payload, PlayerCharacter) else json.dumps(payload)
        try:
            result = self._character_client.post_json(self.ENDPOINTS["characters"], payload_json)
            self._refresh_player_character_list()
            self.log("Character creation request submitted.")
            if isinstance(result, dict):
                name = result.get("name", payload.name if isinstance(payload, PlayerCharacter) else payload.get("name", ""))
                self.log(f"Created character: {name}")
            self.log("Use 'ui-list' after reconnect/auth refresh if your new character is not yet shown.")
        except HTTPError as e:
            response = getattr(e, "response", None)
            status_code = getattr(response, "status_code", None)
            if isinstance(status_code, int) and status_code >= 400:
                self.log(f"Character creation payload on HTTP {status_code}:")
                self.log(payload_json)
                response_text = getattr(response, "text", "")
                if response_text:
                    self.log(f"Character creation error response: {response_text}")
                    print(f"Payload for failed request: {payload_json}")
            self.log(f"Character creation submit failed: {e}")
        except Exception as e:
            self.log(f"Character creation submit failed: {e}")
            print(f"Payload for failed request: {payload_json}")

    def _refresh_player_character_list(self) -> None:
        if not self._auth_data:
            return
        try:
            characters = self._character_client.fetch_json(f"/characters/account/{self._auth_data.id}")
            if isinstance(characters, list):
                self._auth_data.playerCharacterList = [ PlayerCharacter.from_dict(character, from_camel_case=True) for character in characters if isinstance(character, dict) ]
        except Exception as e:
            self.log(f"Unable to refresh character list from API: {e}")

    def _ensure_telnet(self) -> TelnetClient:
        if self._telnet is None:
            self._telnet = TelnetClient(TelnetConfig(host=self._telnet_host, port=self._telnet_port), on_status=self._status_messages.put)
        if not self._telnet.connected:
            self._telnet.connect()
        return self._telnet

    def toggle_graphics(self) -> None:
        self.set_display_mode(DisplayMode.HUMAN_TEXT if self._show_graphics else DisplayMode.HUMAN_GRAPHICS)

        if self._show_graphics:
            self.log("Graphics enabled. Game board restored.")
        else:
            self.log("Graphics disabled. Telnet client is now the only rendered pane.")

    def _refresh_render_mode_layout(self, mode: DisplayMode | None = None) -> None:
        self.layout.configure(self.layout.mode if mode is None else mode, total_width=self._canvas_width, graphics_width=self._configured_game_w, gutter=self._configured_gutter, agent_fraction=self.display_preferences.agent_fraction)
        self.menu_bar.width = self.layout.w
        for bounds, current in ((self.human_bounds, self.layout.human_bounds), (self.agent_bounds, self.layout.agent_bounds)):
            bounds.x, bounds.y, bounds.w, bounds.h = current.bounds()
        panes = {"human": (self.human_terminal, self.human_bounds)}
        if self.layout.mode == DisplayMode.AGENT_AGENT:
            self.agent2_bounds.x, self.agent2_bounds.y, self.agent2_bounds.w, self.agent2_bounds.h = self.layout.human_bounds.bounds()
            panes = {"agent": (self.agent_terminal, self.agent_bounds), "agent2": (self.agents["agent2"].terminal, self.agent2_bounds)}
        elif self.layout.mode == DisplayMode.HUMAN_AGENT:
            panes["agent"] = (self.agent_terminal, self.agent_bounds)
        self.terminal_focus.configure(panes)

    def set_display_mode(self, mode: DisplayMode) -> None:
        mode = DisplayMode(mode)
        self._refresh_render_mode_layout(mode)
        self._mount_components()
        self._update_graphics_menu_item_label()
        self.display_preferences.display_mode = self.layout.mode
        self._save_display_preferences()

    def set_agent_fraction(self, fraction: float) -> None:
        preferences = DisplayPreferences(self.layout.mode, fraction)
        preferences.validate()
        self.display_preferences.agent_fraction = fraction
        self._refresh_render_mode_layout()
        self._save_display_preferences()

    def _save_display_preferences(self) -> None:
        try:
            self.display_preferences.save(self.install_dir)
        except (OSError, ValueError, TypeError) as error:
            self.log(f"Display preference could not save ({type(error).__name__}).")

    def _handle_agent_command(self, command: str) -> None:
        self.agent_commands.dispatch(command)

    def _mount_components(self) -> None:
        self.app.clear_components()

        if self._show_graphics:
            self.app.add(GameWorld())

        self.app.add(self.terminal_focus)
        if self.layout.mode != DisplayMode.AGENT_AGENT:
            self.app.add(TextPane(terminal=self.human_terminal, rect=self.human_bounds, text_renderer=TextRenderer(), focus=self.terminal_focus))
            self.app.add(InputCommand(terminal=self.human_terminal, gate=self.gate, on_command=self.handle_command, focus=self.terminal_focus))

        if self.layout.gutter:
            self.app.add(Divider())

        if self.layout.mode in (DisplayMode.HUMAN_AGENT, DisplayMode.AGENT_AGENT):
            slots = ("agent", "agent2") if self.layout.mode == DisplayMode.AGENT_AGENT else ("agent",)
            for slot in slots:
                session = self.agents[slot]
                bounds = self.agent_bounds if slot == "agent" else self.agent2_bounds
                self.app.add(TextPane(terminal=session.terminal, rect=bounds, text_renderer=TextRenderer(), title="AGENT / COMMAND", focus=self.terminal_focus, header=lambda slot=slot: self._agent_header(slot)))
                self.app.add(InputCommand(terminal=session.terminal, gate=self.gate, on_command=session.commands.dispatch, focus=self.terminal_focus))
        self.app.add(UIOverlay(menu_bar=self.menu_bar, message_dialog=self.message_dialog, connection_settings=self.connection_settings, display_settings=self.display_settings, agent_settings=self.agent_settings, extra_modals=(self.agents["agent2"].settings_pane,)))
        self.app.add(Cursor(cursor_renderer=CursorRenderer()))

    def _update_graphics_menu_item_label(self) -> None:
        for mode, item in getattr(self, "_display_mode_items", {}).items():
            item.label = ("[x] " if self.layout.mode == mode else "[ ] ") + self._display_mode_labels[mode]
        if self._toggle_graphics_menu_item is None:
            return
        self._toggle_graphics_menu_item.label = "Hide Graphics" if self._show_graphics else "Show Graphics"

    def _setup_menus(self) -> None:
        file_menu = self.menu_bar.add_menu("File")
        file_menu.add_item("Close", self.close_app)
        display_menu = self.menu_bar.add_menu("Display")
        self._display_mode_labels = {DisplayMode.HUMAN_GRAPHICS: "Human + Graphics", DisplayMode.HUMAN_TEXT: "Human Text Only", DisplayMode.HUMAN_AGENT: "Human + Agent", DisplayMode.AGENT_AGENT: "Agent + Agent"}
        self._display_mode_items = {}
        for mode, label in self._display_mode_labels.items():
            display_menu.add_item(label, lambda mode=mode: self.set_display_mode(mode))
            self._display_mode_items[mode] = display_menu.items[-1]
        self._update_graphics_menu_item_label()
        split_menu = self.menu_bar.add_menu("Split")
        for percent in (40, 50, 60):
            split_menu.add_item(f"Agent width {percent}%", lambda percent=percent: self.set_agent_fraction(percent / 100))
        self._agent_menu_items = {}
        for slot, label in (("agent", "Agent"), ("agent2", "Agent 2")):
            menu = self.menu_bar.add_menu(label)
            menu.add_item("Settings", lambda slot=slot: self.show_agent_settings(slot))
            menu.add_item("Start Agent", lambda slot=slot: self.start_agent(slot))
            start_item = menu.items[-1]
            menu.add_item("Stop Agent", lambda slot=slot: self.stop_agent(slot))
            stop_item = menu.items[-1]
            stop_item.enabled = False
            menu.add_item("Status", lambda slot=slot: self.show_agent_status(slot))
            self._agent_menu_items[slot] = (menu, start_item, stop_item)
        self._agent_menu, self._agent_start_item, self._agent_stop_item = self._agent_menu_items["agent"]
        settings_menu = self.menu_bar.add_menu("Settings")
        settings_menu.add_item("Connections", self.show_connection_settings)
        settings_menu.add_item("Display", self.show_display_settings)
        pane_width = min(300, self.layout.w - 40)
        pane_height = 300
        pane_x = (self.layout.w - pane_width) // 2
        pane_y = (self.layout.h - pane_height) // 2

        self.message_dialog = MessageDialog()
        self.connection_settings = ConnectionSettings(pane_x, pane_y, pane_width, pane_height, self.message_dialog, on_connect_callback=self._on_connection_established, install_dir=self.install_dir)

        display_pane_height = min(380, self.layout.h - 20)
        display_pane_y = max(10, (self.layout.h - display_pane_height) // 2)

        self.display_settings = DisplaySettings(pane_x, display_pane_y, pane_width, display_pane_height, self.message_dialog, self, install_dir=self.install_dir)
        agent_width, agent_height = min(360, self.layout.w - 20), min(320, self.layout.h - 20)
        for slot, session in self.agents.items():
            session.settings_pane = AgentSettingsPane((self.layout.w - agent_width) // 2, max(10, (self.layout.h - agent_height) // 2), agent_width, agent_height, install_dir=self.install_dir, shared_connections_path=self.connection_settings.connections_path, slot=slot)
