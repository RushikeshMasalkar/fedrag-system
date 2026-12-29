"""Exercise the actual isolated release without activating any notebook phase."""

import subprocess
import sys


def test_v5_runtime():
    subprocess.run([sys.executable, "experiments/v5/build.py", "test"], check=True)


def test_v5_notebook():
    subprocess.run([sys.executable, "experiments/v5/publish.py"], check=True)
