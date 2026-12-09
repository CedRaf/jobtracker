# Running JobStreet on your PC

Since 2026-12-07, JobStreet's Cloudflare check blocks the scraper with HTTP 403
"Just a moment...": plain Python requests from any network, GitHub's runners,
and headless browsers. A **visible** Chromium window from a home connection
still passes. So JobStreet now runs on your PC:

```
Windows Task Scheduler, 11:00 + 15:00 (only while you're logged on)
  └─ scraper\run_jobstreet.bat
       └─ python scraper.py  ── opens a Chromium window ── ph.jobstreet.com
                             └─ results, run log ──▶ Supabase (as before)
```

LinkedIn and Himalayas stay on GitHub Actions, started by the Supabase
scheduler as before.

What changed in the code (branch `jobstreet-playwright`):

| File | Change |
|---|---|
| `scraper/jobstreet_api.py` | Requests go through a visible Playwright Chromium window instead of `requests` |
| `scraper/requirements.txt` | Adds `playwright` |
| `scraper/run_jobstreet.bat` | New: runs `scraper.py` with the project's `.venv`, output appended to `scraper\logs\task.log` |
| `.github/workflows/scraper.yml` | The JobStreet step and its seen-ID cache steps are removed |
| `scraper/tests/test_jobstreet_api.py` | New tests for the browser transport |
| `docs/ARCHITECTURE.md` | Describes the above |

---

## What you need to do

Do these in order. Steps 1–3 can happen before you merge, so you can test first.

### 1. Install Playwright and its browser

In PowerShell:

```powershell
& "E:\Projects\jobtracker\.venv\Scripts\python.exe" -m pip install -r "E:\Projects\jobtracker\scraper\requirements.txt"
```

```powershell
& "E:\Projects\jobtracker\.venv\Scripts\python.exe" -m playwright install chromium
```

The second command downloads Chromium (about 150–200 MB) to
`%LOCALAPPDATA%\ms-playwright`. Run it again after upgrading the `playwright`
package.

### 2. Check the Supabase credentials

`scraper\secrets.json` (gitignored) needs `supabase_url` and
`supabase_secret_key`, the same values as the GitHub secrets `SUPABASE_URL` and
`SUPABASE_SECRET_KEY`. Yours already has both keys. Make sure they point at
the real project, not a test one.

### 3. Test a dry run

A dry run searches and evaluates but writes CSVs to `scraper\output\` instead
of sending anything to Supabase:

```powershell
& "E:\Projects\jobtracker\scraper\run_jobstreet.bat" --dry-run --limit 5
```

A Chromium window opens for a few minutes. **Don't click in it or close it.**
When it's done, check:

- `scraper\logs\scraper.log` should say `Search '...': N results` with N above 0,
  and end with `=== Run finished ===`.
- `scraper\logs\task.log` should say `finished with exit code 0`.

If every search fails with `HTTP 403`, the visible window is being blocked
too, so stop here.

### 4. Review, commit and merge the branch

Review the changes on `jobstreet-playwright`, commit, and merge to `main` your
usual way (`testing`, then `main`). The Supabase scheduler always starts
`scraper.yml` from `main`, so GitHub stops running JobStreet only once the
workflow change is on `main`.

### 5. Clear JobStreet's start times on the dashboard

Dashboard → **Rules → Schedule** → JobStreet:

- **Remove both start times** (11:00 and 15:00). The box then says "No scheduled runs".
- **Leave the switch on.** `scraper.py` checks the same switch and exits with
  "switched off" when it's off, so local runs would do nothing.
- Save.

From then on, Supabase never asks GitHub to run JobStreet. You can do this
step any time, even before merging, to stop the failing 403 runs.

### 6. Create the Task Scheduler task

Run this in PowerShell as yourself. No admin needed for a task that runs as you.

```powershell
$action    = New-ScheduledTaskAction -Execute "E:\Projects\jobtracker\scraper\run_jobstreet.bat" -WorkingDirectory "E:\Projects\jobtracker\scraper"
$triggers  = @((New-ScheduledTaskTrigger -Daily -At 11:00), (New-ScheduledTaskTrigger -Daily -At 15:00))
$settings  = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 45) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive
Register-ScheduledTask -TaskName "JobTracker - JobStreet" -Action $action -Trigger $triggers -Settings $settings -Principal $principal
```

What each setting does:

| Setting | Effect |
|---|---|
| `-LogonType Interactive` | "Run only when user is logged on". Needed for the visible browser window |
| `-StartWhenAvailable` | "Run task as soon as possible after a scheduled start is missed". If the PC was off at 15:00, it runs after you log in; missing both times gives one run, not two |
| `-MultipleInstances IgnoreNew` | Never two runs at once |
| `-ExecutionTimeLimit 45 min` | Same limit as the old GitHub job |
| battery switches | Runs on a laptop that's unplugged |

Optional: add `-WakeToRun` to the `New-ScheduledTaskSettingsSet` line to wake
the PC from sleep for a run. You still need to be logged in.

The times are your PC's clock. They match Manila time only if Windows is set to
the Philippines time zone.

**Using the Task Scheduler window instead:** Create Task, not Basic Task.
- *General*: "Run only when user is logged on".
- *Triggers*: two Daily triggers, 11:00 and 15:00.
- *Actions*: Start a program, `E:\Projects\jobtracker\scraper\run_jobstreet.bat`, with "Start in" set to `E:\Projects\jobtracker\scraper`.
- *Conditions*: untick "Start the task only if the computer is on AC power".
- *Settings*: tick "Run task as soon as possible after a scheduled start is missed", set "Stop the task if it runs longer than" to 1 hour, and choose "Do not start a new instance".

### 7. Check the first real run

Start it once by hand rather than waiting for 11:00:

```powershell
Start-ScheduledTask -TaskName "JobTracker - JobStreet"
```

Then check:

- `scraper\logs\task.log` ends with `finished with exit code 0`.
- The dashboard's **Analytics → Scraper health** shows a new JobStreet run with its counts.
- New JobStreet jobs, if there were any, appear on the dashboard.

To see the task's last run time and result:

```powershell
Get-ScheduledTaskInfo -TaskName "JobTracker - JobStreet"
```

---

## Day to day

- **Manual run:** double-click `scraper\run_jobstreet.bat`, or use
  `Start-ScheduledTask` as above. The dashboard's run button no longer runs
  JobStreet.
- **While it runs,** a Chromium window is open for a few minutes. Leave it
  alone; clicking in it or closing it can break that run.
- **Logs:**
  - `scraper\logs\scraper.log` is the scraper's own log.
  - `scraper\logs\task.log` has each start, any crash before logging began, and the exit code.
  - Both are gitignored, and neither is uploaded anywhere.
- **Changing the times:** edit the task's triggers, not the dashboard's
  Schedule tab. JobStreet's times there must stay empty.
- **Stopping JobStreet:** disable the task
  (`Disable-ScheduledTask -TaskName "JobTracker - JobStreet"`), or switch
  JobStreet off on the Schedule tab. Local runs then exit with "switched off".

## Known gaps

- **A run cut off midway stays "running" on the dashboard.** This happens if the
  PC sleeps, shuts down or the window is closed. On GitHub, `close_runs.py` marks
  such rows "interrupted", but it only works inside a GitHub run.
- **No email when JobStreet is blocked.** If Cloudflare starts blocking the
  visible window too, the run fails with "Every search failed" in
  `scraper.log` and on the Scraper health panel, but no email is sent. The
  LinkedIn rate-limit email only works inside GitHub Actions.
- **GitHub still installs Playwright** on every run, since it's in
  `requirements.txt`, though only the JobStreet scraper uses it. It costs a few
  seconds per run and does no harm.
