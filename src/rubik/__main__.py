"""Allow ``python -m rubik ...``."""

import sys

from .cli import main

sys.exit(main())
