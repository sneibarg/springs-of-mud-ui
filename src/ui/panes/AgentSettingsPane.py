from __future__ import annotations

from dataclasses import asdict, replace

from component.button.Button import Button
from component.geometry.Rect import Rect
from component.input.TextInputField import TextInputField, TextInputModel
from component.modal.ModalFrame import ModalFrame
from component.render.TextField import TextField
from ui.agent.AgentSettings import AgentSettings


_PAGES = {"Agent": (("agent_name", "Agent name"), ("auth_base_url", "Authentication URL"), ("login_path", "Login path")), "Game": (("telnet_host", "Game host"), ("telnet_port", "Game port")), "Services": (("api_base_url", "Content API URL"), ("km_base_url", "Knowledge Machine URL"), ("ollama_base_url", "NLP URL")), "Storage": (("connections_path", "Saved connections path"), ("checkpoint_directory", "Checkpoint directory"))}


class AgentSettingsPane:
    """Configuration-only modal registered with UIOverlay and ModalGate.

    Save writes nonsecret settings, never starts a runtime, and needs no agent package.
    Blank storage fields disable saved-profile loading and local checkpoints.
    """

    def __init__(self, x: int, y: int, width: int, height: int, *, install_dir, settings: AgentSettings | None = None, keys=None, shared_connections_path=None, slot: str = "agent"):
        if width < 240 or height < 180:
            raise ValueError("Agent settings pane needs at least 240 by 180 pixels")
        self.install_dir = AgentSettings.install_directory(install_dir)
        AgentSettings.settings_path(self.install_dir, slot=slot)
        self.slot = slot
        self.x, self.y, self.width, self.height = x, y, width, height
        self.visible = False
        self.page = "Agent"
        self.status_message = ""
        self.status_color = 7
        self.shared_connections_path = str(shared_connections_path) if shared_connections_path is not None else None
        if settings is None:
            try:
                settings = AgentSettings.load(self.install_dir, slot=self.slot)
            except (OSError, ValueError, TypeError) as error:
                self.status_message = f"Settings could not load ({type(error).__name__})."
                self.status_color = 8
                settings = AgentSettings()
        if self.shared_connections_path is not None:
            settings = replace(settings, connections_path=self.shared_connections_path)
        self.settings = settings
        self.tf = TextField()
        self.frame = ModalFrame(Rect(x, y, width, height), "Agent Settings" if slot == "agent" else "Agent 2 Settings", text=self.tf)
        self.models = {}
        self.fields = {}
        values = asdict(settings)
        for rows in _PAGES.values():
            for row, (name, label) in enumerate(rows):
                model = TextInputModel(value="" if values[name] is None else str(values[name]))
                self.models[name] = model
                self.fields[name] = TextInputField(Rect(x + 12, y + 66 + row * 29, width - 24, 13), model, max_len=2048, text_field=self.tf, keys=keys)
        tab_width = (width - 24) // len(_PAGES)
        self.tabs = [Button(Rect(x + 12 + index * tab_width, y + 28, tab_width - 4, 16), name, 2, 3, lambda name=name: self.select_page(name)) for index, name in enumerate(_PAGES)]
        self.save_button = Button(Rect(x + 12, y + height - 42, 70, 16), "Save", 2, 3, self.save)
        self.close_button = Button(Rect(x + 92, y + height - 42, 70, 16), "Close", 2, 6, self.hide)

    def show(self) -> None:
        self.visible = True
        self._blur_fields()

    def hide(self) -> None:
        self.visible = False
        self._blur_fields()

    def select_page(self, name: str) -> None:
        if name not in _PAGES:
            raise ValueError("Unknown agent settings page")
        self._blur_fields()
        self.page = name

    def _blur_fields(self) -> None:
        for field in self.fields.values():
            field.blur()

    def save(self) -> bool:
        try:
            values = {name: model.value.strip() for name, model in self.models.items()}
            if self.shared_connections_path is not None:
                values["connections_path"] = self.shared_connections_path
            try:
                values["telnet_port"] = int(values["telnet_port"])
            except ValueError:
                raise ValueError("telnet_port must be between 1 and 65535") from None
            for name in ("connections_path", "checkpoint_directory"):
                values[name] = values[name] or None
            settings = AgentSettings.from_json(values)
            settings.save(self.install_dir, slot=self.slot)
        except ValueError as error:
            self.status_message = str(error)
            self.status_color = 8
            return False
        except OSError as error:
            self.status_message = f"Settings could not save ({type(error).__name__})."
            self.status_color = 8
            return False
        self.settings = settings
        self.status_message = "Settings saved. Start the agent separately."
        self.status_color = 11
        self._blur_fields()
        return True

    def update(self, ctx) -> None:
        if not self.visible:
            return
        if self.frame.did_close(ctx.input.mx, ctx.input.my, ctx.input.click):
            self.hide()
            return
        for tab in self.tabs:
            tab.update(ctx)
        for name, label in _PAGES[self.page]:
            if name != "connections_path" or self.shared_connections_path is None:
                self.fields[name].update(ctx)
        self.save_button.update(ctx)
        self.close_button.update(ctx)

    def draw(self, ctx) -> None:
        if not self.visible:
            return
        self.frame.draw(ctx)
        for tab in self.tabs:
            tab.draw(ctx)
        for row, (name, label) in enumerate(_PAGES[self.page]):
            if name == "connections_path" and self.shared_connections_path is not None:
                label = "UI connections catalog (shared)"
            self.tf.draw_text(ctx, x=self.x + 12, y=self.y + 56 + row * 29, text=label, col=7)
            self.fields[name].draw(ctx)
        if self.page == "Storage":
            hint = "Catalog shared with human terminal." if self.shared_connections_path is not None else "Blank disables; relative to install."
            self.tf.draw_text(ctx, x=self.x + 12, y=self.y + 119, text=hint, col=7)
            if self.height >= 220:
                self.tf.draw_text(ctx, x=self.x + 12, y=self.y + 131, text="Use forward slashes in paths.", col=7)
        self.save_button.draw(ctx)
        self.close_button.draw(ctx)
        self.tf.draw_text(ctx, x=self.x + 12, y=self.y + self.height - 17, text=self.status_message[:(self.width - 24) // self.tf.s.char_w], col=self.status_color)
