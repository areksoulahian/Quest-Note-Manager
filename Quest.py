"""Compatibility launcher for Quest Manager.

The current application code lives in quest_manager.py. This file remains so
older run scripts that execute `python Quest.py` continue to work.
"""

from quest_manager import main


if __name__ == "__main__":
    main()
