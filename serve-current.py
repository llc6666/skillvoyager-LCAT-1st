import sys

import skillvoyager


if len(sys.argv) > 1:
    skillvoyager.PORT = int(sys.argv[1])

skillvoyager.main()
