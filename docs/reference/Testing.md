# Testing the graphical client and agent integration

Use `.venv/Scripts/python.exe`, rebuilt with Python 3.14 and `som-agentic-player==0.1.0.dev5`, as described in [Agent Integration](AgentIntegration.md). The old Python 3.9 environment is preserved under ignored `env.bak`.

## Automated checks

From the repository root:

```powershell
$env:PYTHONPATH = Join-Path (Get-Location) 'src'
.venv/Scripts/python.exe -m unittest discover -s tests
```

For the integration alone:

```powershell
.venv/Scripts/python.exe -m unittest tests.test_character_client tests.test_building_renderer tests.test_agent_ui_integration tests.test_agent_commands tests.test_client_shutdown tests.test_display_preferences tests.test_agent_runtime_controller tests.test_agent_settings tests.test_agent_settings_pane tests.test_terminal_focus tests.test_terminal_layout tests.test_terminal_state tests.test_terminal_components tests.test_terminal_app tests.test_mud_client_ui_toggle tests.test_text_whitespace tests.test_auth_logging
```

Fake runtimes use real futures and injected factories, without opening sockets. Tests distinguish acceptance from completion and check event overflow, cancellation, shutdown races, typed errors, restarts, and final persistence results. Combined UI tests exercise saved-mode restoration before driver setup, settings preservation, hidden-runtime polling, two-session transcript isolation, pending-character collision guards, small-window agent settings, missing-package recovery, and loop/finally cleanup. Focus tests exercise editing, clipboard/history, modal/menu suppression, and Escape shutdown. Graphics mocks verify pane geometry and focus indicators. Authentication tests ensure login payloads, responses, and tokens are not printed.

Evidence command tests cover review, pagination, case-sensitive IDs, individual/all discard, verb-only echo, and pane help. UI integration tests use fake futures to verify multiline review replies, discard outcomes, single completion delivery, unchanged mode, and human transcript isolation. They do not establish evidence support in the installed companion build. For live acceptance with a supporting build, run `evidence review`, page with the returned `next_offset`, inspect a returned ID, then discard that ID and verify the next review omits it. Check `evidence discard all` with disposable queued review items and confirm the other agent's queue remains independent.

Bootstrap option tests cover the bare command, all nine selectors, mixed case, verb-only echo, and pane help. Fake-runtime UI tests check independent agent routing, one completion per request while hidden, preserved idle/play mode, human transcript isolation, and typed rejection of unknown selectors and extra arguments. These tests verify the UI boundary; they do not establish selective-bootstrap support in the installed package. For live acceptance with a supporting build, log on, complete full bootstrap, run each selector, and verify the refreshed branch, unchanged unrelated knowledge, mode, and full-attempt progress/marker. A selective refresh before first play must not replace the required full bootstrap.

Help tests cover the command index, every command topic, case-insensitive topic lookup, unknown topics, extra arguments, and detailed `wk` navigation help. They verify that help never submits runtime operations, connects, starts, or stops a worker. `wk` forwarding tests preserve frame names, nested paths and offsets with verb-only echo. To inspect help interactively, run `ui-help`, `ui-help wk`, and `ui-help bootstrap` in either agent pane before starting its runtime; check section spacing and indentation in scrollback.

Temporary file tests use per-test workspace directories rather than fixed `C:/tmp` paths. The earlier argparse sandbox errors were corrected by that test-only portability change. Python changes follow `compact-python` and must compile with `python -m py_compile <changed-files>`; do not run a formatter afterward.

Optional installed-package contract tests construct the real public `AgentConfig`/`AgentRuntime` and exercise the dev5 worker/explore grammar with external startup replaced. They forbid HTTP/socket access and check all six explore forms, typed rejection, structured risk/enabled state, and graceful shutdown. They skip when `som-agentic-player` is not installed; an installed stale version fails the compatibility check. Install a trusted companion build before relying on this check for release validation. Package setup is documented in [Agent Integration](AgentIntegration.md).

Test classes live in separate PascalCase modules under `tests/cases`; the original `tests/test_*.py` files import them to preserve discovery and focused commands. The cases package has a `load_tests` hook preventing duplicate collection on Windows, where filename matching is case-insensitive. Existing mock helpers are under `tests/mocks`. Character-client tests cover injected catalog order, HTTP contracts, and service-defined class groups; building-renderer tests use the real context shape and existing graphics mock.

## Graphical and live acceptance

1. Launch with an absolute installation directory and no agent package. All human display modes and agent configuration should open; Start Agent should show a safe dependency error in the agent console.
2. Check all four display modes and Split 40/50/60%, including an odd canvas width. Human + Agent and Agent + Agent have two input boxes. No graphics appear behind its agent terminal. Returning to graphics restores its configured width, and neither switch changes the initialized canvas size.
3. Type distinct drafts into both editors. Test click/Tab focus, selection, clipboard, history, Enter, scrolling, and opening/closing every menu/modal with input active. Only the focused terminal should consume the input. Hide/show the agent pane and confirm its state survives.
4. Save a mode/split, exit, and restart. The selected layout should be visible from startup, with no agent worker or gameplay automatically started. Save ordinary display settings and restart again to check preference preservation.
5. With configured Agents, auth, content, KM/NLP, and game services, start one enabled agent in idle mode. Use its saved profile to connect, list characters, log on to its configured character, and play. Verify idle/bootstrap/memory/output commands and typed failures. Query `explore`, then try `explore on`, `explore cautious`, `explore steady`, `explore bold`, and `explore off`. Confirm exploration starts off, toggles do not change idle/play, and each operation produces one reply while the human pane stays responsive. Keep a distinct human character connected throughout. Each pane must show only its own text and replies.
6. Choose Agent + Agent, configure a different enabled agent in Agent 2 Settings, and start it. Verify independent input, click/Tab focus, settings persistence, transcripts, and replies (including equal request IDs across runtimes). Stop one agent while the other continues. Hide both, then close the UI with one runtime taking longer to stop; the client must wait for both cleanup results.
7. Hide the running agent and verify `Agent*`, human responsiveness, and continued event processing. Stop Agent without disconnecting the human, then restart with a fresh runtime. Change settings while active and verify they apply only on the next start.
8. Close via File, human `close-ui`, Escape, native close, and Ctrl+C while idle, starting, and processing a long operation. Verify no new gameplay starts after stop is observed, cleanup finishes, the human connection closes once, and cleanup failures return a nonzero CLI exit code. A forced process kill cannot run Python cleanup. Inspect final KM export and checkpoint outcomes separately.

## Validation record

On December 6, 2026, the repository `.venv` was rebuilt with Python 3.14 and the published `som-agentic-player==0.1.0.dev5`. All 224 tests pass without skips, including the installed-runtime explore contract and the extracted test-class discovery wrappers. `pip check`, source/test compilation, and whitespace checks pass. Formatting edits were checked for AST equivalence. Companion repositories were unchanged; no native-window or live-service acceptance was performed.

A follow-up audit rendered and visually inspected all three modes, 40/50/60% splits on the odd-width canvas, explore help, the composed agent settings modal, and every settings tab at 240×180 using actual Pyxel Image drawing. Draft retention and absence of implicit runtime startup were checked. The minimum-panel unit test now uses the real 240×180 minimum and includes the Game tab. [Rendered evidence and remaining dependencies](../alignment/springs-of-mud-agentic-player_2026-12-06T115321.md#follow-up-completion-audit--december-6-2026) are recorded in the alignment report. Native automation failed before initialization because the helper process environment lacks `SYSTEMROOT`. Live acceptance remains pending at the user's request; configured localhost service requests failed to connect. No live agent or gameplay session was started.

Initial validation on November 29, 2026 used the Python 3.14 `venv`: the full suite ran 213 tests, with 212 passing and one skipped. All 53 changed Python files compiled, the standalone CLI help path passed without starting the UI or agent package, and `git diff --check` passed.

On December 1, 2026, the companion's local `som-agentic-player==0.1.0` wheel and `PyYAML==6.0.4` were installed into that `venv`. The full suite then passed all 214 tests with no skips, including the real public-package configuration/lifecycle contract check and a new dependency-diagnostic check. `pip check`, public runtime import, changed-file compilation, and whitespace checks passed. No live game or agent services were contacted.

All three display modes and the agent settings form were rendered for visual inspection with the installed Pyxel offscreen image renderer. This checks actual component drawing, padding, focus borders, and clipping; it does not replace native keyboard/window-close acceptance. Native computer-use inspection was unavailable in this session because its JavaScript kernel failed to initialize (`failed to write kernel assets`, `os error 3`). Ruff was unavailable in the repository environments; no formatter was run after compaction/compilation.

Shared-catalog regressions verify that agent startup passes the human ConnectionSettings catalog as the public runtime configuration path even if saved agent settings contain another path, that the shared form field cannot be edited or saved to another catalog, and that default drafts select the installation-relative UI catalog. Human-command regressions verify `ui-list` help/routing and preserve bare `list` as a telnet game command. Companion saved-profile URL selection requires the next published runtime build after dev6.

The post-authentication content-outage regression uses a saved UI profile with an injected successful login and failing content fetch. It checks that connect remains successful, metadata failure is classified without raw exception details, character creation can fail independently, `ui-list` still lists the authenticated characters, and `logon` retains the existing account/character telnet wire payload. No real credentials or game connection are used.
