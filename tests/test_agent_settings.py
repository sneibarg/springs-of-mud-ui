import importlib.util
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ui.agent.AgentIntegrationError import AgentIntegrationError
from ui.agent.AgentSettings import AgentSettings
from ui.agent.RuntimeDependency import load_agent_api


class TestAgentSettings(unittest.TestCase):
    def test_missing_settings_are_an_unconfigured_draft_without_file_creation(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]) as temporary:
            root = Path(temporary) / "installation"
            self.assertEqual(AgentSettings.load(root), AgentSettings())
            self.assertFalse(root.exists())
            with self.assertRaises(ValueError):
                AgentSettings().save(root)
            self.assertFalse(root.exists())

    def test_save_roundtrip_and_invalid_replacement_preserves_previous_file(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]) as temporary:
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
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]) as temporary:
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
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]) as temporary:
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
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]) as temporary:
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
        result = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, " + repr(str(Path(__file__).resolve().parents[1] / "src")) + "); " + script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(importlib.util.find_spec("som_agentic_player") is not None, "optional agent distribution is not installed")
    def test_installed_public_package_accepts_config_without_network_or_storage(self):
        from som_agentic_player import AgentRuntime

        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]) as temporary:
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
