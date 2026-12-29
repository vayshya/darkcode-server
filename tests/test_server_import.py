"""Smoke tests for importing the installed DarkCode server runtime."""


def test_server_module_imports():
    """Catch dependency API incompatibilities before the server is launched."""
    from darkcode_server.server import DarkCodeServer

    assert DarkCodeServer.__name__ == "DarkCodeServer"
