import unittest
from import_examples import load_schema, validate_action


class TestValidateAction(unittest.TestCase):
    def setUp(self):
        self.schema = load_schema("messaging")

    def test_valid_send_message_returns_empty_list(self):
        action = {
            "domain": "messaging",
            "intent": "send_message",
            "entities": {
                "person": "דני",
                "transport_name": "whatsapp",
                "message_text": "אני מאחר ב-10 דקות",
            },
        }
        problems = validate_action(self.schema, action)
        self.assertEqual([], problems)

    def test_send_message_without_person_mentions_person(self):
        action = {
            "domain": "messaging",
            "intent": "send_message",
            "entities": {
                "message_text": "אני מאחר",
            },
        }
        problems = validate_action(self.schema, action)
        self.assertTrue(any("person" in p for p in problems))

    def test_invalid_transport_name_enum_is_rejected(self):
        action = {
            "domain": "messaging",
            "intent": "send_message",
            "entities": {
                "person": "אמא",
                "message_text": "אני בדרך",
                "transport_name": "signal",
            },
        }
        problems = validate_action(self.schema, action)
        self.assertTrue(any("transport_name" in p for p in problems))

    def test_unknown_intent_is_rejected(self):
        action = {
            "domain": "messaging",
            "intent": "teleport_message",
            "entities": {
                "person": "דני",
            },
        }
        problems = validate_action(self.schema, action)
        self.assertTrue(any("unknown intent" in p for p in problems))

    def test_disallowed_entity_for_intent_is_rejected(self):
        action = {
            "domain": "messaging",
            "intent": "read_messages",
            "entities": {
                "message_text": "לא אמור להיות כאן",
            },
        }
        problems = validate_action(self.schema, action)
        self.assertTrue(any("message_text" in p for p in problems))


if __name__ == "__main__":
    unittest.main()
