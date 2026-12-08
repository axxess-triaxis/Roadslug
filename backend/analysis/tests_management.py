from io import StringIO
import os
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase


class BuildGraphCommandTests(SimpleTestCase):
    @patch.dict(os.environ, {}, clear=False)
    def test_requires_perseus_api_key_before_processing_files(self):
        os.environ.pop("PERSEUS_API_KEY", None)
        with self.assertRaisesMessage(CommandError, "Set PERSEUS_API_KEY"):
            call_command("build_graph", "assets/pizza.txt")

    @patch.dict(os.environ, {"PERSEUS_API_KEY": "test-key"})
    def test_rejects_missing_input_file(self):
        with self.assertRaisesMessage(CommandError, "Input file does not exist"):
            call_command("build_graph", "assets/not-found.txt")

    @patch.dict(os.environ, {"PERSEUS_API_KEY": "test-key"})
    @patch("analysis.management.commands.build_graph.PerseusClient")
    def test_builds_graphs_with_async_client(self, client_class):
        class FakePerseusClient:
            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc_value, traceback):
                return None

            async def build_graph_async(self, *, file_paths):
                self.file_paths = file_paths
                return [object()]

        client = FakePerseusClient()
        client_class.return_value = client
        output = StringIO()

        call_command("build_graph", "assets/pizza.txt", stdout=output)

        self.assertEqual(len(client.file_paths), 1)
        self.assertEqual(Path(client.file_paths[0]).parts[-2:], ("assets", "pizza.txt"))
        self.assertEqual(output.getvalue(), "Successfully built 1 graph(s).\n")
