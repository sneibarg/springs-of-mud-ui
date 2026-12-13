# Optional agent integration

The UI embeds the public agent runtime behind an optional dependency boundary. It supports four display modes, independent human/agent terminals, operator commands, settings, saved layout preferences, and coordinated shutdown. The [implementation plan](../reports/springs-of-mud-agentic-player_2026-11-29T145234.md) is the original design; [Terminals](Terminals.md) documents the rendering and focus contracts.

## Use the agent console

1. Install the optional package as described below and run `.venv/Scripts/python.exe src/springs-of-mud-ui.py --install-dir C:/path/to/client-data`.
2. Open **Agent → Settings**. Enter the enabled service-defined agent name, authentication/content/game/KM/NLP endpoints. The Storage tab shows the human pane's shared connections catalog; it cannot select a different file. Save. That UI catalog can contain a separate profile for the agent's service-defined account. A blank checkpoint directory disables local checkpoints.
3. Choose **Agent → Start Agent**. It opens the agent pane and starts the worker in idle mode. Starting may access the Agents and KM services. It never starts gameplay automatically, including when restoring a saved agent display mode.
4. In the agent input, run `agent-connect` to select the matching account profile, or `connect <profile-name>` to select a named saved profile. Then use `list`, `logon <configured-character-name>`, and `play`. `explore` queries exploration; `explore on` or `explore cautious` enables cautious exploration, `explore steady` and `explore bold` select those risks, and `explore off` disables it. Exploration starts off and does not change idle/play. `idle`, `bootstrap`, `memory`, and `output` retain the runtime CLI meanings. `agent-status` shows lifecycle, mode, login, command ownership, dropped-event count, and pending requests. `ui-help` lists the commands.
5. Click an input box or press Tab to choose which terminal receives input. Human gameplay commands stay in the human pane. Unknown agent commands are rejected by the runtime grammar; they are never forwarded to the human session or a shell.

In either agent pane, `ui-help` shows a compact command index. Use `ui-help <command>` for that command's usage, options, and examples: `ui-help wk`, `ui-help bootstrap`, or `ui-help evidence`. Topic names ignore case. Help is local and works before starting the agent or installing the optional runtime; requesting help never executes the topic command. Unknown topics and extra arguments show guidance. The human pane retains its own UI command help.

`wk` browses the runtime's loaded world-knowledge snapshot. Use `wk root` to open the player frame or `wk frames` to list frames, then follow the reply's navigation commands. `ui-help wk` explains frame/assertion indices, nested value paths, pagination, and reference following. Browsing uses the existing worker queue, does not make new game/KM requests, and preserves idle/play mode. It requires a runtime build supporting `wk` and a loaded snapshot; logging on as the configured agent loads it in supporting builds.

`agent-start` starts the idle worker; it does not authenticate or log on. Enter `connect <profile>` in the agent pane and wait for its completed authenticated-account/character-list reply before `logon`. A `Queued` reply only acknowledges submission, and a successful human-pane connect does not authenticate the agent. The UI passes the same active `<install-dir>/resources/connections.json` used by the human pane as an absolute `AgentConfig.connections_path`; it does not use another checkout's catalog or an independent agent path. The companion authentication change makes the selected profile's `server_url` and credentials authoritative, matching the human pane. Agent Settings → Authentication URL is the fallback for profiles with no URL and for injected authentication. Profile telnet settings still choose the game endpoint. Human help uses `ui-list` for the authenticated character list; bare `list` remains a game command.

Use `evidence review` in either agent pane to list the first 20 queued review records across that agent's current and archived sessions. `evidence review <offset>` requests another page (the reply supplies `next_offset`), and `evidence review <id>` shows a record's full frame, parsed evidence, and sources. Copy the complete case-sensitive `stream-id:sequence` ID from the reply. `evidence discard <id>` dismisses one queued item; `evidence discard all` dismisses all active review items for that agent. Discard preserves the journal and audit and does not change KM acceptance or retract assertions. These commands run on the runtime worker without changing idle/play mode; their completion replies appear in the submitting pane. The existing 8,192-character reply display limit applies, with a truncation marker for longer replies. A runtime build implementing the evidence control grammar is required; older builds return `invalid_command`, even if they share the same package version.

In either agent pane, bare `bootstrap` reruns full bootstrap after logon. Add one optional, case-insensitive selector to refresh only that branch:

| Command | Refresh |
| --- | --- |
| `bootstrap commands` | Categories, available commands, and command help. |
| `bootstrap categories` | Help index and category enrichment. |
| `bootstrap help` | Help pages for known commands; discovers commands first when none are known. |
| `bootstrap areas` | Area catalog. |
| `bootstrap who` | Player roster. |
| `bootstrap look` | Current room and all configured room prompts. |
| `bootstrap items` | Fresh room observation and the items prompt. |
| `bootstrap exits` | Fresh room observation and the exits prompt. |
| `bootstrap mobs` | Fresh room observation and the mobs prompt. |

The runtime validates selectors and rejects unknown selectors or extra arguments. The UI queues the complete command and displays its completion or typed failure in the submitting pane, including while hidden. Selective refresh preserves idle/play mode, unrelated knowledge, and the full bootstrap attempt's progress and KM completion marker. It cannot finish an incomplete full bootstrap or replace full bootstrap before first play. Room refreshes may also request observed exits when missing from the fresh look; the runtime's defer/prompt settings still apply. A runtime distribution containing selective-bootstrap support is required. The locally installed `0.1.3` inspected for this integration still rejects bootstrap arguments, despite the updated companion source supporting them; install a refreshed companion distribution and restart the UI before live use.

The Display menu switches between Human + Graphics, Human Text Only, Human + Agent, and Agent + Agent. Split selects an agent width of 40%, 50%, or 60%; geometry preserves the initialized canvas and clamps both inputs to usable widths. Mode and split save immediately under the installation directory. Saving ordinary display settings preserves these preferences. Older settings default to graphics and a 50% agent split. The restored mode is applied before engine initialization, without starting the runtime.

### Two agent players

Choose **Display -> Agent + Agent** to put Agent 1 on the left and Agent 2 on the right. **Split** controls the left pane's width at 40%, 50%, or 60%. Clicking an input or pressing Tab changes keyboard focus. Each agent owns its runtime, operator input/history, transcript, scroll state, and settings. The human terminal is hidden in this mode; its connection and terminal state remain available when switching back.

Use **Agent -> Settings** for the first player and **Agent 2 -> Settings** for the second. Configure different enabled service-defined agent names, then start each with its own menu or `agent-start` in its pane. Starting either agent preserves an already selected Agent + Agent layout. Starting Agent 2 from another layout opens both panes. Display changes and saved-mode restoration never start workers automatically. Duplicate active agent definitions and known selected/pending character collisions on the same game endpoint are refused.

The first settings file remains `<install-dir>/resources/agent_runtime.json`; the second is `<install-dir>/resources/agent_runtime_2.json`. Both use the shared UI connections catalog. If enabling checkpoints, choose a separate directory for each agent. Bare `output file` writes to `session.txt` for Agent 1 and `session-agent2.txt` for Agent 2; explicit paths remain operator-selected.

Each Agent menu's Start, Stop, and Status controls target that agent only. Both runtimes continue to be polled while hidden. Closing the client stops both and waits for both cleanup results and pending operation deliveries before closing the human connection and window; either runtime's cleanup failure contributes to the client exit code.

Hiding the agent pane leaves its worker running and events being drained. `Agent*` in the menu indicates a running worker; Agent → Status opens its console. **Stop Agent** requests cleanup without closing the human connection. A new Start after cleanup creates a fresh runtime. Settings changes apply on the next start. Known selected and pending character collisions on the same configured game endpoint are refused; the runtime replacement policy is also `N`. Endpoint aliases are not DNS-normalized by this local guard.

`output file` writes to `<install-dir>/session.txt`; relative explicit paths resolve against the installation directory, including paths containing spaces. `output file off` remains the disable command. Game output retains the runtime's filtering and `output on/off` behavior. Agent commands are echoed by verb only, preventing argument/credential echo; the editor's local history still retains the operator's typed commands.

The UI drains at most 32 runtime events and four operation completions per frame, even when hidden. Raw operation lifecycle events do not duplicate CLI replies. Ordinary events are limited to 2,048 display characters each and command replies to 8,192, followed by a truncation marker. Bootstrap and persistence events use structured fields. An event-overflow notice is explicit; authoritative status, futures, and the final shutdown result remain independent of that lossy display stream.

## Environment and installation

`requirements-agent.txt` is the source of the required agent package version. Update its `som-agentic-player==...` pin, install the updated requirements, and restart the UI. `RuntimeDependency.REQUIRED_AGENT_VERSION` reads that file relative to the UI source tree at process startup; it has no separate version to maintain. A missing, unreadable, or invalid pin disables agent startup with a configuration diagnostic.

Use the repository's `.venv/Scripts/python.exe` for agent integration. On December 6, 2026, `.venv` was rebuilt with Python 3.14 and now uses the published `som-agentic-player==0.1.0.dev6`; the old Python 3.9 environment was preserved under the ignored `env.bak` directory. The separate legacy `venv` is not the validated dev6 environment. Python 3.10 or newer is required. The manifests pin the locally observed UI versions and companion metadata version, not a claim that a package is published on a public index.

Install human UI dependencies with:

```powershell
.venv/Scripts/python.exe -m pip install --index-url https://pypi.org/simple -r requirements.txt
```

Agent Settings configure the runtime; saving an agent name does not install the Python package. Install into the same interpreter that launches the UI. The API baseline is the published `som-agentic-player==0.1.0.dev6` from [the internal Python repository](http://dragon:8089/repository/pypi-hosted/). The older local `0.1.0` wheel lacks `explore` and is rejected by the UI's dependency check.

The internal package index is `http://dragon:8089/repository/pypi-hosted/simple/`. Authenticate through your existing external pip configuration or credential setup. Windows does not automatically read `~/.config/pip/pip.conf`; select that file explicitly when that is where your configuration lives:

```powershell
$env:PIP_CONFIG_FILE = Join-Path $env:USERPROFILE '.config/pip/pip.conf'
.venv/Scripts/python.exe -m pip install --index-url https://pypi.org/simple -r requirements.txt PyYAML
.venv/Scripts/python.exe -m pip install --index-url http://dragon:8089/repository/pypi-hosted/simple/ --trusted-host dragon --no-deps som-agentic-player==0.1.0.dev6
.venv/Scripts/python.exe -m pip check
```

The first command installs UI/runtime dependencies from the public index; the second obtains only the pinned internal distribution. `pip check` verifies that its declared dependencies are satisfied. The `--no-deps` command assumes the preceding dependency installation succeeded. If your organization provides an approved dependency mirror, substitute its index for the public URL. Keep credentials out of commands saved in this repository. `requirements-agent.txt` records the exact runtime pin and includes the human UI requirements for environments whose configured index serves all dependencies.

This checkout's ignored `.venv/pip.ini` now sets the internal index URL and trusted host without storing credentials. Normal `.venv` pip commands can find the internal distribution without selecting the external config file. That hosted index need not contain public dependencies; use the explicit dependency index above when installing those.

For an offline installation, obtain the dev6 wheel and all dependency wheels from the build/release workflow and install from that directory:

```powershell
.venv/Scripts/python.exe -m pip install --no-index --find-links C:/path/to/wheels -r requirements-agent.txt
```

Restart a running UI after installation. In PyCharm select `.venv/Scripts/python.exe` for the UI run configuration. The UI does not add sibling source directories to `sys.path`, copy runtime code, invoke the standalone CLI, or open a local control listener. Importing `ui.agent` or its controller/settings modules does not import `som_agentic_player`, initialize Pyxel, or access services. The optional API loads only when building runtime configuration or starting an agent. Missing packages, incompatible versions, and Python versions are reported through `AgentIntegrationError` with safe text. The public API is described by the companion's `docs/reference/AgentRuntime.md`; private imports are restricted to the installed-package test's external-startup fixture.

Check the SDK's executable path rather than its display name: the local PyCharm SDK named “Python 3.14 (springs-of-mud-ui)” points to the legacy `venv`, while the project's SDK points to `.venv` under an older display name. The UI run configuration now inherits the project interpreter. Missing-package/version diagnostics include the actual running executable; a version mismatch also shows the installed version. Restart the UI process after changing its interpreter.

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

URLs for authentication, content, KM, and NLP are separate. URLs with embedded credentials, queries, or fragments are rejected. Optional paths can be absolute or installation-relative; drive-relative paths are invalid. `null` disables a saved catalog or local checkpoint storage for direct controller/library configuration. In the graphical UI, the catalog is always supplied from the human connection settings; only local checkpoints can be disabled there. Existing saved connection credentials remain in their existing untracked catalog, never in this configuration. Set the service-defined agent name; account/persona/character remain controlled by the Agents service.

`agent-start` retrieves agent definitions from `<Content API URL>/api/v1/agents` using the agent's saved settings. Human `connect <profile>` configures the human session independently; it does not replace the agent's Content API URL. An `AgentStoreError` startup diagnostic identifies that endpoint and the setting to check, without printing raw server responses or exception details. For a service hosted on another machine, use its host in Agent → Settings → Services rather than leaving the URL on localhost. The document-list response uses the service's `accountName` and `characterName` fields; the installed runtime converts them to its internal names.

Startup also ensures the account/character's KM player situation, creating it on first use and reusing it on later starts. Manual pre-creation should not be required. `KmError` diagnostics identify the configured KM service separately from the content API. Dev6 fixes first-time initialization when KM returns a generic `(Thing)` placeholder instead of `nil` or `()`. It specializes the placeholder as `Som-Agentic-Player`, confirms creation, and reuses existing player state on later starts. Incompatible typed instances remain protected. The installed-package contract test exercises this case without a live KM service.

`settings.to_config(install_dir)` calls the public `AgentConfig.from_mapping` with an explicit absolute base directory. It fixes initial bootstrap and operator listener to disabled, collection fixture path to null, and replacement policy to `N`. It forwards local checkpoint preference independently of KM export. The companion remains the authority for runtime-specific validation. Saving settings works without installing the optional library; canonical runtime validation happens when preparing a start.

`AgentSettingsPane(x, y, width, height, install_dir=...)` is a configuration-only modal using the existing fields, buttons, graphics context, and injectable key source. It needs at least 240 by 180 pixels. Agent, Game, Services, and Storage tabs keep the form within that size. Save validates and persists; Close hides it. It is registered with `UIOverlay` and `ModalGate` so opening, closing, or typing into it cannot also reach terminal input. It has no passwords or runtime-start side effects. The catalog field is read-only when shared by the UI. A blank checkpoint directory disables local checkpoint storage; use forward slashes with the existing text input widget.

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
.venv/Scripts/python.exe -m unittest tests.test_agent_settings tests.test_agent_runtime_controller tests.test_agent_settings_pane
```

Installed-package contract tests in `tests.test_agent_settings` build public configuration and run the real dev6 worker, grammar, exploration control, and results with external session startup replaced. HTTP and socket access are forbidden in that fixture; it verifies all explore forms, typed rejection, structured state, and shutdown without services. These tests do not prove live service connectivity or graphical event-loop behavior.

See [Testing](Testing.md) for complete validation and live-service acceptance checks. The optional installed-package contract check skips when the companion distribution is absent; fake runtimes verify the UI contract without live services.

## Saved-profile authentication release status

The UI catalog-sharing change is implemented locally. The matching companion change (use the profile's `server_url` for authentication) is ready in `springs-of-mud-agentic-player` but requires publication of a build newer than the currently pinned dev6. Dev6 still uses the configured agent authentication URL. After publication, update `requirements-agent.txt` and `RuntimeDependency.REQUIRED_AGENT_VERSION` together, install that build into `.venv`, and restart the UI. No package version is assumed before publication.

Human authentication and content loading are separate outcomes. If character-creation metadata cannot be fetched after a successful login, the UI reports the content API URL and error classification while preserving the authenticated character list. `ui-list` and `logon` for existing characters remain available. Character creation can be retried after the content service recovers; a metadata outage is not reported as an authentication failure.

`agent-status` shows the authentication fallback and catalog captured when the current worker started. Authentication failures repeat that captured fallback. Editing the settings file outside the UI does not update the already loaded settings form or running worker: restart the UI to reload external edits. Changes saved through Agent Settings apply after stopping and starting the agent. A `ConnectionError` is a transport failure; check the captured endpoint before changing credentials.
