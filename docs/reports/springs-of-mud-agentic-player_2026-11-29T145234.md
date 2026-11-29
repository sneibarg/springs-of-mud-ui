# Plan for an optional agentic player pane

Filed: November 29, 2026, America/New_York.

## Recommendation and scope

Embed the companion package's public `AgentRuntime` in the UI and give it a separate terminal pane, input editor, transcript, and runtime controller. Offer three mutually exclusive display modes: human text with graphics, human text alone, and human text with an agent terminal. The agent terminal replaces the graphics area. Human commands continue to use the human connection; agent operator commands use the embedded runtime's CLI grammar.

This report follows the requested feature scope and `docs/reports` destination, overriding the alignment skill's default `docs/alignment` destination. It proposes implementation; it does not implement the feature or request companion-repository changes. The analysis uses the current UI source and the companion's current `AgentRuntime.md`, configuration documentation, public exports, runtime implementation, protocol, session/output implementation, and representative tests. It is not a repository-wide formatting inventory.

Working assumption: the human and agent are separate players, normally using distinct characters. The agent owns its own authentication and game connection. `HostSession` is designed to let an agent operate an existing host-owned character, which would require command handoff and a shared game transcript; that is a different interaction from two simultaneous player panes. The existing runtime-owned connection API supports the requested feature without that adapter.

## Evidence and current gaps

UI baseline: HEAD `21c465cda9ddfb189dcdad5c3ccb49d67453ddda`. The alignment skill already had a working-tree change when this analysis began; it was preserved. Companion source was read directly. Its Git commands were denied by the environment, so no companion revision or clean-worktree assertion is made.

| Evidence | Current behavior | Required change |
| --- | --- | --- |
| [MudClientUI](../../src/ui/MudClientUI.py), lines 417–462, and [Layout](../../src/ui/layout/Layout.py), lines 5–22 | `_show_graphics` controls two modes. Removing graphics gives its width and gutter to the human terminal. `_mount_components` creates one `TextPane` and one `InputCommand`. | Replace the boolean as the authoritative mode with one three-value setting. Calculate separate pane rectangles and mount the correct contents. |
| [EngineContext](../../src/engine/context/EngineContext.py) and [MudClientApp](../../src/engine/MudClientApp.py), especially `update` | One input object, scrollback, scroll offset, and set of text metrics are shared by all components. | Represent terminal state per pane. Stop copying a single global terminal state back after every update. |
| [TextPane](../../src/component/app/TextPane.py), lines 12–48, and [InputCommand](../../src/component/app/InputCommand.py), lines 13–22 | Both target the single context terminal. Each input handler calls the editor whenever no modal is visible. | Bind each component to its pane. Dispatch keyboard input once, to the focused visible editor. |
| [TextInput](../../src/component/input/TextInput.py), `update`, and [KeySource](../../src/component/input/KeySource.py) | The editor directly polls Pyxel and has no focus ownership. Existing key and mouse abstractions and mocks are available. | Inject a key source and keep focus outside the editor. Creating two editors without focus routing would submit the same keystrokes to both. |
| [TextRenderer](../../src/component/render/TextRenderer.py), `draw_pane`, and [MudClientUI.log](../../src/ui/MudClientUI.py), lines 168–174 | The renderer already accepts explicit bounds and editor state. Logging permanently wraps incoming strings using one global character count. | Reuse the renderer; keep logical lines per pane and derive visual wrapping from each pane's current usable width. |
| [DisplaySettings](../../src/ui/panes/DisplaySettings.py), `_load_settings`, `_save_settings`, `_apply_settings` | Only graphics/human widths and global text metrics are saved. The settings callback can reach `MudClientApp.apply_display_settings`, which also changes layout directly. | Add mode/split settings and one authoritative layout application path so settings cannot restore graphics geometry while agent mode is active. |
| [MudClientUI](../../src/ui/MudClientUI.py), lines 84–88 and 133–134 | Network polling handles one human line per update; close calls the engine quit callback directly. | Add bounded runtime polling and coordinated shutdown. Do not leave a runtime worker running after the window closes. |
| [AgentRuntime documentation][runtime-doc] and [AgentRuntime implementation][runtime-source] | Public lifecycle, events, futures, typed errors, status, and runtime-owned connections already exist. | Integrate the public API; keep runtime internals and game sockets owned by the companion package. |

The checked-in [display settings](../../resources/display_settings.json) assign 600 pixels to graphics and 500 to human text, plus the gutter. `Layout` defaults are 256/400. The split is configurable and is not inherently exactly half. Preserve the configured total window width; use an approximately equal split for the two terminals by default.

## Display and interaction design

| Mode | Left area | Right area | Input destination |
| --- | --- | --- | --- |
| Human with graphics | Existing game graphics | Human transcript and input | Human input only |
| Human text only | Human transcript spans the available width | Same terminal | Human input only |
| Human with agent | Agent transcript, runtime status, and its own input | Human transcript and its own input | Focused terminal only |

Keeping human text on the right in split modes preserves the current arrangement. For width `W` and gutter `G`, default agent width is `floor((W-G)/2)` and human width is the remainder. Preserve the saved graphics/human widths separately so returning to graphics restores the earlier proportions. Fit headers, scroll areas, and input boxes below the existing menu bar. Reject or clamp dimensions that leave either terminal without a usable input area; test odd widths and the minimum supported size.

Use a Display menu selection for the three modes instead of independent graphics and agent toggles that could enable an unsupported three-pane arrangement. Keep existing graphics toggling behavior as a compatibility wrapper while converting its tests. Add explicit Start Agent and Stop Agent actions and agent settings. Selecting agent mode reveals its settings/status; starting requires a configured agent and an explicit action. Do not automatically start gameplay on application launch or when restoring the saved mode.

Switching away from the agent pane changes visibility only: keep its state and runtime, keep draining events, and show an agent-running indicator in the menu. Stop Agent explicitly stops it. This avoids losing bootstrap/persistence progress during display changes. Document this behavior in the UI help. Switching away moves focus to human input and preserves the agent's unsent draft/history for its return.

Clicking a terminal input selects it; Tab cycles visible terminal editors when no menu or modal owns input. Show focus in the border/header and draw the blinking text caret only in the focused input. Each pane owns its draft, cursor, selection, history, scroll position, and bounded scrollback. Mouse wheel affects only the pane under the pointer. Modals and open menus consume input before terminal dispatch, including the click that opens them. The current z-order runs `InputCommand` before `UIOverlay`, so merely adding another modal to `ModalGate` is insufficient to guarantee that ordering.

## Runtime API contract to preserve

The public package is `som_agentic_player`, distributed as `som-agentic-player`; its [exports][exports] include `AgentConfig`, `AgentRuntime`, `RuntimeOperationFuture`, `RuntimeOperationResult`, `RuntimeOperationError`, and immutable event/status/result values. Importing the package and constructing a runtime do not start network access. The library opens no local operator listener. The standalone CLI owns that socket and console output.

`start()` returns readiness immediately. Readiness indicates dependency startup and any configured initial bootstrap attempt have finished; it does not promise a successful character login. Check status separately. The worker loads the enabled agent from the Agents service and ensures its KM player even when initial bootstrap is disabled, so Start Agent still depends on those services. The agent's persona, account, character, and enabled state stay service-owned.

Operations are serialized on the worker, not the graphics thread. Store their handles and poll `done()` before retrieving results. `accepted=True` means queued. Successful operations return structured data and CLI text in `RuntimeOperationResult.message`; operation events do not contain the complete command reply. Track pending handles by request ID and runtime instance/generation. Render each completion reply once from the future, while events supply progress/status. Handle cancelled futures and typed operation errors without interpreting message text. `memory_review()` is a documented special case returning a detached dictionary; ordinary `submit("memory")` returns a structured operation result with the review in `data`.

Use `poll_events(max_events=100)` with a per-frame processing budget, including while the agent pane is hidden. `gameplay` messages from runtime-owned sessions enter the agent transcript; other event kinds describe lifecycle, bootstrap, persistence, and operations. Display a concise status header with lifecycle, mode, logged-on state, and selected agent. Preserve message newlines and terminal whitespace. Format large structured memory replies incrementally or with a bounded presentation so one completion cannot monopolize a frame.

The request queue permits 128 pending requests; at most 16 execute per drive iteration. The event buffer holds 1,024 entries and drops the oldest on overflow. Observe `dropped_events` and sequence gaps, insert an explicit transcript-gap notice, and recover authoritative operation/status state from futures and `status()`. The event stream is not a replayable, lossless transcript API. [RuntimeSession.open][session-source] connects `GameplayOutput` to `gameplay` events; [GameplayOutput][output-source] suppresses gameplay display when output is disabled and filters authentication details. Do not scrape stdout or read a second copy from a runtime-owned socket.

`request_stop()` rejects further requests but does not interrupt an in-flight blocking operation. Poll `join(timeout=0)` until a final `RuntimeResult` is available; check cleanup errors and independent KM/checkpoint persistence outcomes. Runtime instances are single-use. Retry/restart creates a fresh instance after the previous one finishes; never call `start()` on a stopped or failed instance.

## Agent input and CLI routing

The agent editor is an operator command line, not a second human game-command sender. Send accepted runtime grammar to `runtime.submit(command)`. The [shared parser][protocol-source] currently accepts:

| Agent input | Meaning |
| --- | --- |
| `connect <saved-profile>` | Authenticate a saved profile using the configured auth service. |
| `list` | List authenticated characters. |
| `logon <character name>` | Log on as an available authenticated character. |
| `play`, `idle`, `bootstrap` | Execute the corresponding serialized runtime operation. Bootstrap leaves operator mode unchanged. |
| `memory` | Return a diagnostic memory review. |
| `output`, `output on`, `output off` | Inspect or control agent gameplay text output. |
| `output file`, `output file <path>`, `output file off` | Control optional session-file output. |

Add clearly documented UI-local `ui-help`, `agent-start`, `agent-stop`, and `agent-status` commands, equivalent to the menu actions. For injected credentials, provide an explicit local `agent-connect` command that calls parameterless `runtime.connect()`; bare `connect` is not accepted by `submit`. Do not silently rewrite runtime grammar or pass unknown commands to human `handle_command`. Empty input does nothing in the agent CLI. Commands such as `north` are rejected there; `manual()` is a host-session handoff API, not arbitrary command injection into a runtime-owned player.

Initially expose saved-profile authentication through an explicit absolute `connections_path`, which the runtime already understands. Keep injected credentials/authenticated contexts as a supported adapter extension rather than coupling the first implementation to the human login objects. A password provider, if used, executes on the worker and must use a prepared credential snapshot or thread-safe store; it must not open a Pyxel dialog from that worker. Authenticated contexts must match the enabled agent's account and auth service and do not share the human telnet connection.

Use `RuntimeOperationError.code`, `retryable`, and request ID for failed/rejected commands, including `queue_full`, authentication/logon preconditions, and identity mismatch. Bound the UI's own pending-handle collection and disable repeated Start/Stop actions as appropriate. Do not automatically retry a gameplay or bootstrap operation whose completion is uncertain. Resolve relative `output file` paths against the installation directory before submission, including the bare `output file` default; the current runtime otherwise resolves those paths against process working directory. Label that normalization as a UI behavior and test paths containing spaces.

## Configuration and dependency prerequisites

The local `.venv` reports Python 3.9.13; the companion [package metadata][package] requires Python >=3.10. The separate `venv` reports Python 3.14.0, but that observation alone does not verify Pyxel, clipboard, requests, YAML, or runtime compatibility. Standardize a supported Python >=3.10 environment and verify both libraries together before enabling the feature. Add reproducible UI dependency instructions and an optional agent dependency manifest, for example `requirements.txt` and `requirements-agent.txt`, using a tested companion wheel/version. A published package location and release pin were not established here. A local editable install can support development; do not copy companion source into this repo or add a sibling checkout to `sys.path`.

Lazy-load agent integration on Start Agent and report a clear missing-package/version error in its pane. Existing human modes must remain usable when the optional package is absent. Do not import companion `main`, start its CLI subprocess, or bind its control listener as part of the embedded design.

Store nonsecret agent settings under `<install-dir>/resources/agent_runtime.json`: agent name, auth URL/login path, content API URL, game endpoint, KM/NLP URLs, optional saved-profile path, and explicit checkpoint preference/directory. Validate through `AgentConfig.from_mapping(..., base_directory=absolute_install_dir)` as described in [Configuration][config-doc]. Save display mode and terminal split separately in `display_settings.json`. Older settings files retain the existing human-with-graphics default. Use `initial_bootstrap=False` for the first UI integration, with operator connect/logon/play steps visible. Leave collection fixtures disabled as production sources. Local checkpoints can default off; enabling them needs an explicit installation-relative directory. KM export remains distinct from checkpoint storage.

Keep auth, content API, and KM endpoints separate. The [saved catalog][catalog-source] understands existing UI account/password encoding and optional telnet host/port, but [AccountSession][account-source] takes its auth service from runtime configuration, not the profile's `server_url` or UI `api_port`. Do not infer the agent's auth URL from the human content API URL. Reject known human/agent character collisions for the same deployment when identity is available, and default the agent replacement policy to `N` so it does not silently replace another active login. The current human UI does not retain a confirmed playing identity; track that identity during logon rather than claiming collision detection already exists.

Before reusing UI authentication helpers, remove credential-bearing debug output in [AuthClient.login](../../src/net/rest/AuthClient.py), `ConnectionSettings.connect_current_fields`, and `MudClientUI._on_connection_established`. These currently print login payloads, response bodies, or authentication-bearing objects, contrary to AGENTS.md. The new agent path should use runtime-safe events and typed errors. Readiness can retain an original startup exception, so display its classification rather than blindly appending its text or traceback to a pane.

## Proposed file ownership and implementation sequence

All paths below belong to this UI repository. New behavioral classes get their own PascalCase files; no companion edits are required for the core design.

1. **Establish the optional integration boundary.** Add dependency manifests/setup instructions and `src/ui/agent/AgentRuntimeController.py`. The controller owns the runtime, readiness future, pending operations, runtime generation, status, event draining, and stop/join state. Inject a runtime factory for tests. Add `src/ui/agent/AgentSettings.py` for validated installation-relative configuration and `src/ui/panes/AgentSettingsPane.py` for configuration UI. Keep the reusable component package independent of the runtime package. Do not introduce a new UI game socket for the agent.
2. **Separate terminal state from rendering.** Add `src/component/app/TerminalState.py` for editor/transcript/scroll ownership and logical-line append operations. Bind `TextPane` and `InputCommand` to a terminal and explicit geometry. Reuse `TextRenderer.draw_pane`. Move shared wrapping behavior out of `MudClientUI.log` so both terminals use it; retain the human logging entry point as delegation. Update `EngineContext` and `MudClientApp` to carry terminal states instead of a single mutable terminal. Update affected imports/callers in `MudClientUI`, `TextPane`, and `InputCommand`, and settings callbacks in `DisplaySettings`/`MudClientApp`. During migration, preserve the public human terminal accessors needed by existing tests until callers are converted.
3. **Implement focus and geometry before starting an agent.** Add `src/component/app/TerminalFocus.py`; inject `KeySource` into `TextInput`; route overlay/menu input first and focused editor input afterward in `MudClientApp.update`. Add `src/ui/layout/DisplayMode.py`, extend `Layout` with graphics/human/agent bounds, and generalize `Divider` to the actual split boundary. Update `GameWorld` to use graphics bounds only. Implement all three modes with fake terminal data and retain terminal state across remounting.
4. **Connect operator commands and events.** Add `src/ui/agent/AgentCommandHandler.py` for the small UI-local command set and runtime submission. Integrate it through `MudClientUI`, mount two independent terminal components in agent mode, and extend `UIOverlay`/`ModalGate` to include agent settings. Replace the human-only poll callback with a bounded UI-session poll that drains human receive/status queues and runtime events/futures independently. Marshal the existing telnet status callback through a UI-thread queue as well; it currently calls `self.log` from receive-thread paths.
5. **Persist modes and finish shutdown.** Update DisplaySettings load/save/apply, menu labels, help text, and startup so the selected mode is applied before Pyxel initialization. Separate configured dimensions from actual canvas dimensions: `PyxelDriver` initializes once, and current settings already say restart is required for full sizing changes. Mode changes preserve the initialized canvas width. Route File Close, `close-ui`, and app-loop termination through one idempotent shutdown owner. Keep rendering a stopping state while polling runtime completion; remove the current half-second sleep. After cleanup, close the human connection and quit. Use a `try/finally` around the app loop to request cleanup on native close or exceptions; any final bounded-wait policy must keep tracking an unfinished non-daemon worker instead of reporting successful shutdown.
6. **Document and validate.** Add focused tests listed below, an agent-pane user/setup reference, and a testing reference covering dependency setup, runtime lifecycle, and both transcripts. Link those documents from AGENTS.md. Format modified Python with `compact-python` after any necessary file move and compile each changed file. Avoid unrelated repository-wide formatting changes.

No existing behavioral type needs a move solely to add this feature; reuse the existing one-file classes. If `PyxelKeySource` is modified while adding dependency injection, extract it from `KeySource.py` into `src/component/input/PyxelKeySource.py` first, per AGENTS.md. Update `component/input/__init__.py` if exported and every discovered importer; no new dependency cycle is needed. The proposed runtime controller depends on public runtime values and generic terminal state; terminal widgets never import UI orchestration, avoiding a reverse dependency into `MudClientUI`.

## Acceptance and verification plan

| Area | Required observable checks |
| --- | --- |
| Three modes | Correct component counts and bounds; fixed canvas width; no graphics in agent mode; no agent input in other modes; old graphics proportions restored; selected mode loads before engine initialization. |
| Input separation | Enter, edits, history, clipboard, selection, and blank submissions reach only the focused pane. Clicking a modal/menu cannot submit a terminal command in that frame. Drafts and history survive all mode transitions. |
| Transcript isolation | Human telnet text never enters agent scrollback; runtime gameplay/progress/replies never enter human scrollback. Independent wheel scrolling and reflow preserve tabs, blank lines, and logical-line ordering. |
| Runtime operations | Pending acceptance differs from completion; reply appears once; rejection, cancellation, startup exception, failed initial login, and queue saturation are visible and nonblocking. Futures still resolve correctly after event overflow. |
| Settings/auth | Old settings load; missing optional package affects only the agent feature; relative paths use installation directory; auth/content/KM URLs remain separate; agent identity mismatch is surfaced; credentials and login payloads are excluded from logs. |
| Lifecycle | Hidden runtime remains serviced; Stop does not close the human socket; restart uses a new instance; stop during startup and in-flight work remain responsive; every close route attempts cleanup; final cleanup failures remain visible. |

Suggested focused test files: `tests/test_agent_runtime_controller.py`, `tests/test_agent_commands.py`, `tests/test_terminal_focus.py`, `tests/test_terminal_layout.py`, and `tests/test_agent_settings.py`. Extend existing `test_mud_client_ui_toggle.py` and `test_text_whitespace.py`; use existing graphics/key/mouse mocks and deterministic fake runtime/futures for most UI checks. Add a small optional contract test against the installed public package without starting real services. Do not replace companion runtime tests with copied implementations.

After implementation, run the focused modules, then `python -m unittest discover -s tests` in the chosen environment and compile changed source. Manually check actual Pyxel rendering, focus, both command boxes, menus/modals, font clipping, switching modes while bootstrapping, and closing during work. With configured live services, verify a human character and a distinct agent character remain connected concurrently and that connect/logon/play/idle/bootstrap/memory/output behave in the agent pane. Those live checks require configured agents, credentials, endpoints, and a compatible installed package; they were not performed for this report.

Validation performed during analysis:

- `.venv/Scripts/python.exe -m unittest tests.test_mud_client_ui_toggle tests.test_text_whitespace`: **6 passed**.
- Adding `tests.test_argparse` to that invocation ran **14 tests: 12 passed, 2 errors**. The two setup-directory tests attempt to write `C:/tmp/test_mud_install_existing` and `C:/tmp/test_mud_install_new`, which this environment denies. This is an observed verification limitation, not evidence of an agent-feature regression. A future focused test-maintenance change should use `TemporaryDirectory` rather than fixed machine paths.
- Inspected the companion lifecycle/configuration/operation tests and source; did not run companion tests, install packages, call live APIs, or launch the graphical UI. No implementation source or companion files were changed.

## Remaining limits and decisions

The recommended defaults are an equal terminal split, a separate runtime-owned agent connection, explicit start/play actions, saved-profile authentication, hidden runtimes continuing to run, and local checkpoints off unless configured. These make the feature implementable without additional API work. Confirm them during implementation review if a different product interaction is desired.

The public runtime API does not provide event replay or a lossless UI transcript. Overflow notices and bounded display history are sufficient for an operator console; a requirement for a complete historical transcript would need a separate persistence/replay design. Likewise, same-character human/agent takeover would require the documented HostSession receive ordering and command-lease contract and is outside this two-player plan. Package release location, tested dependency versions, live deployment permissions for simultaneous characters, and the final native-window-close policy remain implementation validation items.

[runtime-doc]: ../../../springs-of-mud-agentic-player/docs/reference/AgentRuntime.md
[config-doc]: ../../../springs-of-mud-agentic-player/docs/reference/Configuration.md
[runtime-source]: ../../../springs-of-mud-agentic-player/src/som_agentic_player/runtime/AgentRuntime.py
[session-source]: ../../../springs-of-mud-agentic-player/src/som_agentic_player/runtime/RuntimeSession.py
[exports]: ../../../springs-of-mud-agentic-player/src/som_agentic_player/__init__.py
[protocol-source]: ../../../springs-of-mud-agentic-player/src/som_agentic_player/cli/ControlProtocol.py
[output-source]: ../../../springs-of-mud-agentic-player/src/som_agentic_player/control/GameplayOutput.py
[catalog-source]: ../../../springs-of-mud-agentic-player/src/som_agentic_player/net/rest/ConnectionCatalog.py
[account-source]: ../../../springs-of-mud-agentic-player/src/som_agentic_player/net/AccountSession.py
[package]: ../../../springs-of-mud-agentic-player/pyproject.toml
