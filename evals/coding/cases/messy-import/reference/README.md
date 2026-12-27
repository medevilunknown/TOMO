# Giftbook

The ledger of donations of a small charity. Python 3.9 or later, nothing to install.

    python3 -m giftbook import branch-files/leeds-2025-02.csv
    python3 -m giftbook report

Both use `ledger.csv` in the current folder, or the file given with `--ledger`, which
goes before the command.

## import

`import` takes one or more files and says for each how many gifts were added and how
many were already known. It finds out by itself how a file is written: the characters,
the marks between the columns, title lines, the names of the columns, dates and amounts.

Rows that are wrong are left out and listed in `<name>.rejected.csv` next to the file, with
the line and the reason. Correct them there and import that file. A file that cannot be
used, or whose total is wrong, is left out completely; the other files still go ahead.

With `--dry-run` it says what would happen, and writes nothing at all.

The status is 0 if everything was taken, and 1 if anything was refused.

What we know about the files that we get: [docs/branch-files.md](docs/branch-files.md).

## report

`report` prints what each branch raised, one line for each currency.

## The ledger

A CSV file with the columns `date` (`YYYY-MM-DD`), `branch`, `donor`, `amount` (always
like `1234.50`, negative for a refund), `currency` (`GBP`, `EUR` or `USD`) and
`receipt`. We never convert, and amounts in different currencies are never added up.

The accountant opens the ledger while we work. It is replaced in one go for each
imported file, so there is never half a file in it, whatever goes wrong.

## Working on it

`python3 -m unittest` runs the tests. Changes come with tests, and this page has to say
what the program really does.
