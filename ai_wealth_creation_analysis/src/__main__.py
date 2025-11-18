"""Main entry point for running src as a module.

Allows running: python -m src.cli <command>
"""

from .cli import main

if __name__ == '__main__':
    main()
