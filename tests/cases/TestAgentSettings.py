import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from ui.agent.AgentIntegrationError import AgentIntegrationError
from ui.agent.AgentSettings import AgentSettings
from ui.agent.RuntimeDependency import REQUIRED_AGENT_VERSION, load_agent_api


def open_contract_session(session):
    # Replace only external startup; exercise the installed grammar/control/results.
    from som_agentic_player.control.PlayerControl import PlayerControl
    from som_agentic_player.memory.WorkingMemory import WorkingMemory

    session.memory = WorkingMemory()
    session.account = Mock(logged_on=False, character=None, auth=None, session=None)
    session.control = PlayerControl(memory=session.memory, account=session.account)



class TestAgentSettings(unittest.TestCase):
    def test_missing_settings_are_an_unconfigured_draft_without_file_creation(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as temporary:
            root = Path(temporary) / "installation"
            self.assertEqual(AgentSettings.load(root), AgentSettings())
            self.assertEqual(AgentSettings.load(root).connections_path, "resources/connections.json")
            self.assertFalse(root.exists())
            with self.assertRaises(ValueError):
                AgentSettings().save(root)
            self.assertFalse(root.exists())

    def test_save_roundtrip_and_invalid_replacement_preserves_previous_file(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as temporary:
            settings = AgentSettings(agent_name="Example Agent", connections_path="resources/connections.json", checkpoint_directory="state/agent")
            settings.save(temporary)
            self.assertEqual(AgentSettings.load(temporary), settings)
            before = AgentSettings.settings_path(temporary).read_bytes()
            with self.assertRaises(ValueError):
                replace(settings, telnet_port=True).save(temporary)
            self.assertEqual(AgentSettings.settings_path(temporary).read_bytes(), before)
            self.assertFalse(AgentSettings.settings_path(temporary).with_suffix(".json.tmp").exists())

    def test_invalid_storage_and_service_configuration_is_rejected(self):
        for changes in ({"auth_base_url": "http://user:secret@host"}, {"km_base_url": "http://host/?token=secret"}, {"api_base_url": "http://host:invalid"}, {"ollama_base_url": "ftp://host"}, {"connections_path": ""}, {"checkpoint_directory": "C:relative"}, {"telnet_port": 0}, {"login_path": "login"}, {"agent_name": "bad\nname"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                replace(AgentSettings(agent_name="Example"), **changes).validate()

    def test_failed_atomic_save_keeps_previous_settings_and_removes_temporary_file(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as temporary:
            settings = AgentSettings(agent_name="Example")
            settings.save(temporary)
            with patch("pathlib.Path.replace", side_effect=PermissionError("cannot replace")):
                with self.assertRaises(PermissionError):
                    replace(settings, agent_name="Changed").save(temporary)
            self.assertEqual(AgentSettings.load(temporary), settings)
            self.assertFalse(AgentSettings.settings_path(temporary).with_suffix(".json.tmp").exists())

    def test_only_declared_nonsecret_fields_can_load(self):
        for data in ([], {"agent_name": "Example", "password": "secret"}, {"agent_name": "Example", "jwt_token": "secret"}):
            with self.subTest(data=data), self.assertRaises(ValueError):
                AgentSettings.from_json(data)
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as temporary:
            path = AgentSettings.settings_path(temporary)
            path.parent.mkdir()
            path.write_text("{corrupt", encoding="utf-8")
            with self.assertRaises(ValueError):
                AgentSettings.load(temporary)
            self.assertEqual(path.read_text(encoding="utf-8"), "{corrupt")

    def test_install_directory_is_explicit_and_config_is_validated_by_public_factory(self):
        factory = Mock(return_value=object())
        settings = AgentSettings(agent_name="Example", connections_path="resources/connections.json")
        with self.assertRaises(ValueError):
            settings.to_config("relative", config_factory=factory)
        factory.assert_not_called()
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as temporary:
            config = settings.to_config(temporary, config_factory=factory)
            self.assertIs(config, factory.return_value)
            mapping = factory.call_args.args[0]
            self.assertEqual(factory.call_args.kwargs["base_directory"], Path(temporary).resolve())
            self.assertFalse(mapping["bootstrap"]["initial"])
            self.assertFalse(mapping["control"]["enabled"])
            self.assertEqual(mapping["telnet"]["replace_existing"], "N")
            self.assertIsNone(mapping["collection"]["path"])
            self.assertIsNone(mapping["runtime"]["checkpoint_directory"])
            self.assertEqual(mapping["connections"]["path"], "resources/connections.json")
            self.assertNotEqual(mapping["auth"]["base_url"], mapping["api"]["base_url"])

    def test_optional_dependency_errors_are_safe_and_python_version_is_checked_first(self):
        with patch("ui.agent.RuntimeDependency.sys.version_info", (3, 9)), patch("ui.agent.RuntimeDependency.importlib.import_module") as importer:
            with self.assertRaises(AgentIntegrationError) as caught:
                load_agent_api()
            self.assertEqual(caught.exception.code, "unsupported_python")
            importer.assert_not_called()
        with patch("ui.agent.RuntimeDependency.sys.version_info", (3, 14)), patch("ui.agent.RuntimeDependency.importlib.import_module", side_effect=ModuleNotFoundError("private secret")):
            with self.assertRaises(AgentIntegrationError) as caught:
                load_agent_api()
            self.assertEqual(caught.exception.code, "dependency_unavailable")
            self.assertNotIn("private secret", str(caught.exception))

    def test_boundary_imports_do_not_load_pyxel_or_the_agent_package(self):
        script = "import sys; from ui.agent.AgentSettings import AgentSettings; from ui.agent.AgentRuntimeController import AgentRuntimeController; AgentRuntimeController(); assert 'pyxel' not in sys.modules; assert 'som_agentic_player' not in sys.modules"
        result = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, " + repr(str(Path(__file__).resolve().parents[2] / "src")) + "); " + script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_missing_runtime_and_missing_dependency_have_distinct_actionable_messages(self):
        for missing in ("som_agentic_player", "yaml"):
            with self.subTest(missing=missing), patch("ui.agent.RuntimeDependency.importlib.import_module", side_effect=ModuleNotFoundError("private detail", name=missing)):
                with self.assertRaises(AgentIntegrationError) as caught:
                    load_agent_api()
                message = str(caught.exception)
                self.assertIn("UI's Python environment", message)
                self.assertNotIn("private detail", message)
                if missing == "som_agentic_player":
                    self.assertIn("som-agentic-player", message)
                    self.assertIn("Agent Settings only configure it", message)
                    self.assertIn(sys.executable, message)
                    self.assertIn(".venv interpreter", message)
                else:
                    self.assertIn("dependency is missing", message)

    def test_stale_or_unversioned_runtime_is_rejected_with_upgrade_instructions(self):
        api = Mock()
        for installed in ("0.1.0", "0.1.0.dev4", "0.1.0.dev5", None):
            with self.subTest(installed=installed), patch("ui.agent.RuntimeDependency.version", return_value=installed), patch("ui.agent.RuntimeDependency.importlib.import_module", return_value=api):
                with self.assertRaises(AgentIntegrationError) as caught:
                    load_agent_api()
                self.assertEqual(caught.exception.code, "incompatible_dependency")
                self.assertIn("som-agentic-player==" + REQUIRED_AGENT_VERSION, str(caught.exception))
                self.assertIn(sys.executable, str(caught.exception))
                self.assertIn(installed or "unavailable version metadata", str(caught.exception))
        with patch("ui.agent.RuntimeDependency.version", return_value=REQUIRED_AGENT_VERSION), patch("ui.agent.RuntimeDependency.importlib.import_module", return_value=api):
            self.assertIs(load_agent_api(), api)

    def test_runtime_version_requirement_matches_optional_dependency_manifest(self):
        manifest = Path(__file__).resolve().parents[2] / "requirements-agent.txt"
        pins = [line.strip() for line in manifest.read_text(encoding="utf-8").splitlines() if line.strip().startswith("som-agentic-player==")]
        self.assertEqual(pins, ["som-agentic-player==" + REQUIRED_AGENT_VERSION])

    @unittest.skipUnless(importlib.util.find_spec("som_agentic_player") is not None, "optional agent distribution is not installed")
    def test_installed_runtime_initializes_first_time_km_thing_placeholder(self):
        load_agent_api()
        from som_agentic_player.net.rest.KmAnswer import KmAnswer
        from som_agentic_player.net.rest.KmClient import KmClient
        from som_agentic_player.net.rest.KmPlayer import KmPlayer

        client = Mock(spec=KmClient)
        client.query.side_effect = [KmAnswer(True, "(Thing)"), KmAnswer(True, "(Som-Agentic-Player Situation)")]
        client.assert_expression.return_value = KmAnswer(True, "(*Player-account-character)")
        KmPlayer(client, "account", "character").ensure()
        client.assert_expression.assert_called_once_with("(in-situation *Global (*Player-account-character has (instance-of (Som-Agentic-Player))))")
        self.assertEqual(client.query.call_count, 2)

    @unittest.skipUnless(importlib.util.find_spec("som_agentic_player") is not None, "optional agent distribution is not installed")
    def test_installed_public_package_accepts_config_without_network_or_storage(self):
        from som_agentic_player import AgentRuntime

        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as temporary:
            root = Path(temporary) / "installation"
            settings = AgentSettings(agent_name="Example", connections_path="resources/connections.json", checkpoint_directory="state/checkpoints")
            config = settings.to_config(root)
            runtime = AgentRuntime(settings.agent_name, config)
            self.assertEqual(runtime.status().state, "created")
            self.assertEqual(config.connections_path, root / "resources" / "connections.json")
            self.assertEqual(config.checkpoint_directory, root / "state" / "checkpoints")
            self.assertFalse(root.exists())
            runtime.request_stop()
            self.assertEqual(runtime.join(timeout=0).exit_code, 0)

    @unittest.skipUnless(importlib.util.find_spec("som_agentic_player") is not None, "optional agent distribution is not installed")
    def test_installed_agent_client_accepts_service_document_list_and_camel_case_fields(self):
        from som_agentic_player import AgentRegistry
        from som_agentic_player.agent.AgentCollection import AgentCollection
        from som_agentic_player.net.rest.AgentClient import AgentClient

        documents = [{"id": "example-id", "name": "Example Agent", "accountName": "example-account", "characterName": "Example", "enabled": True, "description": "Example agent."}]
        response = Mock(status_code=200)
        response.json.return_value = documents
        request = Mock(return_value=response)
        client = AgentClient("http://agents.example:9080", request=request)
        collection = AgentCollection.from_documents(client.list(), "service fixture")
        agent = AgentRegistry(collection.agents).require("Example Agent")
        request.assert_called_once_with("GET", "http://agents.example:9080/api/v1/agents", json=None, headers={}, timeout=10.0)
        self.assertEqual((agent.name, agent.account_name, agent.character_name, agent.enabled), ("Example Agent", "example-account", "Example", True))

    @unittest.skipUnless(importlib.util.find_spec("som_agentic_player") is not None, "optional agent distribution is not installed")
    def test_saved_catalog_and_local_auth_allow_connect_then_logon_without_live_services(self):
        from som_agentic_player import RuntimeOperationError
        from som_agentic_player.net.AccountSession import AccountSession
        from som_agentic_player.net.rest.AuthResponse import AuthResponse
        from som_agentic_player.net.rest.ConnectionCatalog import ConnectionCatalog

        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as directory:
            settings = AgentSettings(agent_name="Example", auth_base_url="http://localhost:8169", connections_path="resources/connections.json")
            config = settings.to_config(directory)
            config.connections_path.parent.mkdir()
            config.connections_path.write_text(json.dumps([{"name": "ExampleProfile", "server_url": "http://localhost:8169", "account_name": "example-account", "password": "dGVzdC1vbmx5", "telnet_host": "localhost", "telnet_port": 7777}]), encoding="utf-8")
            auth = AuthResponse.from_json({"id": "example-id", "accountName": "example-account", "playerCharacterList": [{"id": "character-id", "name": "Example", "level": 1}]})
            auth_client = Mock(jwt_token=None)
            auth_client.login.return_value = auth
            auth_factory, game_factory = Mock(return_value=auth_client), Mock()
            account = AccountSession(ConnectionCatalog.load(config.connections_path), auth_base_url=config.auth_base_url, login_path=config.login_path, telnet_host=config.telnet_host, telnet_port=config.telnet_port, auth_client_factory=auth_factory, session_factory=game_factory)
            with self.assertRaises(RuntimeOperationError) as caught:
                account.logon("Example", strict=True)
            self.assertEqual(caught.exception.code, "not_authenticated")
            account.connect("ExampleProfile", strict=True)
            auth_factory.assert_called_once_with("http://localhost:8169")
            self.assertIs(account.auth, auth)
            self.assertFalse(account.logged_on)
            account.logon("Example", strict=True)
            game_factory.assert_called_once_with("localhost", 7777)
            game_factory.return_value.logon.assert_called_once_with(auth, "Example")
            self.assertTrue(account.logged_on)
            account.close()

    @unittest.skipUnless(importlib.util.find_spec("som_agentic_player") is not None, "optional agent distribution is not installed")
    def test_installed_runtime_executes_explore_grammar_and_structured_results_without_services(self):
        api = load_agent_api()
        session_module = importlib.import_module("som_agentic_player.runtime.RuntimeSession")
        config = api.AgentConfig.from_mapping({"auth": {"base_url": "http://localhost:8169", "login_path": "/api/auth/login"}, "bootstrap": {"initial": False}})
        runtime = api.AgentRuntime("Example", config)
        with patch.object(session_module.RuntimeSession, "open", new=open_contract_session), patch("requests.sessions.Session.request", side_effect=AssertionError("No HTTP in contract test")) as http_request, patch("socket.socket", side_effect=AssertionError("No sockets in contract test")) as socket_factory:
            try:
                runtime.start().result(timeout=3)
                cases = (("explore", False, "cautious"), ("explore on", True, "cautious"), ("explore steady", True, "steady"), ("explore bold", True, "bold"), ("explore cautious", True, "cautious"), ("explore off", False, "cautious"))
                for command, enabled, risk in cases:
                    with self.subTest(command=command):
                        operation = runtime.submit(command)
                        self.assertTrue(operation.accepted)
                        result = operation.result(timeout=3)
                        self.assertEqual(result.operation, "explore")
                        self.assertEqual(dict(result.data["explore"]), {"enabled": enabled, "risk": risk})
                        self.assertEqual(result.data["status"]["mode"], "idle")
                for command in ("explore invalid", "explore bold extra"):
                    rejected = runtime.submit(command)
                    self.assertFalse(rejected.accepted)
                    with self.assertRaises(api.RuntimeOperationError) as caught:
                        rejected.result(timeout=3)
                    self.assertEqual(caught.exception.code, "invalid_command")
            finally:
                runtime.request_stop()
                final = runtime.join(timeout=3)
            self.assertIsNotNone(final)
            self.assertEqual(final.exit_code, 0)
            socket_factory.assert_not_called()
            http_request.assert_not_called()

