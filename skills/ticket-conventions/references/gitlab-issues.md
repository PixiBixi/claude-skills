## GitLab issues: the flags that hang

```bash
glab issue create --title "..." --description-file <tempfile> --label a,b --yes --no-editor
```

- **`--yes`**: without it, `glab` waits for a submit confirmation keypress nobody can send. It reads as a hung tool call, not as a stuck prompt.
- **`--no-editor`**: without it, `glab` opens `$EDITOR` for the description, same outcome.
- **`--description-file`**: write the body to a temp file first, so newlines and backticks survive the shell.
