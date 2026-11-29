# Activity updater

The README activity section is plain Markdown. Only content between
ACTIVITY:START and ACTIVITY:END is regenerated. No image service is involved.

The workflow polls at minutes 7, 17, 27, 37, 47 and 57 every hour, supports Run workflow,
and runs when its implementation changes on main. The first push run must
succeed before treating the automation as operational. View its logs in Actions.
GitHub may delay or drop scheduled jobs; public repository schedules can be
disabled after 60 days without repository activity. Re-enable in Actions if needed.

All three repositories were public when configured. The built-in GITHUB_TOKEN
has contents:write for this profile repository; public source API reads need no
additional secret. The script uses that token for authenticated rate limits.
If a source becomes private, the script fails without replacing the last good
section. It intentionally refuses to publish private repository activity.
Branch protection or repository Actions restrictions may require configuration;
the updater never force-pushes.

Counts include every author and every commit reachable from current branch tips.
Both branch and commit endpoints are paginated (100 per page, through exhaustion).
SHAs are deduplicated within repositories and across repositories for the headline.
Deleted/unreachable branches are excluded. Branch tips are captured before traversal;
concurrent pushes appear on the next poll. Dates use commit committer timestamps.
Each successful complete poll updates the last-pulled timestamp (IST and UTC), so a timestamp refresh is committed even when counts are unchanged.

Immediate cross-repository updates are not configured. A normal source push does
not trigger this profile workflow; expect up to 10 minutes plus scheduling delay.
Secure optional setup would use a short-lived GitHub App installation token,
or an expiring fine-grained PAT scoped only to amar-n67/amar-n67 with Contents:
write (required by repository_dispatch). Store it as an Actions secret in each
source repository, never in a file. Add a trusted push workflow there to POST
the fixed event_type "source-activity" to this profile's dispatches endpoint,
and add repository_dispatch types: [source-activity] here. Do not execute payload
content or expose the secret to pull-request jobs. No credential is provisioned
or assumed by this implementation.

## Automatic discovery

Every poll paginates GET /users/amar-n67/repos (type=owner), including all owned
public repositories, forks and archives. Newly created repositories, branches,
commits, tags, published releases, open issues and open pull requests are reflected
in the next successful poll. Renamed or deleted repositories are reconciled too.
The profile repository itself is excluded to avoid self-generated commit loops.
Empty repositories are listed with zero commits. Private repositories are excluded
without publishing their names or activity. This is a current-state dashboard,
not an audit feed for every GitHub event (such as comments or discussions).
Every collection is paginated. API failures retain the previous complete README.
No additional token is needed for public repository discovery.

## Learning forks

Public forks are automatically discovered and shown with original repositories and the profile repository in a visible all-public-repositories table. They do not contribute upstream commit, branch, issue, or release totals to the original-project activity dashboard. Only original projects receive the expensive all-branch SHA traversal. This keeps ten-minute refreshes practical with large learning libraries and preserves upstream authorship. A newly created original repository still enters the activity table automatically; a new fork enters the learning library automatically. Forking does not execute upstream code or enable its workflows.
