# Repository Guidelines

## Project Direction

This repository is the Python graphical client for Springs of MUD, built with Pyxel. It owns the player interface, text input and scrollback, optional game graphics, connection settings, and the client side of authentication and telnet sessions.

Keep reusable UI components independent of the game engine through graphics and input protocols. Put Pyxel integration in the engine driver and rendering adapters. Keep game rules and designer-authored content in the companion server and designer repositories.

Implement changes in this repository. Read companion repositories when a service or telnet contract needs clarification, but leave their source, tests, configuration, and builds unchanged unless the user explicitly requests changes there.

## Reference

Open a reference when the work touches that area.

- Component ownership, graphics and input protocols, and mock-based testing ([Component Package](src/component/README.md)).
- Per-terminal state, logical transcripts, pane bindings, and settings ownership ([Terminals](docs/reference/Terminals.md)).
- Command-line options, installation directory setup, and startup ([Client Entry Point](src/springs-of-mud-ui.py)).
- UI orchestration, authentication, connection lifecycle, and display mode changes ([MudClientUI](src/ui/MudClientUI.py)).
- The update/draw loop and shared component context ([MudClientApp](src/engine/MudClientApp.py), [EngineContext](src/engine/context/EngineContext.py)).
- REST authentication and telnet negotiation, threading, and line handling ([AuthClient](src/net/rest/AuthClient.py), [TelnetClient](src/net/telnet/TelnetClient.py)).
- Optional agent dependency setup, settings, and the nonblocking runtime controller ([Agent Integration](docs/reference/AgentIntegration.md)).
- Unit, graphical, and live-service acceptance checks ([Testing](docs/reference/Testing.md)).
- Repository alignment reports ([align-repository](.codex/skills/align-repository/SKILL.md)), Python reviews ([python-code-review](.codex/skills/python-code-review/SKILL.md)), and formatting ([compact-python](.codex/skills/compact-python/SKILL.md)).
- Existing test patterns for startup, display mode changes, terminal whitespace, and rendering ([Argument Parsing](tests/test_argparse.py), [UI Toggle](tests/test_mud_client_ui_toggle.py), [Text Whitespace](tests/test_text_whitespace.py), [Mocks](tests/mocks)).

## Coding Conventions

- Format Python with the `compact-python` skill at `.codex/skills/compact-python/SKILL.md`. That skill is the formatting rule for this repository. There is no line-length limit. Put class bases, constructor parameter lists, function parameter lists, calls, collections, parenthesized imports, dotted chains, and backslash continuations on one line. Drop a trailing comma that only kept a closer on its own line. Keep the comma in a one-element tuple, including a subscript such as `a[index,]`. Keep blank lines between related blocks, newlines inside strings and docstrings, and any body with more than one statement. Keep a class suite under its header, including a subclass whose body is only a docstring or `pass`. Keep a function suite under its header. A wrapper that immediately returns an updated value is two lines: the signature, then the return. Keep `try`, `with`, `for`, `while`, `if`, and `match` headers that introduce a suite. Leave names, literals, control flow, and behavior unchanged. After a formatting edit, run `python -m py_compile` on each changed file. Do not run Black, Ruff, PEP 8, or another formatter afterward.
- A class or dataclass that has functions, or that is about to gain them, lives in its own file. Name that file with the type's PascalCase name. Extract the type before adding the function when it currently shares a module. A class whose body is only fields, a docstring, or `pass` may stay beside the code that uses it.
- Keep reusable widgets, input handling, geometry, animation, and rendering abstractions in `src/component`. Keep the engine loop and context in `src/engine`, UI composition and settings panes in `src/ui`, network clients in `src/net`, and client domain models in `src/domain`.
- Pass graphics and input capabilities through existing protocols and context objects. Keep concrete engine calls in adapters rather than introducing them into reusable widgets.
- Preserve the telnet receive thread and queue boundary. Poll received lines from the UI loop; do not mutate UI components from the receive thread. Preserve option refusal: answer `WILL` with `DONT` and `DO` with `WONT`.
- Preserve terminal whitespace and blank lines through parsing and wrapping. Keep visual wrapping separate from received logical lines.
- Keep service field names compatible at the network boundary. Use snake_case for new internal fields, following existing model conversion helpers.
- Use existing mocks for component tests. Run focused tests with `python -m unittest tests.<module>` and the unit suite with `python -m unittest discover -s tests`. Use the project environment and run checks appropriate to the affected behavior; verify visible UI changes interactively when needed.

## Change Discipline

- Keep authentication requests, character payloads, and the telnet login sequence compatible with the companion services. Report a missing service capability instead of changing another repository without authorization.
- Preserve the required `--install-dir` option and store user settings relative to the configured installation directory.
- Do not commit passwords, tokens, local `.env` files, or saved connection credentials. Do not log passwords, JWTs, or `Authorization` headers.
- Avoid broad refactors of the telnet parser, text layout, or shared component APIs unless focused tests cover the affected behavior.
- Preserve existing working changes. An alignment report or code review proposes changes; it does not authorize applying them.
