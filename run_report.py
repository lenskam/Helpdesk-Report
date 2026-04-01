#!/usr/bin/env python3
"""Wrapper script to run the helpdesk report generator."""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Add user site-packages to path
user_site = os.path.expanduser("~/.local/lib/python3.12/site-packages")
if user_site not in sys.path:
    sys.path.insert(0, user_site)

from helpdesk_report.main import cli

if __name__ == "__main__":
    cli()