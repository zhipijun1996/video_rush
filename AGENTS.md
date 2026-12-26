# Video Rush

For Bilibili uploads, QR sign-in and creator queries use the bilibili-publisher plugin. If unavailable in this host, follow plugins/bilibili-publisher/skills/bilibili-publish/SKILL.md directly. Only an explicit publishing instruction for an identified approved version authorizes submission. Keep all credentials and receipts out of Git.

Latest user posting preference (2026-11-06): no Git hosting/Pages websites in audience-facing Bilibili descriptions, dynamics or titles. Keep exact provenance in internal source manifests. Use `video_rush.posting_policy` for public copy. More attention-grabbing, factual titles are requested. User explicitly authorizes cleaning Git website references from all already-published descriptions and submitting the approved ep012 movie as public ep11, now **scheduled for 2026-11-06 19:00 Asia/Shanghai**, not immediate publication. Preserve existing posts' titles, media, topics and collections; do not reupload them.

Video Rush owns production code, stories, skills and edit rules. `gunman-rush` is an external **read-only** source. Never edit, import inside, checkout, reset, commit or push that source repo. Run old game versions only in `build/recordings/` archives. User instructions override these local defaults.

For narrated videos, including recuts, present the full proposed spoken script in chat for user review first. Stop before voice production, scoring, shot editing, rendering or dispatching a render workflow until the user approves the script. Revision feedback alone is not approval. Present substantive rewrites for approval again. Keep publication permission separate. This supersedes any conflicting instruction to proceed automatically.

For natural language video requests, invoke the four local skills in sequence across the review boundary (research and direction first, footage and production after approval). The Codex host does research/creative direction; the Python CLI performs deterministic synthesis/rendering. An unknown topic producing a director brief is not a finished video. Continue authoring its JSON specs yourself, then run produce; do not ask the phone-only user to edit JSON.

- `.agents/skills/history-researcher/SKILL.md`
- `.agents/skills/video-director/SKILL.md`
- `.agents/skills/footage-producer/SKILL.md`
- `.agents/skills/video-producer/SKILL.md`

Use full SHA + repository-relative asset path + blob/hash. Distinguish original recording, later historical reconstruction, positioned screenshot, preview, concept art and explanatory diagram. Same-seed claims require evidence of equal seed/recipe/version. Never synthesize gameplay or fabricate voice, execution, user feedback or independent review. Preserve technical/experience/art/rights statuses separately.

Keep media, API dumps and logs in ignored `build/`; commit authored specs, curated story index, rights notes and concise verification summaries. On failures preserve state/logs, fix the real cause, resume cached stages. No upload to Bilibili. The user explicitly authorized direct GitHub Prerelease delivery for all subsequent episodes (2026-10-21). Use local rendering -> validation -> commit/push -> prerelease; do not use Actions/Artifact as the normal delivery route. Do not create a stable Release or overwrite existing published media. See docs/editorial-style.md for the entertainment-first pacing, original memes and restrained self-deprecating humor.

Run `pytest` and real end-to-end production for pipeline changes. `python -m video_rush validate <episode dir>` is technical verification; phone review remains pending. Avoid claiming an unexecuted workflow works remotely. Do not spawn other agents unless the user explicitly requests delegation.

Every prerelease must include final.mp4, cover.png, standalone bilibili.md with title and description, and a complete delivery ZIP; show submission copy in release notes. Missing mandatory files blocks publication.

User exception (2026-10-21): GitHub Release uploads remained unauthorized; the user now explicitly requested Actions download for the current episode. Use produce.yml and tools/dispatch_actions.py to rerender on a GitHub-hosted runner with a hash-verified compressed derivative of the requested BGM. Direct cloud-to-Artifact storage was denied; do not retry or bypass the denied Azure host. This exception authorizes Actions delivery; do not ask for Release credentials before proceeding.

User exception (2026-10-29): Bilibili login and account inspection are authorized. Bilibili submission is now permitted for the specific video/revision and posting materials explicitly approved by the user; it is not automatic for every produced episode. The user requested an ep02 repost/activity test, with the exact action awaiting clarification after discovering the official first-publication/repeat-submission restriction. Do not submit other episodes, delete old posts, or claim contest eligibility from an upload success. Follow docs/bilibili-publishing.md for the user's title/topic preferences and the distinction between production IDs and public episode numbers. Never commit login credentials or put them in downloadable artifacts.

Latest steering supersedes the ep02 request: the user instead selected videos published on/after October 24. Actual creator reads identify public ep05/ep06/ep07; all already have the contest suffix, activity tag, and topic_id=1340873. Preserve these originals: reposting identical content is unnecessary and still conflicts with the first-publication/no-repeat requirement. No Bilibili mutation has been performed. Collection listing is empty; official rules require a same-product collection. See docs/bilibili-post24-check.json; do not infer either contest acceptance or definitive collection-feature permission from these checks. Do not submit unrelated or new videos without their approval.
