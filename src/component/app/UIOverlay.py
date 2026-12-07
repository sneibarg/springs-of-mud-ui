from __future__ import annotations
from dataclasses import dataclass

from component.menu import MenuBar
from component.modal.MessageDialog import MessageDialog
from ui.panes.ConnectionSettings import ConnectionSettings
from ui.panes.DisplaySettings import DisplaySettings


@dataclass
class UIOverlay:
    update_priority = -100
    menu_bar: MenuBar
    message_dialog: MessageDialog
    connection_settings: ConnectionSettings
    display_settings: DisplaySettings
    z_index: int = 30
    agent_settings: object | None = None
    extra_modals: tuple = ()

    def modals(self):
        return tuple(modal for modal in (self.message_dialog, *self.extra_modals, self.agent_settings, self.display_settings, self.connection_settings) if modal is not None)

    def update(self, ctx) -> None:
        for modal in self.modals():
            if modal.visible:
                ctx.input_consumed = True
                modal.update(ctx)
                return
        blocked = self.menu_bar.blocks_terminal_input(ctx)
        self.menu_bar.update(ctx)
        ctx.input_consumed = blocked or self.menu_bar.blocks_terminal_input(ctx) or any(modal.visible for modal in self.modals())

    def draw(self, ctx) -> None:
        self.menu_bar.draw(ctx)
        self.connection_settings.draw(ctx)
        self.display_settings.draw(ctx)
        if self.agent_settings is not None:
            self.agent_settings.draw(ctx)
        for modal in self.extra_modals:
            modal.draw(ctx)
        self.message_dialog.draw(ctx)
