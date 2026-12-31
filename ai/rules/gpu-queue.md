# GPU Jobs

Any command that uses the GPU (simulation, training, evaluation, rendering) goes through the
task-spooler (`tsp`) queue instead of running directly, so GPU jobs never run at the same time.
Add jobs with `jb add` (jobboard, `~/Desktop/job`), not with plain `tsp`: its page shows when the GPU
will be free, from the times given here.

```bash
jb add -L <short-label> --est <minutes> --batch <name> -- bash -c 'cd <folder> && <command> > <log-file> 2>&1'
```

- **`-L` and `--est` on every job.** Take the minutes from earlier runs of the same kind, and say so when
  they are a guess. One job without `--est` hides the end time of the whole queue.
- **`--batch`** when an experiment has several jobs: they are shown and notified as one. Use a new name for
  each experiment, because jobs with the same name are put together however far apart they were added.
- **Log**: `jb add` keeps the output in `~/.local/state/jobboard/logs/`. Redirect only to keep the log next to
  the results, and start with `cd <folder> &&` or use an absolute path, so that the page finds it.
- **A job that needs another one**: `jb add` has no `tsp -D`. End the first with `&& touch <out>/done`, start the
  second with `test -e <out>/done &&`, and remove an old `done` before the first one runs.
- Check the queue with `tsp`, and wait for a job with `tsp -w <id>`. Read the log file; `tsp -c <id>` is empty
  when the output is redirected.
- No secrets in commands or labels: the page shows them without a password.
- Do not change the slot count (`tsp -S`) or remove or stop other jobs. Avoid `tsp -k` right after a job starts:
  a bug in `tsp` can end all programs of the user.
- Without `jb` on a machine, use `tsp -L <short-label> bash -c '<command> > <log-file> 2>&1'`.
