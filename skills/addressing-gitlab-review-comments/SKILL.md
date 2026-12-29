---
name: addressing-gitlab-review-comments
description: >-
  Use when a reviewer, human or bot, left comments on a GitLab MR of yours to address: "check la review de {name}", "check la review de la MR", "réponds à la review", "fix les retours", "fix {MR number}" after a review, an MR URL plus "review" or "commentaire". Not for reviewing someone else's MR (platform-mr-review).
---

# Addressing GitLab MR Review Comments

## Overview

Inline review comments on a GitLab MR live in **discussions** (threads anchored to a file+line). The whole loop (fetch with position → fix → reply → resolve → re-request the review) runs through `glab api`. This skill is the proven command sequence; the gotcha is that the obvious command (`glab mr view --comments`) gives you the comment text but **not the file/line position**, so you can't tell what each comment refers to.

**REQUIRED BACKGROUND:** Use `superpowers:receiving-code-review` for the judgment part: evaluate each comment with technical rigor and verify it's correct *before* applying. This skill only covers the GitLab mechanics.

## Setup

```bash
MR=511                                          # the MR iid
PROJ="<group>%2F<subgroup>%2F<project>"         # URL-encoded full path
API="projects/$PROJ/merge_requests/$MR"
```
URL-encode the path (`/` → `%2F`). Get it from `glab repo view` if unsure.

## 1. Fetch comments WITH position

`glab mr view $MR --comments` does NOT include line positions, so don't use it for inline comments. Hit the discussions API and parse `position`. `--paginate` is mandatory: the endpoint returns 20 threads per page, and without it the rest are dropped with no error. Already-resolved threads are skipped:

```bash
glab api --paginate --output ndjson "$API/discussions" | python3 -c '
import sys, json
for line in sys.stdin:
    d = json.loads(line)
    n = d["notes"][0]
    if n.get("system") or n.get("resolved"): continue
    p = n.get("position") or {}
    print(d["id"], "|", n["author"]["username"], "|", n["body"])
    if p: print("   ->", p.get("new_path"), "new_line:", p.get("new_line"), "old_line:", p.get("old_line"))
'
```

- **`new_line`** = the line in the *current* (post-change) file → this is what you read to interpret the comment.
- A comment on a changed line carries both `old_line` and `new_line`; anchor on `new_path` + `new_line`.
- No `position` → it's a general (non-inline) comment.
- Print `d["id"]` whole: the API wants the full 40-char id, an 8-char prefix returns `404 Discussion Not Found`.

## 2. Read the code at each `new_path:new_line`, then fix

Open the file at the cited line so the comment makes sense in context. Apply the fix only after evaluating it (see receiving-code-review). Commit as one review-fix commit and push:

```bash
git add <files>
git commit -m "fix(<scope>): address review on <thing>"   # Conventional Commits, ticket id in the body
git fetch origin <target> && git rebase origin/<target>
git push --force-with-lease   # a plain `git push` is enough only if the rebase was a no-op
```

## 3. Reply to and resolve each thread

Posting to a discussion's `notes` endpoint auto-threads the reply (no `in_reply_to_id` needed). Then PUT `resolved=true` (there is no `glab mr note resolve`):

```bash
DISC="<discussion id from step 1>"
glab api -X POST "$API/discussions/$DISC/notes" -f "body=Done: <what you changed>."
glab api -X PUT  "$API/discussions/$DISC?resolved=true"
```

Never wrap `glab` in a shell function: permission allow rules only match the literal command, so write both calls in full for each thread.

## 4. Check, then ask for a new review

A push does not make a reviewer look again, and a review bot does not run again on its own: without this step the MR sits there with every thread closed and nobody working on it.

First list what is still open. Run step 1 again, it must print only the threads left open on purpose. General threads (no `position`) are the ones forgotten most often.

Then re-request each reviewer whose approval is missing, once per round of fixes, after the push:

```bash
glab api -X POST "$API/notes" -f "body=/request_review @<reviewer>"
glab api "$API/reviewers" | jq -c '.[] | {user: .user.username, state}'   # expected: unreviewed
```

`glab mr update --reviewer +<reviewer>` is not a re-request: GitLab records a removal and an addition, and a bot does not start on it. When a project hook or doc prescribes another way (the GraphQL `mergeRequestReviewerRereview` mutation), use that one.

Wait with the bundled script, in the background, started after your own replies and resolves. Give it its own call: chained after the posts, the user sees nothing and thinks nothing was posted.

```bash
bash "${CLAUDE_SKILL_DIR}/scripts/wait-review.sh" "<group>/<project>" "$MR" 1500
```

It exits 0 when a reviewer finished, the pipeline failed or the MR was merged or closed, 1 when nothing moved in time, 2 when GitLab could not be read (no verdict, not "nothing new"). New comments: back to step 1, until the reviewer approves.

## Writing the reply

Keep it to what changed and why. A reviewer wants the delta, not the investigation.

- **Applied**: one or two sentences. What you changed, anything you widened beyond the cited line, the commit sha. `Done, block style everywhere: all six components, not just this line. Rendered output unchanged. f6511f29`
- **Disagreed or deferred**: the decisive fact first, the option second, the ball back in their court. Two short paragraphs is the ceiling. Cut the retention aside, the third supporting argument, the "happy to discuss" closer.
- Never narrate the sequence of your own corrections, and never restate the reviewer's comment back at them.

## Which threads to resolve

Resolve only the ones you actually closed out.

- **Applied the change** -> reply + resolve.
- **Answered a question and the answer settles it** -> reply + resolve.
- **A decision that is not yours** (target environment, scope, priority) -> reply, **do not resolve**. Resolving a thread the reviewer still has to arbitrate reads as brushing it aside, and it drops off their review list.

## Quick Reference

| Step | Command |
|------|---------|
| List inline comments + position | `glab api --paginate --output ndjson "$API/discussions"` → parse `.notes[].position.{new_path,new_line,old_line}` |
| Reply to a thread | `glab api -X POST "$API/discussions/<id>/notes" -f "body=..."` |
| Resolve a thread | `glab api -X PUT "$API/discussions/<id>?resolved=true"` |
| Ask for a new review | `glab api -X POST "$API/notes" -f "body=/request_review @<reviewer>"` |
| Wait for it | `scripts/wait-review.sh <group/project> <iid> [max seconds]` |
