"""Shared test setup.

Udhaar given asks "when will it be returned?". Most tests are about other things
(names, amounts, languages), so that one question is off for them; tests marked
`asks_due` keep it on and check it.
"""
import pytest

from khata.dialog import Session


def pytest_configure(config):
    config.addinivalue_line("markers", "asks_due: keep the return-date question for udhaar on")


@pytest.fixture(autouse=True)
def _udhaar_return_date(request, monkeypatch):
    monkeypatch.setattr(Session, "ASK_DUE_ON_UDHAAR", bool(request.node.get_closest_marker("asks_due")))
