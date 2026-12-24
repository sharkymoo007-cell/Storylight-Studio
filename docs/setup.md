# Setup and recovery

Setup.cmd uses the Python on PATH. Check it with `python --version`. Use 64-bit Python 3.12. If Blender is outside Program Files, paste the path to blender.exe into the wizard or set BLENDER_EXE. Choose CPU if Cycles cannot detect a supported GPU. Draft is 640×360 at 8 fps, Standard is 960×540 at 12 fps and HD is 1280×720 at 24 fps. Changing the preset affects future timing.

An unattended example in PowerShell follows.

```powershell
python -I setup_studio.py --yes --storage "$HOME\Storylight Projects" --quality Draft --device CPU
```

The installer downloads binary wheels through pip. Python and Blender must already be installed. FFmpeg comes from imageio-ffmpeg. Doctor.cmd prints the active paths and available Cycles devices. If installation fails, check the first reported error, package network access, write permissions and available space. Re-run Setup.cmd after correcting the cause.

## Storage

Settings live in `%LOCALAPPDATA%\StorylightBeta\settings.json`. The library contains takes, assets, viewport exports, films and the .storylight database, jobs, projects, versions and archives. Keep the data folder separate from the source tree and local to one trusted user. Back up the entire directory with the application closed. Never run Setup in a working 2.0 library. To import an older film, copy a completed timestamped film directory into the beta library's films folder and restart. Review scene dependencies and paths before rendering.

## Updates

Finish queued work, close dashboard sessions and stop active Codex sessions using Storylight. Back up your library. Extract the next trusted release into a new folder and run Setup.cmd, choosing the existing beta library. Keep the earlier checkout in place. Setup builds an independent environment, saves a database backup in the new installation slot, initializes supported schema changes and switches settings after checks pass. Newer unknown database schemas are rejected.

Re-register the marketplace from the new checkout and reinstall the matching plugin through Codex. Restart Codex to pick up changes. If a plugin server is unavailable, verify the normal user settings file and Python PATH. Development overrides may not reach Codex subprocesses.

## Recovery

Rollback.cmd restores the previous settings pointer. It leaves your library, plugin cache and source trees intact. Use the corresponding plugin version and previous checkout. An in-place source edit cannot be undone by this command. For incompatible schema changes restore the complete pre-update library backup into a separate folder while the application is closed. Preserve the current library in case you need newer work. Database-only snapshots live under `%LOCALAPPDATA%\StorylightBeta\installs\<slot>\studio.db` when upgrading an existing library.

Use Renders to resume cancelled or interrupted jobs. If the sources changed, start a new version. The dashboard runs on a private loopback URL and times out after ten minutes without a dashboard request. Reopen Studio.cmd to reconnect.
