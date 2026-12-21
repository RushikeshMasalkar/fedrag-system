"""Private diagnostic only. Reuse locked Phase 3L provisioning and recovery."""

from phase3l import cli

if __name__ == "__main__":
    cli(diagnostic=True)
