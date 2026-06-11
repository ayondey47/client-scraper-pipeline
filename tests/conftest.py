import pytest

from pipeline.clean import normalize
from pipeline.fetch_hn import fetch_hn
from pipeline.fetch_remoteok import fetch_remoteok


@pytest.fixture(scope="session")
def sample_df():
    return normalize(fetch_remoteok(offline=True) + fetch_hn(offline=True))
