<img src="plugins/storylight/assets/logo.svg" width="64" alt="Storylight logo">

# Storylight Studio 2.1 Beta

Direct a short 3D film with Codex and Blender on Windows. Turn a story into shots, review the cast, render locally, mark a frame and compare a revised shot with its parent cut.

[Watch or download Nova and the Star](docs/nova.mp4) · [First film](docs/first-film.md) · [Testing](docs/testing.md) · [Release notes](CHANGELOG.md)

![Nova holding a star in the Studio dashboard](docs/studio.png)

## Community beta 3.1

Open **Assignments** for manual briefs, **Review** for the checklist and **Renders → Hardware** for device readings. The Library opens on productions and files. Expand **Series and shared references** for cross-project tools.

- **Compare** a completed revision with an earlier cut side by side or drag the wipe across a frame. Playback and stepping follow a shared clock. Audio comes from the current cut.
- **Timeline** shows shot lengths, the playhead, narration waveform and separate music and effects tracks. Solo a source to audition it. Render a mix to hear level changes together.
- **Library** uses compact thumbnails. Drafts display a placeholder in their cast colors until frames are available.
- **Assignments** opens assignments inline. Press Ctrl + Enter to save or Escape to collapse.

## Install from source

Use Windows x64, [Python 3.12 x64](https://www.python.org/downloads/windows/) available as `python`, and [Blender 4.5 LTS](https://www.blender.org/download/lts/4-5/). CPU rendering works without a dedicated GPU. Use a current local Codex CLI for the plugin. The browser studio also works independently.

Install Git and run these commands in PowerShell from a folder where you keep software. Keep the checkout in place after setup. The plugin loads the rendering engine from it.

```powershell
git clone --branch v2.1.0-beta.3.1 --depth 1 https://github.com/sharkymoo007-cell/Storylight-Studio.git
Set-Location Storylight-Studio
.\Setup.cmd
.\Doctor.cmd
codex plugin marketplace add sharkymoo007-cell/Storylight-Studio --ref v2.1.0-beta.3.1
codex plugin add storylight@storylight-beta
.\Demo.cmd
```

Setup prompts for Blender, a private library outside the checkout, a quality preset and a device. It installs Python dependencies, checks FFmpeg and initializes SQLite. Demo renders a silent three-shot film. Use **Studio.cmd** to reopen the dashboard.

For an offline checkout of the source ZIP, use `codex plugin marketplace add (Get-Location).Path` from the extracted folder in place of the GitHub marketplace command. Setup still needs network access to install dependencies.

Open a new local Codex conversation. If you have a previous Storylight plugin enabled, disable it first to avoid duplicate server names. Try “Use Storylight to open Nova and the Star and inspect the three shots. Leave the current version unchanged.”

The package supplies the **direct-film** and **review-film** skills and 28 local tools. The plugin requires the desktop runtime installed by Setup. Marketplace installation alone does not install Blender or Python packages.

## What works

- Plan and edit shots, organize a series and carry forward named characters’ species and colors.
- Choose silent timing or attach a reviewed WAV with cut points. Mix authorized existing audio stems. Speech generation in Codex requires the separate Sound plugin.
- Inspect Blender objects as static 3D poses. Open the actual scene in Blender to edit rigs and materials.
- Queue boards, animatics, previews, movies and revisions. Review approval gates, progress, device usage and recovery. Archive the selected version.
- Annotate a specific frame, compare versions and track work assigned to collaborators.

![Imported Nova pose in the interactive model viewer](docs/model.png)

## Beta limits

The built-in planner uses English rules and a small set of diorama models and actions. Inspect the plan before timing. Custom characters, complex choreography and cinematic lighting require additional Blender work. The review tools check technical properties. People still need to review acting, continuity and story accuracy. Assignment cards record assignments. They do not automatically launch agents.

The tested target is Windows with Blender 4.5, Python 3.12 and Edge. Device availability depends on drivers. Long productions, other operating systems and other Blender versions have not been qualified.

## Data and updates

Keep your project library private. See [Setup and recovery](docs/setup.md) before updating, and [Security](SECURITY.md) before sharing a ZIP. This beta uses its own settings and library. Leave any Studio 2.0 installation intact.

## License

[GPL-3.0-or-later](LICENSE). See [notices](NOTICE.md) for third-party components. Contributions are welcome under the [contribution guide](CONTRIBUTING.md).
