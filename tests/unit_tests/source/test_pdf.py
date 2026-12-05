from unittest.mock import MagicMock, patch

import pytest
import requests
from omegaconf import DictConfig
from pdf_source.connector import PdfSource
from pdf_source.exceptions import PdfSourceError


@pytest.fixture
def config():
    return DictConfig(
        {
            "name": "bulletins",
            "description": "d",
            "config": {
                "module_path": "p.py",
                "parser": "parse",
                "session": {"headers": {"User-Agent": "x"}, "verify": False},
                "tables": [
                    {
                        "name": "eq",
                        "url": "https://h/B_{start_timestamp:%Y%m%d}.pdf",
                        "kwargs": {"title": "T"},
                    }
                ],
            },
        }
    )


def make(config, parser):
    with patch.object(PdfSource, "_get_parser", return_value=parser):
        return PdfSource(config)


def test_session_built(config):
    s = make(config, MagicMock())._build_session()
    assert s.headers["User-Agent"] == "x" and s.verify is False


def test_bad_session_option(config):
    config.config.session.bogus = 1
    with pytest.raises(PdfSourceError):
        make(config, MagicMock())._build_session()


def test_extract(config):
    import datetime as dt

    parser = MagicMock(return_value=[{"a": 1}])
    src = make(config, parser)
    resp = MagicMock(content=b"pdf")
    resp.raise_for_status.return_value = None
    with patch("requests.Session.request", return_value=resp) as req, patch(
        "pdf_source.connector.pdfplumber.open"
    ) as op:
        out = src.extract("eq", {"start_timestamp": dt.datetime(2025, 1, 2)})
    assert req.call_args.args[1] == "https://h/B_20250102.pdf"
    assert out == {"data": [{"a": 1}]}
    assert parser.call_args.kwargs["title"] == "T"


def test_download_error(config):
    src = make(config, MagicMock())
    with patch("requests.Session.request", side_effect=requests.ConnectionError("x")):
        with pytest.raises(PdfSourceError):
            src.extract("eq", {"start_timestamp": __import__("datetime").datetime.now()})
