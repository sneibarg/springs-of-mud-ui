import logging


class ClientShutdown:
    """One idempotent close path; runtime progress is polled by the UI owner."""

    def __init__(self, controller, close_human, quit_window, *, additional_controllers=()):
        self.controller = controller
        self.controllers = tuple(dict.fromkeys((controller, *additional_controllers)))
        self.close_human = close_human
        self.quit_window = quit_window
        self.closing = False
        self.finished = False
        self.exit_code = 0

    def request(self) -> None:
        if not self.closing:
            self.closing = True
            for controller in self.controllers:
                controller.request_stop()

    def poll(self, *, quit_window: bool = True) -> None:
        if not self.closing or self.finished or any(controller.active or controller.pending_count for controller in self.controllers):
            return
        for controller in self.controllers:
            result = controller.result
            if result is not None:
                self.exit_code = max(self.exit_code, result.exit_code)
                if result.exit_code:
                    logging.getLogger(__name__).error("Agent shutdown failed: %s; cleanup: %s", result.error, result.cleanup_errors)
        try:
            self.close_human()
        except Exception as error:
            self.exit_code = 1
            logging.getLogger(__name__).error("Human connection cleanup failed (%s)", type(error).__name__)
        self.finished = True
        if quit_window:
            self.quit_window()
