import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from ui.agent.AgentIntegrationError import AgentIntegrationError
from ui.agent.RuntimeDependency import _required_agent_version, load_agent_api


class TestRuntimeDependency(unittest.TestCase):
    def test_version_comes_from_manifest_pin_with_comments_and_other_requirements(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as directory:
            manifest = Path(directory) / "requirements-agent.txt"
            for expected in ("0.1.0.dev42", "2.3.4"):
                manifest.write_text("-r requirements.txt\n# Optional runtime\nsom-agentic-player==" + expected + " # internal release\n", encoding="utf-8-sig")
                self.assertEqual(_required_agent_version(manifest), expected)

    def test_missing_unpinned_or_conflicting_requirements_have_no_fallback_version(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[2]) as directory:
            manifest = Path(directory) / "requirements-agent.txt"
            self.assertIsNone(_required_agent_version(manifest))
            for text in ("", "som-agentic-player>=1.0", "som-agentic-player==1.*", "som-agentic-player==1\nsom-agentic-player==2", "som-agentic-player==1\nsom-agentic-player>=1"):
                with self.subTest(text=text):
                    manifest.write_text(text, encoding="utf-8")
                    self.assertIsNone(_required_agent_version(manifest))

    def test_invalid_manifest_blocks_agent_start_with_actionable_diagnostic(self):
        with patch("ui.agent.RuntimeDependency.REQUIRED_AGENT_VERSION", None), patch("ui.agent.RuntimeDependency.importlib.import_module") as importer:
            with self.assertRaises(AgentIntegrationError) as caught:
                load_agent_api()
            self.assertEqual(caught.exception.code, "invalid_dependency_requirement")
            self.assertIn("requirements-agent.txt", str(caught.exception))
            importer.assert_not_called()
