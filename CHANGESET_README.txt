MannFL AI heartbeat diagnostics — review package
Base GitHub commit: fcba8972655141d5e6611ac90bd5543a70c5c491

This package contains changed files, not the full repository. The changes have NOT been applied to GitHub. Review them against the current repository before copying; if main has changed since the base commit, merge carefully rather than overwriting newer work.

After installing the updated repository, follow docs/FL_STUDIO_2026_CONNECTION.md. Back up the controller script currently installed in FL Studio before replacement. The script is read-only. The tests simulate FL Studio modules and do not establish compatibility with your FL Studio installation.

Run tests from the repository root:
  py -m unittest discover -s tests -v
