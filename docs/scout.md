# Scout

Scout turns something you found into a draft entry. A person finishes and approves every draft. Nothing is published automatically.

```sh
tomo scout https://github.com/godotengine/godot
tomo scout talk.vtt --url https://www.youtube.com/watch?v=...
tomo scout "Freeze both characters for a moment when the punch lands"
```

| Input | What Scout reads |
|---|---|
| GitHub project | Public facts and the README |
| Hugging Face model, dataset or Space | Public facts and the card |
| arXiv or Hugging Face paper | Title, authors and abstract |
| Web page | Text, when the site's robots.txt allows it |
| YouTube link | Title and channel only. Add a transcript you may use |
| `.txt`, `.md`, `.html`, `.srt`, `.vtt` | The text |
| `.pdf` | The text, with the extra package `pypdf` |
| Screenshot | The text, with the local program Tesseract |
| Video file | A transcript beside it with the same name |
| A submitted issue form, saved as a file | Its answers |

## What you get

A draft in `~/.config/tomo/drafts` with facts, sentences that still need checking, related entries, possible duplicates and a to-do list. Finish the to-do list, then add it in a clone:

```sh
tomo scout ~/.config/tomo/drafts/my-find.json --accept         # preview
tomo scout ~/.config/tomo/drafts/my-find.json --accept --yes
tomo build
```

An invalid entry is refused and the registry stays as it was.

## Safety

- Everything Scout reads is treated as untrusted text. It is never executed or followed. Text that looks like an instruction to an assistant is flagged.
- Input that appears to contain a password or key is refused, and nothing is saved.
- Only public web addresses are allowed. Private networks are blocked, also after a redirect.
- Scout sends no cookies and no logins, and it does not try to get past blocks, paywalls or login pages.

## Why not Scrapling?

[Scrapling](https://github.com/D4Vinci/Scrapling) is listed in TOMO and is a capable project. Scout does not use it. It needs Python 3.10 while TOMO supports 3.9, obeying robots.txt is optional there, and its main strengths are imitating browsers and getting past bot protection, which Scout must not do. A small reader made from Python's standard library is enough for public pages.
