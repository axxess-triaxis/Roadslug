import asyncio
import os
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from perseus_client import PerseusClient


class Command(BaseCommand):
    help = (
        "Upload local text files to Lettria Perseus and build knowledge graphs. "
        "Only use files you are permitted to send to that service."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "file_paths",
            nargs="+",
            help="Text file paths, relative to the repository root or absolute.",
        )

    def handle(self, *args, **options):
        if not os.environ.get("PERSEUS_API_KEY"):
            raise CommandError(
                "Set PERSEUS_API_KEY in the environment before building graphs."
            )

        paths = []
        repository_root = settings.BASE_DIR.parent
        for value in options["file_paths"]:
            path = Path(value).expanduser()
            if not path.is_absolute():
                path = repository_root / path
            if not path.is_file():
                raise CommandError(f"Input file does not exist: {value}")
            paths.append(str(path.resolve()))

        graphs = asyncio.run(self._build_graphs(paths))
        self.stdout.write(f"Successfully built {len(graphs)} graph(s).")

    async def _build_graphs(self, file_paths):
        async with PerseusClient() as client:
            return await client.build_graph_async(file_paths=file_paths)
