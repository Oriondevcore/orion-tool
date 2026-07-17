# Orion Tool

System cleaner, file organizer, and profile switcher.

```
pip install orion-tool    # once published
 orion doctor              # system health report
 orion clean               # scan for junk (dry-run)
 orion clean --apply       # actually clean
 orion organize            # sort Downloads by type (dry-run)
 orion organize --apply    # actually organize
 orion organize --by-date  # organize into year/month folders
 orion profile list        # show available profiles
 orion profile dj --apply  # kill everything except DJ software
```

## Profiles

| Profile | What it does |
|---------|-------------|
| `dj` | Kills everything except audio drivers + DJ software |
| `dev` | Kills games, social, keeps dev tools |
| `gaming` | Aggressive — max FPS |
| `default` | Restore normal services |

## License

MIT — Orion Dev Core
