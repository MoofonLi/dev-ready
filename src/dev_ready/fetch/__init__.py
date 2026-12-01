"""fetch: download the pinned upstream tarball without Copier or git.

Only package module allowed to make network calls. Knows nothing about overlay
content. See docs/architecture.md and ADR-032.
"""

from dev_ready.fetch.snapshot import fetch_snapshot

__all__ = ["fetch_snapshot"]
