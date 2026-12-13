# Terminal state and rendering

Each terminal owns one [TerminalState](../../src/component/app/TerminalState.py). It contains the editor (including draft, selection and history), bounded logical-line scrollback, visual scroll offset, and text metrics. Construct it with an editor; it does not create a clipboard, engine, or network session. The existing human terminal is `MudClientUI.human_terminal`.

`append_text` splits incoming text using the shared terminal newline rules, preserving tabs, blank lines, and leading/trailing spaces. It never wraps stored lines. The buffer capacity counts logical lines. `resize_buffer` keeps the newest logical lines. `visual_lines(max_columns)` derives an immutable sequence of display rows, capped by both the pane's usable columns and a positive `chars_per_line` preference. It caches wrapping until the contents or width changes; direct mutations/replacement of the legacy scrollback deque are also detected. Visual rows are not written back into the transcript.

Scroll offsets count display rows from the bottom. Reflow clamps offsets to the available rows; it does not promise to anchor the same logical character across width changes. This preserves the existing bottom-relative scrolling model. New terminals get independent buffers, metrics, and editors. Callers must supply separate editors for independent input histories.

[TextPane](../../src/component/app/TextPane.py) binds a terminal, a mutable `Rect`, and a `TextRenderer`. It uses that rectangle for hit testing and rendering and uses its terminal for all input/transcript/metric fields. `TextRenderer.columns_in_width` accounts for horizontal padding and the renderer's existing pixel-offset font scaling. Reusing a terminal and rectangle when remounting components retains state and lets settings changes update an already mounted pane. Rendering still uses `TextRenderer.draw_pane`; generic components do not import the agent library.

[InputCommand](../../src/component/app/InputCommand.py) binds a terminal, its command callback, and the shared `TerminalFocus`. It consults focus, `ModalGate`, and the context's per-frame input-consumed flag before polling an editor, and resets only that terminal's scroll position after submission. Empty human commands still reach the existing human handler. In agent mode the two handlers share one focus owner, so only one editor is polled per frame.

## Focus and display modes

The Display menu selects one [DisplayMode](../../src/ui/layout/DisplayMode.py): Human + Graphics, Human Text Only, Human + Agent, or Agent + Agent. Human + Agent keeps human text on the right; Agent + Agent replaces it with a second independent agent terminal. Agent mode replaces the graphics with a terminal on the left. Its default split is 50%; Split offers 40%, 50%, or 60%. At 50%, an odd extra pixel goes to the human terminal; each terminal needs at least 80 pixels. [Layout.configure](../../src/ui/layout/Layout.py) rejects a narrower agent split before mutating layout. It exposes separate graphics, agent, human, and divider rectangles and preserves the initialized total canvas width. Returning to graphics restores its configured width, clamped to keep the human input usable.

Agent + Agent uses the same split geometry and minimum widths. Only the two agent terminals are mounted and focusable; the human terminal is retained while hidden. Agent 1 remains on the left and Agent 2 is on the right. Both agents have separate runtime controllers, settings forms, editors, and transcripts. Display settings update all three terminal states, including hidden ones.

The agent terminal routes operator commands through the optional embedded runtime and displays its gameplay/events independently of the human session. See [Agent Integration](AgentIntegration.md) for setup and commands. Changing display mode does not import or start the optional package. Mode and split preferences persist under the installation directory; restoring an agent pane never starts gameplay automatically.

[TerminalFocus](../../src/component/app/TerminalFocus.py) owns visible terminal bindings. Click an input box to focus it, Tab to cycle, or Shift+Tab to cycle backward. Clicking scrollback does not change keyboard focus; the mouse wheel still affects the pane under the pointer. Hiding the focused agent pane returns focus to the human. All three terminals retain drafts, histories, selections, transcripts, and scroll state across remounting. Leaving the two-agent mode returns focus to a visible terminal. The focused input has a highlighted border/header, and only its caret blinks. Carets are suppressed while menus or modals consume input.

`TextInput` accepts an injected `KeySource`; its editing, history, and clipboard behavior are unchanged. The concrete default adapter now lives in [PyxelKeySource.py](../../src/component/input/PyxelKeySource.py), separately from the protocol, and imports Pyxel only when polling. `TextInputField` and `NumberField` import the relocated adapter. `component.input` exports it for callers.

## Copying printed text

Drag with the left mouse button over a terminal's printed output to select characters, then press Ctrl+C to copy to the system clipboard. Selection is highlighted in blue. When the header has space beside its title, it shows `Drag to select`, changes to `Ctrl+C: copy` after selection, and briefly shows `Copied` after a successful copy. Wheel scrolling while selecting lets the selection extend through older output. Copying preserves logical newlines, blank lines, tabs, and spaces; visual wrapping adds no clipboard newlines. Selecting output in another pane leaves command keyboard focus unchanged. Ctrl+C copies from the last selected output pane until an input box is clicked or Tab changes focus; command-box copy/cut shortcuts then work as before.

Click a command box and press Ctrl+V to paste. Pasting inserts only the first line (including Windows or carriage-return line endings), respects the editor's length limit, and never submits a command automatically. Clipboard access uses the existing engine-independent clipboard adapter shared with the command editor (pyperclip when installed, otherwise tkinter).

Output selection belongs to `TerminalState` and survives reflow, remounting, and appended logical lines. Replacing or evicting existing transcript lines clears it to avoid copying different text. `TerminalFocus` tracks the visible output clipboard owner independently of command focus. `TextPane` handles selection and copy before `InputCommand`, consuming copy frames so an editor cannot overwrite the clipboard. Menus and modals suppress output selection and copying. Hit testing and highlights use the renderer's shared visible-row geometry and tab expansion, including larger font settings.

`MudClientApp.update` clears `input_consumed`, then runs components by update priority while retaining their separate draw z-order. `UIOverlay` runs first, consumes menu/opening/dismissal frames, and updates only the top visible modal. A modal closing during its update still consumes that frame. Focus updates second; terminal input and wheel handlers check consumption afterward. Tab also consumes its frame to avoid simultaneously submitting a command into the newly focused editor. Component remounting during a menu action cannot send the same frame's input through an old handler.

[MudClientApp](../../src/engine/MudClientApp.py) and [EngineContext](../../src/engine/context/EngineContext.py) share a named terminal mapping. The human key is required by the app. Components receive their terminal explicitly rather than looking up global input/scrollback fields. The app updates shared state directly, without copying a single context transcript or scroll offset back after each frame. Its `set_scrollback`, `set_scroll_offset`, and `set_text_metrics` helpers remain human-terminal operations.

`MudClientUI.log` delegates to the human terminal. Existing UI accessors `text_input`, `scrollback`, `scroll_offset`, `chars_per_line`, `visible_lines`, `line_spacing`, and `font_scale` delegate to that same object. In particular, `scrollback` now exposes logical lines, not already wrapped fragments. Code that needs the displayed rows must ask the bound `TextPane` or `TerminalState` for them.

DisplaySettings calls the context's `apply_display_settings` callback, which points directly to `MudClientUI.apply_display_settings`. That is the single settings owner for current human metrics, buffer size, configured widths, and active layout. Settings changes preserve the selected display mode and update the shared rectangles. Window dimensions remain fixed until restart; the client reports when new width/height settings need a restart. Graphics width can change within the current canvas, leaving at least 80 pixels for human text. Mode changes never reinitialize Pyxel.

## Verification

Run these focused tests using the project environment:

```powershell
.venv/Scripts/python.exe -m unittest tests.test_terminal_focus tests.test_terminal_layout tests.test_terminal_state tests.test_terminal_components tests.test_terminal_app tests.test_mud_client_ui_toggle tests.test_text_whitespace
```

They cover independent transcripts and command routing, cached reflow after content/width changes, logical-line eviction, whitespace, visual scrolling, modal gating, shared app/context state, human compatibility accessors, and remount/settings behavior. Renderer tests use existing graphics mocks; driver tests replace `PyxelDriver` and create no native window.

Step-three validation also covers keyboard isolation, click/Tab focus changes, selection/clipboard/history editing, menu and modal opening/closing frames, focus-border/caret rendering, three-mode geometry, odd and minimum-width splits, and state retention across mode transitions. All three modes were rendered and visually inspected using the installed Pyxel offscreen image renderer. Native-window interaction could not be inspected because the computer-use JavaScript kernel failed to initialize with `failed to write kernel assets` / `os error 3`. No live agent or game service was started.
