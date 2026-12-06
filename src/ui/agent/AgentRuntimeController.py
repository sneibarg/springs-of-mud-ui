from __future__ import annotations

from concurrent.futures import CancelledError

from ui.agent.AgentIntegrationError import AgentIntegrationError
from ui.agent.AgentRuntimeUpdate import AgentRuntimeUpdate
from ui.agent.AgentSettings import AgentSettings
from ui.agent.RuntimeDependency import load_agent_api


class AgentRuntimeController:
    """UI-thread owner of one runtime. Call poll even when its pane is hidden.

    No callback executes on the worker and no poll waits for worker progress.
    Factories allow boundary tests without Pyxel, the optional package, or services.
    """

    def __init__(self, *, runtime_factory=None, config_factory=None, max_pending: int = 128):
        if type(max_pending) is not int or not 1 <= max_pending <= 128:
            raise ValueError("max_pending must be between 1 and 128")
        self._runtime_factory = runtime_factory
        self._config_factory = config_factory
        self._max_pending = max_pending
        self._runtime = None
        self._readiness = None
        self._readiness_reported = False
        self._pending = {}
        self._stopping = False
        self._dropped_events = 0
        self._agents_endpoint = None
        self._km_base_url = None
        self.auth_base_url = None
        self.connections_path = None
        self.generation = 0
        self.status = None
        self.result = None

    @property
    def pending_count(self) -> int:
        return len(self._pending)

    @property
    def active(self) -> bool:
        return self._runtime is not None and self.result is None

    @property
    def stopping(self) -> bool:
        return self._stopping

    def start(self, settings: AgentSettings, install_dir):
        if self.active or self._pending:
            raise AgentIntegrationError("runtime_busy", "Stop and poll the previous agent runtime before restarting.")
        config = settings.to_config(install_dir, config_factory=self._config_factory)
        factory = self._runtime_factory if self._runtime_factory is not None else load_agent_api().AgentRuntime
        runtime = factory(settings.agent_name, config)
        self._agents_endpoint = settings.api_base_url.rstrip("/") + getattr(config, "agents_path", "/api/v1/agents")
        self._km_base_url = settings.km_base_url.rstrip("/")
        self.auth_base_url = settings.auth_base_url
        self.connections_path = getattr(config, "connections_path", settings.connections_path)
        self.generation += 1
        self._runtime = runtime
        self._readiness = None
        self._readiness_reported = False
        self._stopping = False
        self._dropped_events = 0
        self.status = None
        self.result = None
        try:
            self._readiness = runtime.start()
        except Exception:
            self._stopping = True
            runtime.request_stop()
            raise AgentIntegrationError("startup_failed", "Agent worker could not start; poll for cleanup before retrying.") from None
        return self._readiness

    def _require_runtime(self):
        if not self.active or self._stopping:
            raise AgentIntegrationError("runtime_unavailable", "Start an agent runtime before submitting commands.")
        if len(self._pending) >= self._max_pending:
            raise AgentIntegrationError("queue_full", "Wait for pending agent operations to finish.")
        return self._runtime

    def submit(self, command: str):
        future = self._require_runtime().submit(command)
        self._pending[future.request_id] = future
        return future

    def connect(self, connection_name: str | None = None):
        future = self._require_runtime().connect(connection_name)
        self._pending[future.request_id] = future
        return future

    def request_stop(self) -> None:
        if self.active and not self._stopping:
            self._stopping = True
            self._runtime.request_stop()

    def poll(self, *, max_events: int = 100, max_completions: int = 16) -> list[AgentRuntimeUpdate]:
        for value in (max_events, max_completions):
            if type(value) is not int or value < 1:
                raise ValueError("Poll budgets must be positive integers")
        if self._runtime is None:
            return []
        updates = []
        if self._readiness is not None and not self._readiness_reported and self._readiness.done():
            self._readiness_reported = True
            if self._readiness.cancelled():
                updates.append(self._update("startup_cancelled", "Agent startup was cancelled.", code="cancelled"))
            else:
                error = self._readiness.exception()
                if isinstance(error, CancelledError):
                    updates.append(self._update("startup_cancelled", "Agent startup was cancelled.", code="cancelled"))
                elif error is not None:
                    message = f"Agent startup failed ({type(error).__name__})."
                    if type(error).__name__ == "AgentStoreError":
                        message += f" Could not load agent details from {self._agents_endpoint}. Check Agent -> Settings -> Services -> Content API URL and service availability. Human connect does not change agent endpoints."
                    elif type(error).__name__ == "KmError":
                        message += f" KM player initialization failed using {self._km_base_url}. Check Agent -> Settings -> Services -> Knowledge Machine URL. The runtime should create a missing player automatically."
                        if str(error).endswith("exists but is not a Som-Agentic-Player"):
                            message += " The runtime rejected the existing instance type before attempting creation; first-time KM placeholders require compatible runtime initialization."
                    updates.append(self._update("startup_failed", message, code="startup_failed"))
                else:
                    updates.append(self._update("startup_ready", "Agent runtime is ready and idle. In the agent pane, run agent-connect or connect <profile>, wait for the authenticated-account reply, then logon <character> and play."))
        self.status = self._runtime.status()
        dropped = self.status.dropped_events
        if dropped > self._dropped_events:
            updates.append(self._update("transcript_gap", f"Agent event buffer dropped {dropped - self._dropped_events} event(s).", data={"dropped_events": dropped}))
        self._dropped_events = dropped
        for event in self._runtime.poll_events(max_events=max_events):
            updates.append(self._update(event.kind, event.message, request_id=event.request_id, operation=event.operation, code=event.code, retryable=event.data.get("retryable", False), data=event.data))
        completed = 0
        for request_id, future in list(self._pending.items()):
            if completed >= max_completions:
                break
            if not future.done():
                continue
            del self._pending[request_id]
            completed += 1
            try:
                result = future.result()
            except CancelledError:
                updates.append(self._update("command_cancelled", "Agent operation was cancelled.", request_id=request_id, operation=future.operation, code="cancelled"))
            except Exception as error:
                code = getattr(error, "code", "execution_failed")
                updates.append(self._update("command_failed", f"Agent operation failed: {code}.", request_id=request_id, operation=future.operation, code=code, retryable=getattr(error, "retryable", False)))
            else:
                updates.append(self._update("command_result", result.message, request_id=request_id, operation=result.operation, data=result.data))
        if self.result is None and (self._stopping or self.status.state in ("stopping", "stopped", "failed")):
            self.result = self._runtime.join(timeout=0)
            if self.result is not None:
                updates.append(self._update("shutdown_result", "Agent runtime cleanup finished.", data={"exit_code": self.result.exit_code, "error": self.result.error, "cleanup_errors": self.result.cleanup_errors, "persistence": self.result.persistence}))
        return updates

    def _update(self, kind: str, message: str, **kwargs) -> AgentRuntimeUpdate:
        return AgentRuntimeUpdate(self.generation, kind, message, **kwargs)
