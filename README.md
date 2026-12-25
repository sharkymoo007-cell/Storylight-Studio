![Storylight Studio. Direct a short film in Blender, one shot at a time.](docs/banner.png)

# Storylight Studio · Community Beta 3.1

**An open-source 3D filmmaking studio for Windows.** Take a short English story through shot planning, local Blender rendering and frame-by-frame review. Use the browser dashboard on its own or connect the included Codex plugin.

[Website](https://sharkymoo007-cell.github.io/Storylight-Studio/) · [Download source ZIP](https://github.com/sharkymoo007-cell/Storylight-Studio/archive/refs/tags/v2.1.0-beta.3.1.zip) · [Install](#install-from-source) · [First film](docs/first-film.md) · [Release notes](CHANGELOG.md) · [Community roadmap](ROADMAP.md)

## One robot. Three shots. Your cut.

[![Nova and the Star. Watch the 30-second narrated tour.](docs/poster.png)](https://sharkymoo007-cell.github.io/Storylight-Studio/#tour)

[Watch the studio tour](https://sharkymoo007-cell.github.io/Storylight-Studio/#tour) · [Watch the six-second original](https://sharkymoo007-cell.github.io/Storylight-Studio/nova.mp4) · [Illustrated Windows setup](docs/quickstart.pdf)

Nova walks through a meadow, finds a star and waves in a village at night. The demo gives you a complete three-shot project to explore. Try raising exposure by 0.8 EV in the second shot. Select the revised cut, open Compare and drag the wipe. Which lighting reads better?

| Inspect the character | Compare two cuts |
| --- | --- |
| ![Orbit Nova’s imported static pose](docs/orbit.gif) | ![The comparison wipe reveals a brighter second shot](docs/wipe.gif) |
| Rotate the imported pose. Open the scene in Blender for rig or material edits. | Step through synchronized frames. Listen to the active cut during playback. |

### Inside the dashboard

- **Storyboard** lets you check the plan before locking in timing.
- **Timeline** combines frame stepping, shot lengths and audio lanes.
- **Renders** shows the queue, progress and expandable hardware readings.
- **Assignments** records manual briefs and reports.
- **Library** holds productions, versions and shared references.

![Studio dashboard with Nova](docs/studio.png)

## Install from source

**Fastest path:** Install the prerequisites below, extract the tagged source ZIP to a permanent folder, then run `Setup.cmd`, `Doctor.cmd` and `Demo.cmd` in order. Choose Draft and CPU for a first test. Skip the two Codex commands below if you only want the dashboard.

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

## Help test the beta

Can you render Nova, change one shot and find the original again? [Report where you got stuck](https://github.com/sharkymoo007-cell/Storylight-Studio/issues) with your Windows, Python and Blender versions. Remove private paths and project data. See [testing](docs/testing.md) for repeatable checks and [security](SECURITY.md) for sensitive reports.

## License

[GPL-3.0-or-later](LICENSE). See [notices](NOTICE.md) for third-party components. Contributions are welcome under the [contribution guide](CONTRIBUTING.md).
