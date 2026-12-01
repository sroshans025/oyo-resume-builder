# Shares the fixtures in tests/conftest.py with the per-app test folders (apps/*/tests).
# (Re-exported rather than listed in pytest_plugins, which would register that conftest twice.)
from tests.conftest import *  # noqa: F403
