from __future__ import annotations

from pathlib import Path

from ui.agent.AgentIntegrationError import AgentIntegrationError


class AgentCommandHandler:
    """Translate agent-pane input into public runtime requests and bounded output."""

    def __init__(self, controller, terminal, install_dir, *, start, stop, before_submit=None, on_submitted=None, default_output_file: str = "session.txt"):
        self.controller = controller
        self.terminal = terminal
        self.install_dir = Path(install_dir).resolve()
        self.start = start
        self.stop = stop
        self.before_submit = before_submit
        self.on_submitted = on_submitted
        self.default_output_file = default_output_file

    def dispatch(self, command: str) -> None:
        text = command.strip()
        if not text:
            return
        parts = text.split(maxsplit=1)
        verb, argument = parts[0].lower(), parts[1] if len(parts) == 2 else ""
        allowed = {"ui-help", "agent-start", "agent-stop", "agent-status", "agent-connect", "connect", "list", "logon", "play", "idle", "bootstrap", "explore", "memory", "evidence", "output"}
        self.terminal.append_text("> " + (verb if verb in allowed else "[invalid command]"))
        try:
            if any(ord(character) < 32 for character in text):
                raise AgentIntegrationError("invalid_command", "Use one operator command per line.")
            if verb in {"ui-help", "agent-start", "agent-stop", "agent-status", "agent-connect"} and argument:
                raise AgentIntegrationError("invalid_command", "This UI command takes no arguments.")
            if verb == "ui-help":
                self.terminal.append_text("Agent controls: agent-start, agent-stop, agent-status, agent-connect.\nRuntime commands: connect <profile>, list, logon <character>, play, idle, bootstrap, explore [on|off|cautious|steady|bold], memory, evidence review [id|offset], evidence discard <id|all>, output [on|off|file [path|off]].\nEvidence: review lists queued records; use an offset for another page or an id for details. Discard dismisses review items; KM acceptance is unchanged.\nThe human pane sends game commands. Hiding this pane does not stop the agent.")
                return
            if verb == "agent-start":
                self.start()
                return
            if verb == "agent-stop":
                self.stop()
                return
            if verb == "agent-status":
                self.show_status()
                return
            if self.before_submit is not None:
                self.before_submit(verb, argument)
            if verb == "agent-connect":
                future = self.controller.connect()
            else:
                if verb == "output":
                    words = argument.split(maxsplit=1)
                    if words and words[0].lower() == "file":
                        destination = words[1].strip() if len(words) == 2 else self.default_output_file
                        if destination.lower() != "off":
                            path = Path(destination)
                            if path.drive and not path.is_absolute():
                                raise AgentIntegrationError("invalid_path", "Session file paths cannot be drive-relative.")
                            if not path.is_absolute():
                                path = self.install_dir / path
                            text = f"output file {path.resolve()}"
                future = self.controller.submit(text)
            if future.accepted:
                if self.on_submitted is not None:
                    self.on_submitted(future, verb, argument)
                self.terminal.append_text(f"Queued #{future.request_id}: {future.operation}.")
        except (AgentIntegrationError, ValueError, OSError) as error:
            message = str(error) if isinstance(error, AgentIntegrationError) else f"Command could not be submitted ({type(error).__name__})."
            self.terminal.append_text(message)

    def show_status(self) -> None:
        status = self.controller.status
        if status is None:
            self.terminal.append_text("Agent runtime is starting." if self.controller.active else "Agent runtime has not started.")
        else:
            self.terminal.append_text(f"Agent: {status.agent_name}; state: {status.state}; mode: {status.mode}; logged on: {status.logged_on}; command owner: {status.command_owner}; dropped events: {status.dropped_events}; pending: {self.controller.pending_count}.")
        auth_base_url = getattr(self.controller, "auth_base_url", None)
        if isinstance(auth_base_url, str):
            self.terminal.append_text(f"Running agent auth fallback: {auth_base_url}; catalog: {self.controller.connections_path or 'disabled'}.")

    def render_update(self, update) -> None:
        if update.generation != self.controller.generation or update.kind.startswith("operation_") or update.kind in {"ready", "stopped"}:
            return
        message = update.message
        if update.kind == "command_failed":
            guidance = {"not_authenticated": "In the agent pane, run agent-connect or connect <profile> and wait for the authenticated-account reply before logon.", "connection_not_found": "Check the selected profile name in the shared UI connections catalog shown under Agent -> Settings -> Storage. Restart the agent after catalog changes.", "authentication_failed": "Check the selected UI connection profile and its credentials, plus the runtime Authentication URL fallback. A queued connect request is not a completed login."}
            if update.code in guidance:
                message += " " + guidance[update.code]
            auth_base_url = getattr(self.controller, "auth_base_url", None)
            if update.code == "authentication_failed" and isinstance(auth_base_url, str):
                message += f" Running agent auth fallback: {auth_base_url}. Settings are captured at agent start; restart the UI to reload externally edited settings."
            message += " Retry is available." if update.retryable else ""
        if update.kind == "bootstrap_progress":
            progress = update.data.get("bootstrap", {})
            message = f"Bootstrap: {progress.get('status', 'pending')}; required records: {progress.get('required_count', 0)}."
        if update.kind in {"persistence", "shutdown_result"}:
            persistence = update.data.get("persistence", {}) if update.kind == "shutdown_result" else update.data
            export, checkpoint = persistence.get("km_export", {}), persistence.get("checkpoint", {})
            checkpoint_state = "disabled" if checkpoint.get("enabled") is False else str(checkpoint.get("writes", 0)) + " write(s)"
            message += f" KM export: {export.get('status', 'unknown')}; checkpoints: {checkpoint_state}; checkpoint error: {checkpoint.get('error') or 'none'}."
        if update.kind == "shutdown_result":
            message += f" Exit code: {update.data.get('exit_code')}."
            for error in update.data.get("cleanup_errors", ()):
                message += f" Cleanup: {error}."
        limit = 8192 if update.kind == "command_result" else 2048
        self.terminal.append_text(message[:limit] + ("\n[Display truncated]" if len(message) > limit else ""))
