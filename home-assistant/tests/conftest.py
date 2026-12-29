import pytest

import custom_components.tealight  # noqa: F401  (before the test kit's own example folder)


@pytest.fixture(autouse=True)
def tealight(enable_custom_integrations, enable_bluetooth):
    """Home Assistant finds our folder, and has Bluetooth."""
