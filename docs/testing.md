# Beta verification

Use Python 3.12 x64 on Windows. For CI, use an empty virtual environment with the dependencies in requirements-plugin.txt and run `python -m unittest discover -v`. The 16 unit tests use an isolated temporary directory. No personal library, installed Codex plugins or Blender renders are needed. GitHub Actions also checks the JavaScript syntax.

## Desktop acceptance

Use a separate Windows account or development profile with an empty library. These checks write test projects and may use CPU or GPU time. In the checkout, run the following commands in PowerShell.

```powershell
python -I setup_studio.py --dev --quality Draft
python -I setup_studio.py --doctor
$settings = Get-Content "$env:LOCALAPPDATA\StorylightBeta\settings.json" -Raw | ConvertFrom-Json
& $settings.python demo.py
& $settings.python check_desktop.py
```

The browser test needs Microsoft Edge. It exercises the MCP interface, movie playback, model export, wireframe control, the nine dashboard views, three viewport widths, editing and timing. Supply `--plugin PATH` to test an installed plugin copy. Use `--screenshots` only on a demo-only library when intentionally refreshing the public illustrations.

## Release checklist

- Extract a fresh source archive to a different path, install it, start the empty dashboard and create a draft.
- Install the marketplace in a disposable Codex profile. Confirm both skills, 28 tools and a successful inspection call.
- Render Nova. Check three shots and 48 frames. Revise shot two and verify only frames 17 through 32 change.
- Use an authorized local recording to verify narration, cut times, subtitle timing and an animatic. Keep recordings and outputs outside Git.
- Test an update, database backup and rollback. Verify project access afterward.
- Verify the source archive file list, scan for private paths and credentials and check the SHA-256 digest before uploading. Do not include an installation, profile, database, artist project or private recording in the source release.
- Confirm the GitHub Actions run on the target repository before promoting a prerelease.
