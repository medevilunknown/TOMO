# stallbook

Monthly figures for a craft shop that sells for several makers. It reads the
files our two tills export and prints totals, what each maker earned, and what
should still be on the shelf. Python 3.9 or newer, nothing to install.

```
python3 -m stallbook report 2025-03     # gross, refunds, card fee, net
python3 -m stallbook sellers 2025-03    # what each maker earned, after refunds
python3 -m stallbook stock              # pieces left per item
python3 -m stallbook close 2025-03      # freeze a month
python3 -m stallbook reopen 2025-03     # undo that
```

Add `--json` for output that a script can read and `--data DIR` to use another
data folder than `data/`. Both go before the command:
`python3 -m stallbook --json --data /tmp/copy report 2025-03`.

"Net" is what the card company pays out: gross, minus refunds, minus their fee.

- [docs/data-format.md](docs/data-format.md): the files from the tills
- [docs/closing.md](docs/closing.md): closing and reopening months
- [CONTRIBUTING.md](CONTRIBUTING.md): before you change something
