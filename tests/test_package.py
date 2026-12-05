"""The very first TDD test: the package can be imported and reports a version.

It looks trivial, but a "walking skeleton" test proves that the build system,
the test runner and the import path are wired correctly before any real logic exists.
"""

import rubik


def test_package_has_version():
    assert rubik.__version__ == "0.1.0"
