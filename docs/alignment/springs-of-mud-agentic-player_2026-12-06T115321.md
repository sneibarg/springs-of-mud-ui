# UI alignment with springs-of-mud-agentic-player

Target: `springs-of-mud-agentic-player`. Reviewed from `springs-of-mud-ui`, as required by `.codex/skills/align-repository/SKILL.md`. The proposal sections below preserve the initial review; the implementation status records subsequent authorized work.

## Implementation status — December 6, 2026

- A1–A3 implemented: the dependency is pinned to published `som-agentic-player==0.1.0.dev5`; stale versions produce a safe upgrade diagnostic; explore help/echo, forwarding, future completion/error, structured state, and pane-isolation coverage are present. The installed-package test exercises the actual dev5 grammar/control/worker/results with only external session startup replaced and HTTP/socket access forbidden.
- At the user's request, `.venv` was rebuilt using Python 3.14. The old Python 3.9 environment was preserved at `env.bak/venv-python39-20261206-130129`. Dev5 was downloaded from the published internal repository and installed into `.venv`, along with UI/runtime dependencies. Its imports resolve from `.venv/Lib/site-packages`, outside the companion source tree. The separate legacy `venv` remains unchanged.
- The user's external pip configuration is at `C:/Users/scott/.config/pip/pip.conf`; Windows pip required explicit selection. Its configured root `/simple/` endpoint did not find this distribution; `/repository/pypi-hosted/simple/` did. The ignored `.venv/pip.ini` now records that correct index/trusted host without credentials. Installation instructions distinguish internal artifacts from public dependencies.
- Source type/file and clipboard-package moves completed, including the case-only `TileMap.py` → `Tilemap.py` rename. Git's index records that case-only rename so Windows does not lose it. Field-only classes remain colocated where permitted.
- B1 implemented: BuildingRenderer uses `ctx.gfx` for triangles, lines, and pixels, with a real-context-shape test. Correction to the initial proposal: MockGraphics already supported triangles; no extension was necessary.
- B2 implemented: CharacterClient owns content/character HTTP requests. CharacterCreation accepts an injected catalog reader; MudClientUI supplies the client and retains orchestration/presentation. Focused tests protect request order, URLs, headers, payloads, timeouts, and response handling.
- B3 investigated and partially resolved: the existing server's `CharacterClass` declares `base_group`/`default_group`, and its GameData fixture contains those fields. CharacterCreation now prefers those service-defined fields (including camelCase equivalents), retaining previous name-based fallback behavior for older metadata. Existing server `CharacterAdvancement.experience_per_level` and `CharacterRace._class_mult_for_class` confirm that experience formulas and class-index interpretation are gameplay responsibilities, but no callable creation-preview REST contract was established from the available sources. Remaining formulas, alignment/weapon defaults, and fallback values are preserved pending authoritative service support; no companion service or collection was changed.
- Test classes and method-bearing test helpers were extracted into the proposed PascalCase files; original discovery/focused-command modules remain as import wrappers. On Windows, the default filename match also collects `Test*.py`; `tests/cases/__init__.py` therefore has a load_tests hook to prevent duplicate collection. No focused command paths needed replacement.
- Compact-python applied after moves, with AST equality checked for formatting edits and all source/test files compiled. Installation/testing references now select `.venv`. Existing working changes were carried forward.

Validation: all 224 unit tests pass in `.venv`, including the installed dev5 contract tests with no skips; `pip check` passes. Native UI and live gameplay/auth/KM/NLP acceptance remain unperformed. The initial-review evidence and limitations below describe the earlier state, not the installed dev5 environment.

## Follow-up completion audit — December 6, 2026

All concrete implementation proposals in A1–A3, B1–B2, source/test file placement, and compact-python formatting are complete. B3 remains partially implemented because its remaining changes need an authoritative service contract, rather than another relocation of client-side rules.

Fresh rendering validation used the installed Pyxel Image implementation, actual UI components, and the existing integration fixture with injected graphics/input and runtime factories. All three display modes, each 40/50/60% agent split on the odd 657-pixel canvas, explore help, retained drafts, and the settings modal were rendered and visually inspected. No runtime was implicitly started. Every settings tab was also rendered at the actual 240×180 minimum. The existing minimum-bounds unit test had used 300×280 and omitted the Game tab; it now checks the true minimum and all four tabs.

Saved evidence:

| View | Rendered artifacts |
| --- | --- |
| Human modes | [Graphics + human](validation/human_graphics.png), [human text](validation/human_text.png) |
| Agent split and explore help | [40%](validation/agent-40.png), [50%](validation/agent-50.png), [60%](validation/agent-60.png) |
| Settings in the composed UI | [Settings modal](validation/agent-settings.png) |
| Minimum-size settings tabs | [Agent](validation/settings-minimum-agent.png), [Game](validation/settings-minimum-game.png), [Services](validation/settings-minimum-services.png), [Storage](validation/settings-minimum-storage.png) |

Remaining work is explicitly bounded:

| Item | What is still needed |
| --- | --- |
| B3: creation calculations | A service contract that accepts the creation draft and supplies canonical experience-per-level, training bonus, race statistics/maxima, and validation results. The available server source demonstrates the calculation ownership but does not establish an HTTP creation-preview operation the UI can call. Preserve current calculations until such a contract is supplied. |
| B3: class ordering and defaults | Explicit service-defined class indexes or keyed class multipliers/group costs, alignment-choice values, and initial equipment/default policy. Existing metadata already supplies class base/default groups, weapon vnums, and race data, which the UI uses. Do not infer that existing enum/vnum data specifies every creation policy or remove compatibility fallbacks without evidence. |
| Native interaction | The native automation helper now exits before initialization because its process environment lacks `SYSTEMROOT`. This prevents observed real keyboard/mouse, native-window close, and Ctrl+C acceptance. Pyxel offscreen rendering and mock-based input/lifecycle tests are complete; they do not substitute for these native checks. |
| Live acceptance | Read-only requests to the saved localhost content/Agents, auth, and KM/NLP endpoints failed with connection errors. The user explicitly requested leaving live checks pending. Do not start services, change live endpoint settings, connect accounts, or run gameplay as part of this deferred item. |

No further behavior-preserving local implementation has been identified for those remaining items. Companion source, tests, configuration, and builds remain unchanged.

## Scope and evidence

The standards are this checkout's `AGENTS.md` (all sections), its cited component/terminal/startup/UI/engine/network/agent/testing references, and the cited align-repository, python-code-review, and compact-python skills. No root `AGENTS.override.md` was found. Source/test AST and token inventories exclude environments, site-packages, and caches. Companion `AGENTS.md`, Architecture, Configuration, AgentRuntime, OperatorControl, and the actual command/runtime implementations supply contract evidence; companion architectural conventions are not imposed on the UI.

Existing working changes were present in `docs/reference/AgentIntegration.md`, `docs/reference/Testing.md`, `src/ui/agent/RuntimeDependency.py`, and `tests/test_agent_settings.py`. Proposals below refer to that current working tree and must preserve those changes.

## 1. Agent API alignment

### A1. Align the UI dependency with published API version 0.1.0.dev5

Files: `requirements-agent.txt:3`, `docs/reference/AgentIntegration.md` (installation instructions), `src/ui/agent/RuntimeDependency.py:10`, `tests/test_agent_settings.py` (installed-public-package contract test).

Standard: AGENTS Project Direction/Change Discipline and Agent Integration's trusted public-package boundary; Testing requires the installed package contract to be checked before release.

Observed evidence:

- The UI environment imports `som-agentic-player==0.1.0` from its own `venv/Lib/site-packages`.
- Its `accepted_command` returns `None` for `explore`, `explore on`, `explore cautious`, `explore steady`, `explore bold`, and `explore off`.
- The existing sibling `dist/som_agentic_player-0.1.0-py3-none-any.whl` also rejects `explore steady`. Reinstalling that artifact would not fix this.
- Current sibling source `src/som_agentic_player/cli/ControlProtocol.py:31` accepts all six forms, and rejects invalid risk names and extra arguments. `AgentRuntime.submit` uses that grammar and queues the request on the same worker as gameplay. `RuntimeSession.operation_data` adds `explore: {enabled, risk}`. `PlayerControl._set_explore` owns the behavior.

Publication evidence supplied by the user after the initial review: the build verified installed-wheel imports and launchers outside the source tree at 12:47:45, then successfully uploaded `som_agentic_player-0.1.0.dev5-py3-none-any.whl` and `som_agentic_player-0.1.0.dev5.tar.gz` at 12:47:46 to [the internal Python repository](http://dragon:8089/repository/pypi-hosted/). This replaces the previously unresolved artifact-availability item. The upload record establishes publication; it does not establish that this UI environment has installed or exercised dev5.

Proposed changes:

- Change `requirements-agent.txt` from `som-agentic-player==0.1.0` to `som-agentic-player==0.1.0.dev5`. The explicit development-version pin identifies the published API baseline and avoids depending on the stale local 0.1.0 wheel. Do not use a broad version range: final `0.1.0` sorts after `0.1.0.dev5` under Python version ordering despite lacking the reviewed updates in this environment.
- Update `docs/reference/AgentIntegration.md` to use the published internal repository and dev5 artifact in its primary installation path, replacing the old 0.1.0 local-wheel guidance as the alignment baseline. Configure pip to access the supplied internal HTTP repository using the organization's package-index/trust settings; keep any repository credentials out of committed files. Dependency availability through that hosted endpoint or an existing approved dependency index remains to be verified.
- Install the exact published version into the interpreter that launches the UI during implementation, verify the installed distribution version/location outside the companion source tree, and run `pip check` plus the UI configuration/lifecycle/explore contract checks. This report itself does not install packages or change manifests.
- Add a no-service contract check capable of rejecting a stale package that lacks the required explore grammar, using the public runtime submission/future boundary with a controlled worker/session test double rather than adding a production dependency on private companion modules. Missing capability should produce a clear, safe diagnostic; keep lazy optional loading and human-only operation.

Remaining verification: retrieve and validate the published dev5 artifact against the UI's configuration, asynchronous operations/results/events, explore grammar, and shutdown expectations. No dev5 artifact was downloaded, installed, or exercised during this report update. No sibling build or release-metadata change is needed to resolve artifact availability.

### A2. Agent command help and echo omit explore

File: `src/ui/agent/AgentCommandHandler.py:28-38`.

Standard: Agent Integration's operator-console contract, runtime-owned command validation, and UI composition ownership in AGENTS.

`allowed` governs the safe echo, not submission. With a fake accepting runtime, `explore steady` is forwarded unchanged but displays `> [invalid command]` followed by `Queued #1: explore.`. With the installed stale runtime it is rejected by the runtime grammar. `ui-help` omits the command entirely.

Proposed change: recognize `explore` for verb-only echo and include `explore [on|off|cautious|steady|bold]` in help. Continue forwarding through `AgentRuntimeController.submit` and public `AgentRuntime.submit`; let the companion validate arguments. Do not introduce a UI socket client, subprocess, duplicated exploration policy, or a new exploration mode alongside idle/play. Bare `explore` queries state; `on` means cautious; cautious/steady/bold enable the respective risk; off disables exploration. The companion says exploration starts off and toggling it does not change idle/play. Preserve those semantics.

No new `AgentRuntime.explore()` method is necessary: current source exposes this operation through `submit`. `RuntimeStatus` still has no explore field, so do not make `show_status` require one. Existing command-result text already displays the reply; structured explore data already passes through the controller's update envelope. A persistent UI indicator would be a separate product choice, not a required alignment change.

### A3. Explore verification and user documentation are missing

Files: `tests/test_agent_commands.py`, `tests/test_agent_runtime_controller.py`, `tests/test_agent_ui_integration.py`, `tests/test_agent_settings.py`, `docs/reference/AgentIntegration.md` (console step 4), `docs/reference/Testing.md` (live acceptance step 5).

Standard: AGENTS Testing reference, optional-package boundary, nonblocking UI-thread polling, and isolated terminals.

Proposed changes:

- Cover query/on/off/cautious/steady/bold forwarding, recognized verb-only echo, help visibility, invalid forms rejected by the runtime, and exactly one completion reply.
- Check an explore operation's pending/completed/error handling and preservation of structured `enabled`/`risk` data with injected runtime futures. Keep UI frames nonblocking and future callbacks off UI components.
- Verify explore stays in the agent transcript and does not send a human gameplay command. Use existing mocks.
- Strengthen the real-package compatibility check as described in A1; existing construction/config validation cannot detect missing commands.
- Document all forms, initial off state, and independence from idle/play. Extend graphical/live acceptance to query and toggle exploration while confirming human responsiveness and pane isolation. Scanning, exit selection, and risk rules remain companion-owned; UI tests need not duplicate those gameplay algorithms.

### Contract changes that do not require migration

The companion additionally exposes authenticated contexts, credential providers, HostSession, and library-only manual handoff. They are optional constructor capabilities. The UI's current two independent connections and transcripts remain supported by the public constructor. Adopting a shared human game session would change the UI product model and is not proposed. Current lifecycle snapshots, bounded event/future polling, structured result fields, and zero-timeout joins used by the controller still match the inspected source contract.

## 2. Source type/file and package proposals

Standard for every row: AGENTS Coding Conventions requires one PascalCase file per type with functions; package ownership follows Project Direction and Component Package. Perform moves before formatting affected files. No type-specific module-level helpers exist for these extracted types except `default_clipboard`, identified below. No existing lazy import was found that would leave an import cycle blocking these moves; retain leaf-module imports rather than introducing package-initializer back-edges.

| Existing file/type | Proposed destination and exact importer/export work |
| --- | --- |
| `src/clipboard/PyperClipboard.py`, `PyperclipClipboard` | Move/rename to `src/component/input/clipboard/PyperclipClipboard.py`. Update `Clipboard`'s import. No package export currently exists. |
| `src/clipboard/Clipboard.py`, `Clipboard` | Move to `src/component/input/clipboard/Clipboard.py` with its `default_clipboard` helper. Update `src/component/input/TextInput.py` to import both there. Keep the helper's existing fallback order and lazy dependency behavior. |
| `src/clipboard/TkClipboard.py`, `TkClipboard` | Move to `src/component/input/clipboard/TkClipboard.py` and update `Clipboard`'s import; move the empty package initializer to the new clipboard package. Clipboard is reusable input capability, currently outside the assigned component package. Neither adapter has other source/test importers. |
| `src/component/animation/core/TileMap.py`, `Tilemap` | Rename to `src/component/animation/core/Tilemap.py`, preserving type spelling. Update `core/__init__.py` from `.TileMap` to `.Tilemap`; it already exports `Tilemap`, so retain that export. `tests/test_tilemap.py` imports through this export. No other direct old-module importer was found. On Windows, use a temporary intermediate name for the case-only file rename. |
| `src/component/app/Window.py`, `PyxelWindow` | Extract to `src/engine/PyxelWindow.py`; keep `Window` protocol in its correctly named file. Pyxel window initialization/quit belongs with engine integration. No current source/test importers or package export of `PyxelWindow` were found. No module helpers accompany it. |
| `src/component/input/MouseSource.py`, `PyxelMouseSource` | Extract to `src/component/input/PyxelMouseSource.py`, following the existing separately filed PyxelKeySource adapter. Keep `MouseSource` protocol where it is. No current source/test importers or initializer export of this concrete type were found. No module helpers accompany it. |
| `src/component/geometry/Shape.py`, `Drawable` | Extract to `src/component/geometry/Drawable.py`. Update the `Drawable` imports in `Point.py`, `Line.py`, `Circle.py`, `Triangle.py`, `Ellipse.py`, and `Rect.py` in that directory. Keep their `Shape` imports. Geometry initializer does not export `Drawable`; no export rewrite is needed. |
| `src/component/modal/MessageDialog.py`, `Overlay` | Extract to `src/component/modal/Overlay.py`; import it in `MessageDialog.py`, the sole current user. No initializer export or module helpers need moving. |

`TelnetConfig`, `AgentRuntimeUpdate`, `TextStyle`, `BuildingStyle`, `TextPaneMetrics`, and other field-only classes do not require extraction under the stated exception. Do not split them merely because another type shares their module.

## 3. Other ownership/protocol gaps

### B1. BuildingRenderer bypasses the graphics capability

File: `src/component/render/BuildingRenderer.py:70-74,85,123-124`.

Standard: AGENTS and Component Package require drawing through the context's Graphics capability.

Proposed change: route existing `ctx.tri`, `ctx.line`, and `ctx.pset` calls through `ctx.gfx`. `Graphics` and `PyxelGfx` already declare/implement these operations; `EngineContext` does not expose them directly. Existing `MockGraphics` lacks the triangle operations, so extend that mock narrowly and exercise building rendering with an actual EngineContext-shaped context. Preserve coordinates, colors, and draw order. This is an existing protocol violation, not a defect caused by the explore update.

### B2. Character REST transport sits outside net

Files: `src/domain/CharacterCreation.py:29-76`, `src/ui/MudClientUI.py` (`_api_url`, `_fetch_json`, `_post_json`, `_refresh_player_character_list`, `_submit_character_payload`).

Standard: AGENTS assigns network clients to `src/net`, UI composition to `src/ui`, and client domain models to `src/domain`.

Proposed change: extract the existing content/character request operations into `src/net/rest/CharacterClient.py` (`CharacterClient`, one type per file); inject that capability into character-creation orchestration instead of making domain construction call requests. MudClientUI remains the caller/coordinator and retains presentation of outcomes. Keep existing URLs, authentication headers, payload conversion, status handling, and refresh order until focused tests protect any intentional behavioral change. New client has no existing importers/export; proposed importers are `CharacterCreation`'s assembling caller and MudClientUI. No module-level helpers need to move. Avoid importing the network client back through `domain/__init__.py`, which eagerly exports CharacterCreation, to prevent a new dependency cycle.

### B3. Character creation includes game-rule decisions; service sufficiency is unknown

File: `src/domain/CharacterCreation.py`, notably `ALIGNMENT_MAP`, `CLASS_MAP`, `ROM_WEAPONS`, `_exp_per_level`, `_class_stats`, `_class_max_stats`, `_default_base_groups`, and `_apply_default_group`.

Standard: AGENTS Project Direction keeps game rules and designer-authored content in companion repositories.

The client contains character creation rule calculations and fallback content alongside presentation and payload assembly. A precise behavior-preserving replacement is not established by the agentic-player contract: that API does not own character creation rules. Proposed follow-up is to trace these values against the existing server/designer metadata endpoints and replace only demonstrated local duplicates with existing service-defined values, preserving wire payloads and user-visible behavior. Missing authoritative service fields/calculation endpoints must be reported, not implemented in another checkout. No collection change is proposed, so no collection skill is needed. This is an explicitly unresolved ownership gap, not permission to delete formulas or move game rules to another UI package.

## 4. Test classes need their own PascalCase files

Standard: AGENTS applies the type/file convention to source and tests and requires continued focused unittest commands and discovery. For each row, move each named class into `tests/cases/<Type>.py` (one class per file). Add the package initializer. Keep the original `tests/test_*.py` module as a thin importer of its test classes so `python -m unittest discover -s tests` and all documented focused module commands continue to work. No source/test importers of the original test modules were found; discovery, focused commands, and original `__main__` launchers are their entry points. Keep wrapper imports one-way into cases; never import wrappers from a case.

| Original module | Types to file separately under `tests/cases/` |
| --- | --- |
| `tests/test_agent_commands.py` | `TestAgentCommands.py` |
| `tests/test_agent_runtime_controller.py` | `TestAgentRuntimeController.py` |
| `tests/test_agent_settings.py` | `TestAgentSettings.py` |
| `tests/test_agent_settings_pane.py` | `TestAgentSettingsPane.py` |
| `tests/test_agent_ui_integration.py` | `TestAgentUIIntegration.py` |
| `tests/test_animated_sprite.py` | `TestAnimatedSprite.py` |
| `tests/test_animation_controller.py` | `TestAnimationController.py` |
| `tests/test_animation_core.py` | `TestFrame.py`, `TestAnimation.py`, `TestMockSpritesheet.py` |
| `tests/test_argparse.py` | `TestArgparseSpringsOfMudUI.py` |
| `tests/test_auth_logging.py` | `TestAuthLogging.py` |
| `tests/test_client_shutdown.py` | `TestClientShutdown.py` |
| `tests/test_display_preferences.py` | `TestDisplayPreferences.py` |
| `tests/test_example.py` | `TestMockImplementations.py` |
| `tests/test_mud_client_ui_toggle.py` | `TestMudClientUIToggle.py` |
| `tests/test_procedural_generator.py` | `TestProceduralGeneratorProtocol.py`, `TestWalkCycle.py`, `TestBounce.py`, `TestSpin.py`, `TestFade.py`, `TestScale.py`, `TestPulse.py`, `TestShake.py`, `TestSlide.py` |
| `tests/test_spritesheet.py` | `TestButtonWithMocks.py` |
| `tests/test_terminal_app.py` | `TestTerminalApp.py` |
| `tests/test_terminal_components.py` | `TestTerminalComponents.py` |
| `tests/test_terminal_focus.py` | `TestTerminalFocus.py` |
| `tests/test_terminal_layout.py` | `TestTerminalLayout.py` |
| `tests/test_terminal_state.py` | `TestTerminalState.py` |
| `tests/test_text_whitespace.py` | `TestTextWhitespace.py` |
| `tests/test_tilemap.py` | `TestTile.py`, `TestTilemap.py` |

Helpers and setup that must travel with those moves:

- `test_agent_runtime_controller`: move `operation`, `fake_runtime`, and `shutdown_result` with TestAgentRuntimeController.
- `test_agent_ui_integration`: move `runtime_stub`, `clean_result`, and its `spec`/`ui_module` loader setup with TestAgentUIIntegration.
- `test_terminal_components`: move `editor` with TestTerminalComponents.
- `test_argparse`: move its `spec`/`main_module` and module-stub setup with TestArgparseSpringsOfMudUI; preserve how setup executes the entry module.
- `test_mud_client_ui_toggle`: move `FakeApp` into `tests/mocks/FakeApp.py`; its only importer becomes TestMudClientUIToggle. Move `spec`, `mud_client_ui_module`, and MudClientUI alias setup with the test class.
- `test_example` and `test_spritesheet`: each defines function-local SpyRenderer and MockContext with methods. File the two behaviorally distinct spies separately as `tests/mocks/example/SpyRenderer.py` and `tests/mocks/spritesheet/SpyRenderer.py`. File their contexts separately as `tests/mocks/example/MockContext.py` and `tests/mocks/spritesheet/MockContext.py`; each constructor currently closes over a field-only local MockInput. Move that MockInput alongside its context (permitted field-only exception), preserving the existing input values. Import each pair only from its originating test class; no other importers/exports exist. Do not merge the spies' distinct recorded-call formats.
- `test_text_whitespace`: preserve its engine-module stub setup before component imports. In moved tests, recalculate repository-root paths explicitly: adding a `cases` directory changes the meaning of `Path(__file__).parent.parent` and `parents[1]`. Update test subprocess/import/resource/temp-directory paths without changing production paths.
- Other rows have no module-level functions dedicated to the type. Retain required imports, test decorators, import ordering, and existing mock dependencies. Existing tests/mocks package exports remain valid; none currently exports the new helpers.

No existing lazy-import cycle was found blocking these extractions. In particular, moved test helpers must not import their original discovery wrapper, which would introduce a cycle. Confirm discovery still collects every test exactly once; PascalCase case modules are not matched by the default lowercase `test*.py` pattern.

The proposed wrappers preserve every module path that `docs/reference/Testing.md` tells the operator to run, so no test-command path replacement is required. Its separate explore acceptance update remains A3. If implementation instead removes wrappers, updating every affected Testing command is a separate required documentation change, and default discovery must be explicitly preserved.

## 5. Formatting proposals, after the moves above

Standard for every entry: AGENTS Coding Conventions and `.codex/skills/compact-python/SKILL.md`. Collapse readability wrapping, including function/call/collection/import syntax; preserve comments, literal/docstring newlines, suites, and behavior. Ranges below refer to reviewed pre-move files. Apply the proposal to moved class bodies at their destinations, then to residual wrappers/modules. Do not run another formatter afterward. Compile every changed Python file using the project interpreter.

| File | Existing wrapped spans to compact |
| --- | --- |
| `src/component/animation/core/__init__.py` | 17-27, exported-name list |
| `src/component/animation/core/AnimatedSprite.py` | 28-34, constructor signature |
| `src/component/animation/core/Frame.py` | 34-36, Frame call |
| `src/component/animation/core/ProceduralGenerator.py` | 35-45, 52-54, 72-79, 82-83, 101-109, 113-114, 146-155, 160-161, 178-185, 189-190, 207-214, 218-219, 239-246, 250-251, 270-277, 281-282, 303-312, 316-318, 350-359 |
| `src/component/animation/core/SpriteSheet.py` | 71-77, 94-97, 120-122 |
| `src/component/animation/core/Tile.py` | 59-64, 76-81 |
| `src/component/animation/core/TileMap.py` → `Tilemap.py` | 48-50, 190-193, 240-244 |
| `src/component/animation/PyxelSpriteSheet.py` | 42-48, 71-80 |
| `src/component/button/Button.py` | 19-29, 46-54 |
| `src/component/geometry/Shape.py` | 59-62; retain inline explanations when joining the predicate |
| `src/component/list/ListBox.py` | 24-33, 79-84 |
| `src/component/modal/Dropdown.py` | 8-14 |
| `src/component/modal/ModalFrame.py` | 21-28 |
| `src/component/render/__init__.py` | 7-11 |
| `src/component/render/Colors.py` | 39-56 |
| `src/component/render/FieldRenderer.py` | 66-75, 94-102, 112-124, 133-143 |
| `src/component/render/TextField.py` | 41-51, 76-98 |
| `src/domain/CharacterCreation.py` | 14-22, 44-48, 49-53, 54-58, 59-63, 64-68, 83-89, 92-116, 136-146, 232-236, 244-247, 330-347, 348-369, 370-375, 377-413, 456-466, 488-511, 607-610, 727-730, 775-779, 1008-1011, 1061-1065 |
| `src/springs-of-mud-ui.py` | 18-30; compact surrounding call syntax while retaining the raw multiline epilog literal exactly |
| `tests/mocks/MockGraphics.py` | 102-104 |
| `tests/mocks/MockSpritesheet.py` | 45-51, 64-74, 97-100, 103-106, 134-141 |
| `tests/test_animated_sprite.py` → `TestAnimatedSprite.py` | 38-41 |
| `tests/test_animation_core.py` → its separate case files | 12-18, 33-41, 48-56, 63-70, 90-96, 103-110, 126-130, 141-145, 153-156, 169-173, 184-187, 203-206, 218-222, 254-258 |
| `tests/test_example.py` → example `SpyRenderer.py` | 98-108, 109-119 |
| `tests/test_procedural_generator.py` → its separate case files | 59-62, 260-263, 280-283, 292-295, 304-307, 316-319, 328-331 |
| `tests/test_spritesheet.py` → spritesheet `SpyRenderer.py` | 25-35, 36-47 |
| `tests/test_text_whitespace.py` → `TestTextWhitespace.py` | 8-29, 41-44 |
| `tests/test_tilemap.py` → its separate case files | 336-340, 362-365, 412-415, 425-429 |

These function suites also remain on their header line and must be expanded to a header plus indented existing ellipsis body: `src/clipboard/Clipboard.py:7-8` (at its new location), `src/engine/context/GameComponent.py:9-10`, `src/component/input/KeySource.py:6-7`, and `src/component/render/api/Graphics.py:6-19`. No explicit backslash continuation was found in src/tests.

## 6. Boundary and change-discipline checks

- Service naming: the new explore structured keys are already snake_case; the UI forwards them without conversion or message parsing. Keep existing auth/character camelCase wire fields compatible. The UI convention specifies snake_case for new internal fields, so legacy AuthResponse field names alone are not treated as an authorized wholesale rename.
- Registries: agent lookup/enabled validation remains companion-owned. No local UI registry or copied agent/persona document is proposed.
- Sockets/thread boundary: the human game socket remains in `src/net/telnet`; received text uses the queue and status notifications use `_status_messages`. The agent worker is polled on the UI thread. No local operator listener is required for explore.
- Telnet refusal: `_handle_iac` still answers WILL with DONT and DO with WONT. No byte-parser refactor is proposed.
- Logging: UI auth login no longer prints payloads/responses/tokens, as covered by TestAuthLogging. Companion standard-library logging is not a requirement to replace UI terminal presentation. No credential values were included in this report.
- Terminal state, whitespace, installation-relative settings, required `--install-dir`, and graceful stop remain constraints for any implementation. No automatic start/play/explore on restoring a pane is proposed.
- No change to `resources/agent.yml`, `resources/connections.json`, Agents collections, prompt documents, persona, or gameplay risk policy is required by these UI alignment proposals.

## Verification and limits

Using `venv/Scripts/python.exe` with `PYTHONPATH=src`, `python -m unittest discover -s tests` ran 214 tests: all passed, no skips. Read-only no-service probes confirmed the source/installed/wheel grammar difference and reproduced the UI forwarding/echo mismatch. AST/token scans identified the class-file and formatting inventory above. No formatter or production code edit was performed. No native UI, live auth/game/KM/NLP service, exploration gameplay, new artifact installation, or release validation was performed; the passing old suite does not establish explore support.

## Shared-catalog and connection follow-up

The human console help and all local character-selection hints now advertise `ui-list`. Bare `list` remains a game command and is never intercepted as a local account list.

Agent startup now supplies the human pane's active installation catalog explicitly through `AgentConfig.connections_path`. A stale independent path in saved agent settings cannot select a different catalog. The settings form shows the shared path read-only; local checkpoint settings remain separate. [The minimum-size shared-catalog form](validation/agent-shared-catalog.png) was rendered and visually inspected with Pyxel.

The authorized companion `AccountSession` change selects authentication from the saved profile's `server_url`, matching the human pane, while preserving configured-service fallback for blank URLs and injected credentials/contexts. It tracks the successful effective service in deployment identity and preserves previous state on a failed profile switch. The companion source regression suite passes 573 deterministic tests with restricted loopback tests excluded. This change is not in the UI's currently installed dev6; it awaits the user's publication of a newer build, after which the UI manifest and runtime version guard must be updated together.

A separate human UI defect allowed content metadata errors after successful login to bubble up as `Connect failed`. Content failures now retain the authenticated account and character list, identify the content API separately, and leave existing-character `ui-list` and `logon` usable. The regression tests use fake authentication/content/telnet boundaries; no live login or gameplay was attempted. Read-only checks returned HTTP 200 from dragon's Agents and Game endpoints during this follow-up.

The user's existing companion `resources/connections.json` edit was preserved; no saved credentials or profile endpoints were copied or rewritten by the shared-catalog implementation.
