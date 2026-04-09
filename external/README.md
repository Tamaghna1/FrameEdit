# external/

This directory holds clones of the upstream repositories used by FrameEdit.

**Contents are NOT committed to this repository.**  
They are populated by running `scripts/setup.sh`.

## Repos cloned here

| Directory | Repository | Purpose |
|-----------|-----------|---------|
| `GenHowTo/` | https://github.com/soCzech/GenHowTo | Action/state transformation learning from procedural videos |
| `ShowHowTo/` | https://github.com/soCzech/ShowHowTo | Scene-conditioned step-by-step visual instruction generation |

## Pinned commits

After running `scripts/setup.sh`, the file `external/EXTERNAL_COMMITS.txt` will record
the exact commit SHAs that were checked out, allowing you to reproduce results.

## Re-cloning

```bash
bash scripts/setup.sh
```

This is idempotent: if the directories already exist the script will skip cloning and
only update `EXTERNAL_COMMITS.txt`.
