# Stockroom

Keeps track of what is on the shelves of a small shop. Python 3.9 or later on macOS
or Linux, nothing to install. Everybody works on the same folder, set with `--data`
or `STOCKROOM_DATA` (default: `data`).

    python3 -m stockroom receive TEA-250 40 cellar
    python3 -m stockroom ship TEA-250 2 shop
    python3 -m stockroom move TEA-250 10 cellar shop
    python3 -m stockroom delivery DN-1042 delivery.csv
    python3 -m stockroom show

- `show` prints one line for each item and place: item, place and number, separated by
  tabs. Items that have run out are left out.
- `delivery` books a whole delivery note. The file has the columns `sku`, `qty` and
  `place`. A note is booked once: booking it again says so and changes nothing.
- `history` prints every movement.

A command that worked exits with 0. One that was refused, for example because there is
not enough on the shelf, exits with 1 and changes nothing.

The files are described in [docs/data-files.md](docs/data-files.md).
Changing the code? See [CONTRIBUTING.md](CONTRIBUTING.md).
