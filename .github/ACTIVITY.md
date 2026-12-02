# GitHub-only profile activity updater

Everything required to run this updater is committed in amar-n67/amar-n67:
- .github/scripts/update_activity.py fetches live public GitHub API data.
- .github/scripts/test_update_activity.py verifies discovery, pagination, branch counting, SHA deduplication, IST dates, source links and independent dropdowns.
- .github/workflows/update-activity.yml runs on GitHub-hosted Ubuntu runners.
- README.md stores the published result.

There is no local script, local repository, Mac timer, Codex session, credential file, cache or database required by this workflow. Deleting computer copies does not stop it. It uses the ephemeral built-in GITHUB_TOKEN with contents:write, without a personal token or additional secret.

## Discovery and displayed data

Each refresh paginates the owner's public repository list from GitHub. New original projects and forks are discovered automatically; renamed/deleted repositories are reconciled. Private repositories are not published.

Original-project activity includes every author and all current branch tips, with paginated commit traversal. Unique SHAs are deduplicated within each project and across projects in the headline total. Exact source commits are linked. Local-only work cannot appear until it is pushed.

My projects lists originals, excluding forks and this profile repository. Forked repositories has its own independent dropdown. Both lists show latest GitHub push time in IST, including pushes to forks. Fork upstream histories are not added to original-project commit counts.

ShowTime and HospitalFlow have verified application-stack labels; other repositories use GitHub's reported language. Descriptions come from repository metadata.

## Execution

The workflow requests a refresh every ten minutes, supports Run workflow, and runs when the updater is changed. GitHub may delay or drop scheduled jobs; this cadence is not an exact-time guarantee. Public-repository schedules may be disabled after 60 days without repository activity. See GitHub's Actions troubleshooting documentation.

Each successful fetch updates Last successfully pulled in IST. API failures leave the last published README unchanged. Only ACTIVITY:START through ACTIVITY:END is regenerated; other README content is preserved.

Publishing uses the latest remote README. If another edit wins the push race, the workflow regenerates from that edit and retries, without force-pushing or rebasing generated timestamps.

Immediate cross-repository dispatch is not configured. It requires a separately configured, narrowly scoped credential; a source repository's GITHUB_TOKEN cannot write to this profile repository. No additional credentials are provisioned here.

## Verification

Read the Actions run summary for per-project commit counts, branch counts and exact source SHAs. A successful manual or push-triggered run proves the GitHub-hosted workflow works, but does not prove a scheduled event was dispatched.
