---
name: review-film
description: Inspect Storylight Studio projects, renders, review notes, audio timing and visual continuity. Use for monitoring or independent quality review of existing films without changing the production unless requested.
---

# Review a Storylight production

Resolve the exact project and version through `list_projects`, `get_progress` and `inspect_scene`. Distinguish an original from a branch, a preview from an export, and a queued job from a completed file. If the user wants monitoring, open the dashboard with `open_studio` and report the render count, stage, waiting decisions and latest event. A reverse render can lower the latest frame number while increasing the completed count.

For a read-only request, inspect existing findings and media without submitting a job, recording a signoff, changing a version or writing observations to the database. For a requested recorded audit, `review_project` stores a new check result. Use its findings to guide inspection.

1. Compare first and last frames of each shot with the adjacent shot and the approved reference. Check pose, location, wardrobe, prop, light, camera axis and gaze. For a returning character, compare the earlier episode too.
2. Scrub interaction frames. Confirm that a prop reaches the hand before lifting, stays with its owner and never passes through the set. Separate continuity defects from deliberate changes of framing.
3. For narrated films compare every cut with narration and captions. Inspect audio presence per shot, final duration, missing frames and encoding. Listen to the mix if available. An automatic media check alone does not establish speech accuracy or visual continuity.
4. Report findings by severity with project ID, version, one-based shot, global frame and observed evidence. Distinguish directly verified observations from inferred risks and unavailable checks. For requested annotations, record normalized image rectangles as x, y, width, height.

For a revision request use the production skill. Preserve the current cut for comparison.
