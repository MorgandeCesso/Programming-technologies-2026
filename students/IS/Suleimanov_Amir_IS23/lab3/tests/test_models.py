import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app.models import ModelFailure, Models


class ModelsTest(unittest.TestCase):
    def setUp(self):
        openai = patch("app.models.OpenAI")
        self.sdk = openai.start().return_value
        self.addCleanup(openai.stop)
        self.models = Models()
        self.sources = [
            {"source": "rooms.csv", "number": 3, "text": "Журнал лежит в шкафу Б-3."},
            {"source": "journal.md", "number": 2, "text": "В лаборатории осмотрели стол."},
        ]

    def test_answer_uses_responses_api(self):
        self.sdk.responses.create.return_value.status = "completed"
        self.sdk.responses.create.return_value.output_text = " В шкафу Б-3. "

        self.assertEqual(self.models.answer("Где журнал?", self.sources), "В шкафу Б-3.")
        request = self.sdk.responses.create.call_args.kwargs
        self.assertIn("rooms.csv#3", request["input"][-1]["content"])
        self.assertFalse(request["store"])

    def test_grade_keeps_fragment_order(self):
        def parse(*, text_format, **request):
            output = text_format(f2="irrelevant", f1="relevant")
            return SimpleNamespace(status="completed", output_parsed=output)

        self.sdk.responses.parse.side_effect = parse
        self.assertEqual(self.models.grade("Где журнал?", self.sources), ["relevant", "irrelevant"])

    def test_incomplete_answer_is_rejected(self):
        self.sdk.responses.create.return_value.status = "incomplete"
        self.sdk.responses.create.return_value.output_text = "В шкафу"
        with self.assertRaises(ModelFailure):
            self.models.answer("Где журнал?", self.sources)
