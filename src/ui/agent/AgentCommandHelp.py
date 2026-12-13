"""Local operator help, available without starting the optional runtime."""


COMMAND_HELP = {"ui-help": """Usage: ui-help [command]

  List available commands, or show detailed help
  for one command. Command names ignore case.

Examples:
  ui-help wk
  ui-help bootstrap

Notation:
  <value> is required; [value] is optional.""", "agent-start": """Usage: agent-start

  Start this pane's worker in idle mode.
  Configure it in Agent Settings first.
  Starting does not log on or start gameplay.""", "agent-stop": """Usage: agent-stop

  Stop this pane's worker and request cleanup.
  The human connection stays open.""", "agent-status": """Usage: agent-status

  Show lifecycle, mode, login, command owner,
  dropped events and pending requests.""", "agent-connect": """Usage: agent-connect

  Authenticate the configured agent account
  using its matching saved connection profile.
  Wait for completion before logon.""", "connect": """Usage: connect <profile>

  Authenticate using a named saved profile
  from the shared UI connections catalog.
  Wait for completion before logon.

Example:
  connect MyProfile""", "list": """Usage: list

  List characters for the authenticated account.
  Connect the agent account first.""", "logon": """Usage: logon <character>

  Log on the configured agent character.
  Connect first and choose an available character.
  Logon does not start gameplay.

Example:
  logon Example Agent""", "play": """Usage: play

  Start or resume gameplay after logon.
  The runtime performs required initialization
  and full bootstrap before first play.""", "idle": """Usage: idle

  Pause gameplay and stay connected.
  Use play to resume.""", "memory": """Usage: memory

  Review runtime memory.
  Use wk to browse stored world knowledge.""", "bootstrap": """Usage: bootstrap [branch]

  Log on first.
  No option reruns full bootstrap.
  One branch preserves idle/play mode.
  A refresh cannot finish an incomplete
  full bootstrap or replace first-play bootstrap.

Branches:
  commands    Categories, commands and help.
  categories  Help index and categories.
  help        Known command help pages.
  areas       Area catalog.
  who         Player roster.
  look        Room and all room prompts.
  items       Fresh room and items prompt.
  exits       Fresh room and exits prompt.
  mobs        Fresh room and mobs prompt.

Example:
  bootstrap areas""", "explore": """Usage: explore [on|off|cautious|steady|bold]

  No option shows exploration settings.
  on uses cautious risk; off disables it.
  A risk option enables exploration.
  Idle/play mode stays unchanged.

Example:
  explore steady""", "wk": """Usage: wk [subcommand]

  Browse the loaded world-knowledge snapshot.
  Browsing makes no game or KM requests and
  leaves idle/play mode unchanged.
  Log on as the configured agent to load it.

Subcommands:
  wk | wk help
    Show snapshot status, counts and usage.
  wk root
    Open the player frame.
  wk frames [offset]
    List frames and their indices.
  wk frame <frame> [offset]
    List slots, facets and assertion indices.
  wk values <frame> <assertion> [offset]
    List typed assertion values.
  wk value <frame> <assertion> <path> [offset]
    Open nested values or read a text chunk.
  wk follow <frame> <assertion> <path>
    Follow a reference to a stored frame.

Selectors:
  Frame: zero-based index or exact frame name.
  Assertion: zero-based index in that frame.
  Path: zero-based indices, such as 0 or 0.1.
  Offset: list entries, or characters for text.
  Use indices for frame names containing spaces.

Navigation:
  Replies supply open, follow, next and back
  commands. Lists show 20 entries per page.
  Another login may change snapshot indices.

Examples:
  wk root
  wk frames 20
  wk frame 0
  wk values 0 0
  wk value 0 0 0""", "evidence": """Usage:
  evidence review [id|offset]
  evidence discard <id|all>

  Review lists queued records, pages by offset,
  or inspects one record by its full id.
  Discard dismisses one or all review items.
  KM acceptance is unchanged.
  Idle/play mode stays unchanged.

Examples:
  evidence review
  evidence review 20
  evidence discard all""", "output": """Usage:
  output [on|off]
  output file [path|off]

  Show or change game output settings.
  output file writes a session log.
  No path uses this agent's default log.
  Relative paths use the install directory.
  output file off disables the session log.

Examples:
  output on
  output file logs/agent session.txt
  output file off"""}

COMMAND_INDEX = """Usage: ui-help [command]

Agent controls:
  ui-help        Browse command help
  agent-start    Start the idle worker
  agent-stop     Stop and clean up
  agent-status   Show runtime status
  agent-connect  Connect the agent account

Account and play:
  connect        Connect a saved profile
  list           List characters
  logon          Log on a character
  play           Start or resume gameplay
  idle           Pause gameplay

Knowledge and output:
  bootstrap      Collect or refresh knowledge
  explore        Set exploration and risk
  memory         Review runtime memory
  wk             Browse stored world knowledge
  evidence       Review or discard evidence
  output         Control output and session logs

Get command details:
  ui-help wk
  ui-help bootstrap

Send game commands from the human pane.
Hiding an agent pane leaves it running."""


def agent_command_help(argument: str = "") -> str:
    topics = argument.split()
    if not topics:
        return COMMAND_INDEX
    if len(topics) != 1:
        return "Usage: ui-help [command]\n\n  Choose one command, for example: ui-help wk."
    return COMMAND_HELP.get(topics[0].lower(), "No help available for that command.\nType ui-help to list available commands.")
