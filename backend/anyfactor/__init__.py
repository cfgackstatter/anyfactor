"""SEC filing feature extraction."""

__all__ = ["create_app"]


def create_app():
    from anyfactor.app import create_app as _create_app

    return _create_app()
