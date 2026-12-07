"""Entry script for the PyInstaller bundle (the package itself uses relative imports)."""

import os
import sys

if getattr(sys, "frozen", False):
    import certifi

    # Bundled Python has no idea where each Linux distribution keeps its CA certificates.
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())

from songfinder.__main__ import main

sys.exit(main())
