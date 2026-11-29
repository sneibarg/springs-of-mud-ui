# Optional agent integration

The UI embeds the public agent runtime behind an optional dependency boundary. It supports three display modes, independent human/agent terminals, operator commands, settings, saved layout preferences, and coordinated shutdown. The [implementation plan](../reports/springs-of-mud-agentic-player_2026-11-29T145234.md) is the original design; [Terminals](Terminals.md) documents the rendering and focus contracts.

## Use the agent console

1. Install the optional package as described below and run `venv/Scripts/python.exe src/springs-of-mud-ui.py --install-dir C:/path/to/client-data`.
2. Open **Agent → Settings**. Enter the enabled service-defined agent name, authentication/content/game/KM/NLP endpoints, and a saved-connections path. Save. An existing UI connections catalog can contain a separate saved profile for the agent's service-defined account. Blank storage fields disable catalog loading or local checkpoints.
3. Choose **Agent → Start Agent**. It opens the agent pane and starts the worker in idle mode. Starting may access the Agents and KM services. It never starts gameplay automatically, including when restoring a saved agent display mode.
4. In the agent input, run `agent-connect` to select the matching account profile, or `connect <profile-name>` to select a named saved profile. Then use `list`, `logon <configured-character-name>`, and `play`. `idle`, `bootstrap`, `memory`, and `output` retain the runtime CLI meanings. `agent-status` shows lifecycle, mode, login, command ownership, dropped-event count, and pending requests. `ui-help` lists the commands.
5. Click an input box or press Tab to choose which terminal receives input. Human gameplay commands stay in the human pane. Unknown agent commands are rejected by the runtime grammar; they are never forwarded to the human session or a shell.

The Display menu switches between Human + Graphics, Human Text Only, and Human + Agent. Split selects an agent width of 40%, 50%, or 60%; geometry preserves the initialized canvas and clamps both inputs to usable widths. Mode and split save immediately under the installation directory. Saving ordinary display settings preserves these preferences. Older settings default to graphics and a 50% agent split. The restored mode is applied before engine initialization, without starting the runtime.

Hiding the agent pane leaves its worker running and events being drained. `Agent*` in the menu indicates a running worker; Agent → Status opens its console. **Stop Agent** requests cleanup without closing the human connection. A new Start after cleanup creates a fresh runtime. Settings changes apply on the next start. Known selected and pending character collisions on the same configured game endpoint are refused; the runtime replacement policy is also `N`. Endpoint aliases are not DNS-normalized by this local guard.

`output file` writes to `<install-dir>/session.txt`; relative explicit paths resolve against the installation directory, including paths containing spaces. `output file off` remains the disable command. Game output retains the runtime's filtering and `output on/off` behavior. Agent commands are echoed by verb only, preventing argument/credential echo; the editor's local history still retains the operator's typed commands.

The UI drains at most 32 runtime events and four operation completions per frame, even when hidden. Raw operation lifecycle events do not duplicate CLI replies. Ordinary events are limited to 2,048 display characters each and command replies to 8,192, followed by a truncation marker. Bootstrap and persistence events use structured fields. An event-overflow notice is explicit; authoritative status, futures, and the final shutdown result remain independent of that lossy display stream.

## Environment and installation

Use Python 3.10 or newer for agent integration. The repository's `venv` currently uses Python 3.14; its `.venv` uses Python 3.9 and cannot host the companion package. Choose the interpreter explicitly. The manifests pin the locally observed UI versions and companion metadata version, not a claim that a package is published on a public index.

Install human UI dependencies with:

```powershell
venv/Scripts/python.exe -m pip install -r requirements.txt
```

The agent library must come from a trusted build of `springs-of-mud-agentic-player` that exposes the API in its `docs/reference/AgentRuntime.md`. Its current distribution name/version is `som-agentic-player==0.1.0`. Obtain its wheel from the companion's build/release workflow, put it in a local wheel directory, then install:

```powershell
venv/Scripts/python.exe -m pip install --find-links C:/path/to/wheels -r requirements-agent.txt
```

For development, an editable installation can replace the wheel, using the same interpreter:

```powershell
venv/Scripts/python.exe -m pip install -e ../springs-of-mud-agentic-player
venv/Scripts/python.exe -m pip install -r requirements-agent.txt
```

An editable install writes package metadata in the companion checkout; use its normal development environment/workflow when that is undesirable. The UI does not add sibling source directories to `sys.path`, copy runtime code, invoke the standalone CLI, or open a local control listener. Importing `ui.agent` or its controller/settings modules does not import `som_agentic_player`, initialize Pyxel, or access services. The optional API loads only when building runtime configuration or starting an agent. Missing packages and Python versions are reported through `AgentIntegrationError` with safe text.

`requests` and Pyxel are pinned in `requirements.txt`. PyYAML and the runtime's other dependencies are owned by the companion wheel's metadata. The optional package's Python minimum and these UI pins still need a combined live-service and graphical validation before release.

## Settings

`AgentSettings` loads/saves `<absolute-install-dir>/resources/agent_runtime.json`. A missing file returns an unconfigured draft; saving or starting requires a nonempty agent name. Loading/construction makes no directories and starts no network access. Saving validates locally and atomically replaces the JSON file. Unsupported fields are rejected, so credentials, tokens, and authentication response objects are not a supported settings format.

Example nonsecret configuration:

```json
{
  "agent_name": "Example Agent",
  "auth_base_url": "http://localhost:8169",
  "login_path": "/api/auth/login",
  "api_base_url": "http://localhost:9080",
  "telnet_host": "localhost",
  "telnet_port": 6969,
  "km_base_url": "http://localhost:9081",
  "ollama_base_url": "http://localhost:9081",
  "connections_path": "resources/connections.json",
  "checkpoint_directory": null
}
```

URLs for authentication, content, KM, and NLP are separate. URLs with embedded credentials, queries, or fragments are rejected. Optional paths can be absolute or installation-relative; drive-relative paths are invalid. `null` disables a saved catalog or local checkpoint storage. Existing saved connection credentials remain in their existing untracked catalog, never in this configuration. Set the service-defined agent name; account/persona/character remain controlled by the Agents service.

`settings.to_config(install_dir)` calls the public `AgentConfig.from_mapping` with an explicit absolute base directory. It fixes initial bootstrap and operator listener to disabled, collection fixture path to null, and replacement policy to `N`. It forwards local checkpoint preference independently of KM export. The companion remains the authority for runtime-specific validation. Saving settings works without installing the optional library; canonical runtime validation happens when preparing a start.

`AgentSettingsPane(x, y, width, height, install_dir=...)` is a configuration-only modal using the existing fields, buttons, graphics context, and injectable key source. It needs at least 240 by 180 pixels. Agent, Game, Services, and Storage tabs keep the form within that size. Save validates and persists; Close hides it. It is registered with `UIOverlay` and `ModalGate` so opening, closing, or typing into it cannot also reach terminal input. It has no passwords or runtime-start side effects. Blank storage fields mean disabled; use forward slashes with the existing text input widget.

## Controller contract

Construct `AgentRuntimeController()` on the UI thread. `start(settings, install_dir)` validates/builds configuration, creates a fresh public runtime, and returns its readiness future immediately. Do not wait on that future in a frame. `submit(command)` and `connect(connection_name=None)` return tracked operation futures. At most 128 operations may be tracked; rejected/cancelled/completed operations release slots when polled.

Call `poll(max_events=100, max_completions=16)` every frame, including while the pane is hidden. It returns `AgentRuntimeUpdate` deliveries with a runtime generation and optional request ID. It checks only completed futures, drains bounded events, refreshes `status`, and checks shutdown with `join(timeout=0)`. Readiness failures expose an exception class rather than raw exception text. Operation failures expose typed codes/retryability. It performs no UI writes or worker callbacks.

Use `command_result` for the CLI reply exactly once. Raw `operation_*` runtime events provide progress/correlation and must not also be rendered as completion replies. `startup_ready` is not a login-success guarantee. `transcript_gap` reports event-buffer loss; futures and status remain authoritative. Structured public runtime event/result data passes through without parsing message text. Update envelopes are frozen; their data follows the runtime's snapshot contract and should be treated as read-only.

`request_stop()` is idempotent. Keep polling until `active` is false and `result` holds the final runtime result, including cleanup errors and persistence outcomes. No timeout-based success is inferred. Pending operation completions must also be polled before restarting. `start` then creates a new instance and increments generation, so request IDs reused by a new worker remain distinguishable. The controller never closes the human connection. `AgentCommandHandler` owns operator routing and transcript presentation; `MudClientUI` coordinates the two sessions and queues telnet status notifications back onto the UI thread.

## Shutdown

File Close, human `close-ui`, the engine context quit callback, and Escape request `ClientShutdown`. New input is suspended while frames continue polling and showing the stopping state. When agent cleanup and pending operation deliveries finish, the human connection closes and the engine quits. Stop Agent alone leaves the human session open. Final KM export, checkpoint state, cleanup errors, and exit code are retained independently of event overflow and rendered in the agent console.

An app-loop `finally` also requests and joins cleanup if the loop returns, raises, or unwinds for native close/Ctrl+C. After the window is gone it uses zero-timeout runtime joins and short waits until the worker finishes; it does not declare a still-running worker stopped after a deadline. Cleanup failures are logged using safe classifications, and the CLI exits nonzero. Native interaction depends on the engine unwinding the Python loop; forced process termination cannot run Python cleanup. Graceful stop cannot interrupt an in-flight blocking runtime request, so configured runtime network deadlines still apply.

Tests inject `runtime_factory(agent_name, config)` and `config_factory(mapping, base_directory=...)`, avoiding the optional package and network. To run boundary tests:

```powershell
venv/Scripts/python.exe -m unittest tests.test_agent_settings tests.test_agent_runtime_controller tests.test_agent_settings_pane
```

An optional package contract test in `tests.test_agent_settings` builds public configuration without starting the runtime when the distribution is installed. These tests do not prove live service connectivity or graphical event-loop behavior.

See [Testing](Testing.md) for complete validation and live-service acceptance checks. The optional installed-package contract check skips when the companion distribution is absent; fake runtimes verify the UI contract without live services.
