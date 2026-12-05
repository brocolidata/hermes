import io
import pathlib
import typing
from runpy import run_path

import omegaconf
import pdfplumber
import requests
from pdf_source.exceptions import PdfSourceError

from hermes import settings
from hermes.sources.utils import BaseSource

SESSION_ATTRIBUTES = (
    "headers",
    "verify",
    "auth",
    "proxies",
    "cert",
    "params",
    "cookies",
    "max_redirects",
    "trust_env",
)


class PdfSource(BaseSource):
    """Source connector downloading PDF files and parsing them with a user function."""

    def __init__(self, source_config: omegaconf.dictconfig.DictConfig):
        self.name = source_config.name
        self.description = source_config.description
        self.config = source_config.config
        self.output_tables = self.config.tables
        self.parser_name = self.config.parser
        self.module_file_path = self.config.module_path
        self.parser = self._get_parser()

    def _get_table_config(self, source_table_name: str) -> omegaconf.dictconfig.DictConfig:
        try:
            return next(t for t in self.output_tables if t.name == source_table_name)
        except StopIteration:
            raise PdfSourceError(
                name=self.name,
                process_step="extraction",
                error=f"{source_table_name} table configuration cannot be found in {self.name} output tables",
            )

    def _get_parser(self) -> typing.Callable:
        custom_connectors_path = settings.get_custom_connectors_folder()["path"]
        module_path = pathlib.Path(custom_connectors_path, self.module_file_path)
        try:
            parser = run_path(str(module_path)).get(self.parser_name)
        except FileNotFoundError:
            parser = None
        if not callable(parser):
            raise PdfSourceError(
                name=self.name,
                process_step="initialization",
                error=f"{self.parser_name} function cannot be found in {module_path.as_posix()}",
            )
        return parser

    def _build_session(self) -> requests.Session:
        """Create a requests.Session from the `session` config section."""
        session = requests.Session()
        session_config = _container(
            self.config.get("session", {})
        )
        unknown = set(session_config) - set(SESSION_ATTRIBUTES)
        if unknown:
            session.close()
            raise PdfSourceError(
                name=self.name,
                process_step="initialization",
                error=f"unsupported session options {sorted(unknown)}; allowed: {list(SESSION_ATTRIBUTES)}",
            )
        for key, value in session_config.items():
            if key == "headers":
                session.headers.update(value)
            elif key == "cookies":
                session.cookies.update(value)
            elif key == "auth" and isinstance(value, list):
                session.auth = tuple(value)
            else:
                setattr(session, key, value)
        return session

    def _download(self, table_config, run_context: dict) -> bytes:
        try:
            url = table_config.url.format(**run_context)
        except (KeyError, IndexError, ValueError) as e:
            raise PdfSourceError(
                name=self.name, process_step="url formatting", error=f"{e!r} in '{table_config.url}'"
            )
        request_kwargs = _container(
            table_config.get("request_kwargs", {})
        )
        request_kwargs.setdefault("timeout", table_config.get("timeout", 30))
        with self._build_session() as session:
            try:
                response = session.request(
                    table_config.get("method", "GET"), url, **request_kwargs
                )
                response.raise_for_status()
            except requests.RequestException as e:
                raise PdfSourceError(
                    name=self.name, process_step="download", error=f"{url}: {e}"
                )
        return response.content

    def extract(
        self, source_table_name: str, run_context: dict, con=None
    ) -> dict[str, typing.Any]:
        """Download the PDF and run the user parser on it.

        Returns:
            dict: {data_key: parser output}
        """
        table_config = self._get_table_config(source_table_name)
        content = self._download(table_config, run_context)
        kwargs = _container(
            table_config.get("kwargs", {})
        ) | {"run_context": run_context}
        try:
            with pdfplumber.open(io.BytesIO(content)) as pdf:
                parsed = self.parser(pdf, **kwargs)
        except Exception as e:
            raise PdfSourceError(name=self.name, process_step="parsing", error=str(e))
        return {table_config.get("data_key", "data"): parsed}

    def to_tabular(self, raw_data: typing.Any, source_table_name: str) -> typing.Any:
        """Parser output is expected to already be tabular (list of dicts, DataFrame, Arrow...)."""
        return raw_data

    def process_data(self, dc_outputs: dict[str, typing.Any]) -> typing.Any:
        """Processed stage: return the parser output as is."""
        return next(iter(dc_outputs.values()))


def _container(value) -> dict:
    """Convert a DictConfig (or plain dict default) to a plain dict."""
    if omegaconf.OmegaConf.is_config(value):
        return omegaconf.OmegaConf.to_container(value, resolve=True)
    return dict(value)
