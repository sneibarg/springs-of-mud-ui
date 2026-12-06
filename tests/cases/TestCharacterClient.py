import unittest
from unittest.mock import Mock, patch

from domain.CharacterCreation import CharacterCreation
from net.rest.CharacterClient import CharacterClient


class TestCharacterClient(unittest.TestCase):
    def test_creation_catalog_keeps_request_order_and_receives_injected_data(self):
        data = {"/game": [{"groups": {"rom basics": {}}}], "/classes": [{"name": "mage"}]}
        fetch = Mock(side_effect=lambda endpoint: data.get(endpoint, []))
        creation = CharacterCreation(fetch_json=fetch, account_id="account")
        self.assertEqual([call.args[0] for call in fetch.call_args_list], ["/game", "/skills", "/spells", "/classes", "/races", "/rooms", "/items"])
        self.assertEqual(creation.game_data, data["/game"][0])
        self.assertEqual(creation.class_lookup["mage"], {"name": "mage"})
        self.assertFalse(creation.active)

    def test_catalog_http_status_and_url_contract_are_preserved(self):
        client = CharacterClient("http://content:9080")
        response = Mock(status_code=200)
        response.json.return_value = [{"name": "mage"}]
        with patch("net.rest.CharacterClient.requests.get", return_value=response) as get:
            self.assertEqual(client.fetch_content("/classes"), response.json.return_value)
            get.assert_called_once_with("http://content:9080/api/v1/classes")
            response.status_code = 503
            with self.assertRaisesRegex(Exception, "Failed to fetch JSON.*503"):
                client.fetch_content("/classes")

    def test_character_http_calls_keep_headers_payload_timeout_and_empty_reply(self):
        auth = Mock()
        auth.get_auth_headers.return_value = {"Authorization": "test-only-token"}
        client = CharacterClient("http://content:9080/", auth_client=auth)
        response = Mock(content=b"{}")
        response.json.return_value = {"name": "Example"}
        with patch("net.rest.CharacterClient.requests.get", return_value=response) as get, patch("net.rest.CharacterClient.requests.post", return_value=response) as post:
            self.assertEqual(client.fetch_json("/characters/account/account"), {"name": "Example"})
            get.assert_called_once_with("http://content:9080/api/v1/characters/account/account", headers=auth.get_auth_headers.return_value, timeout=10)
            payload = '{"characterName": "Example"}'
            self.assertEqual(client.post_json("/characters", payload), {"name": "Example"})
            post.assert_called_once_with("http://content:9080/api/v1/characters", headers={"Content-Type": "application/json", "Authorization": "test-only-token"}, data=payload, timeout=10)
            response.content = b""
            self.assertIsNone(client.post_json("/characters", payload))
            response.raise_for_status.assert_called()

    def test_service_defined_class_groups_override_name_guesses_with_legacy_fallback(self):
        for fields in ({"base_group": "arcane foundation", "default_group": "arcane default"}, {"baseGroup": "arcane foundation", "defaultGroup": "arcane default"}):
            with self.subTest(fields=fields):
                game = {"classes": {"mage": fields}, "groups": {"rom basics": {}, "arcane foundation": {}, "arcane default": {"rating": [5, 0, 0, 0]}}}
                creation = CharacterCreation(lambda endpoint: game if endpoint == "/game" else [], "account")
                creation.start()
                creation.state["characterClass"] = "mage"
                self.assertEqual(creation._default_base_groups(), ["rom basics", "arcane foundation"])
                creation._apply_default_group()
                self.assertEqual(creation.state["selectedGroups"], ["arcane default"])
        legacy = {"groups": {"rom basics": {}, "mage basics": {}, "mage default": {}}}
        creation = CharacterCreation(lambda endpoint: legacy if endpoint == "/game" else [], "account")
        creation.start()
        creation.state["characterClass"] = "mage"
        self.assertEqual(creation._default_base_groups(), ["rom basics", "mage basics"])
        creation._apply_default_group()
        self.assertEqual(creation.state["selectedGroups"], ["mage default"])
