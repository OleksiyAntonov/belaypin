# SPDX-FileCopyrightText: 2026 Oleksiy Antonov
# SPDX-License-Identifier: MIT
"""Allow ``python -m belaypin``."""

import sys

from belaypin.cli import main

sys.exit(main())
