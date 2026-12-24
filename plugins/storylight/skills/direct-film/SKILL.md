---
name: direct-film
description: Plan, narrate, render, revise and deliver a local Storylight film or series from a story. Use for production work in Storylight Studio. For read-only reviews and continuity questions use review-film.
---

# Direct a film

The Storylight tools connect to the local Windows production workspace configured by Setup.cmd. Use the requested project ID or resolve it with `list_projects`. An older draft, the cinematic cut and a review branch can have similar names. Use `open_studio` to show the production monitor when requested.

## Start or resume

- For a new story call `create_project`. For multiple episodes call `create_series` with the story text for each episode and one series name. Keep supplied text and character identities unless the request includes rewriting.
- For a revision, check `get_progress` and `inspect_scene`. Verify the selected version and pending notes. Use `fork_project` for experiments and alternate cuts. Keep original footage and approved takes intact.
- For a team workflow, follow [crew handoffs](references/crew.md). Only delegate when authorized. A database assignment is a record, not a running agent.

## Stage the story

1. Review the provisional shot plan before timing it. Read the prior episode and series assets. Check character names, wardrobe, relative positions, prop ownership, time of day and camera continuity. Edit the full provisional plan with `update_plan`. Shot and global frame numbers start at one. Cast, focus and prop owner indices in the plan start at zero.
2. Use `register_asset` for local character, set, prop and voice references. Paths are relative to the Storylight workspace. Registration catalogs a reference. If the requested model, performance or camera move is missing from the selected renderer, author and test it in Blender before claiming a visual match.
3. For new speech use the Sound skill, cast by speaker and audition the final take. Reuse the recording when the user wants the same performance. Save new takes under `takes/` and keep private continuation files out of the dashboard. Do not silently switch to Windows speech. If an episode lacks narration, still complete its plan and report the missing input.
4. For an explicitly silent film use time_silent with seconds per shot. For narrated projects use `attach_narration` with a reviewed WAV and exactly one cut in seconds between each pair of shots. Measure pauses in the finished recording. Exclude zero and the final duration. Choose Draft, Standard or HD based on the brief. A changed script or performance needs a new timing pass.

## Render and deliver

- Honor the production policy. Manual review covers each stage. Milestone review covers storyboard and animatic. Record explicit user decisions through `approve` only for the approved project, stage and optional shot. A waiting job already exists, so avoid duplicates. Never change the mode to bypass a pending signoff.
- Start with `queue_render` in board, preview or animatic mode as appropriate. Confirm frame, camera, prop and duration before expensive work. Use `revise_shot` for an isolated change, then compare the result before using `select_version`. For a preserved explanation use `annotate` with the shot, global frame and any normalized image rectangle. Resolve the note after confirming the fix.
- To run a timed episode or series, use `run_episode` or `run_series`. Track queued IDs in `get_progress`. Inspect job details on failure. Use `control_job` to resume a recoverable interruption. Report the actual blocker when a stage needs input.
- For a mix use existing permitted stems or generate requested material with Sound. Save dB settings with `set_mix`, then queue a mix or export. Check dialogue intelligibility and the first and last words.
- Run `review_project`, inspect the output and report unresolved defects. For final delivery return local links to the verified movie and project. Use `archive_project` for a requested local archive. Include every image only when needed for editing or recovery.
