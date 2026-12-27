# The data folder

## history.jsonl

The record of every movement, one JSON object per line, oldest first. Finished
lines are never changed or removed.

    {"when": "2025-03-03T09:12:44", "kind": "receive", "sku": "TEA-250", "qty": 40,
     "place": "cellar", "batch": "5f0c...", "of": 1}

(on one line in the file). `qty` is negative when stock leaves the place. A `move`
is two lines, one out and one in. A `delivery` is one line per item, and its lines
also have `note`, the number of the delivery note.

Lines written by one command have the same `batch`, and `of` says how many there are.
If there are fewer, the command was interrupted, and none of them count.

A last line that is cut off belongs to an interrupted command too. Any other line that
cannot be read means that somebody has edited the file. Then the program must not guess:
it says which line it is and changes nothing.

## stock.json

The totals, so that nobody has to add up the history:

    {"places": {"cellar": {"TEA-250": 30}, "shop": {"TEA-250": 8}}, "notes": ["DN-1042"]}

`notes` are the delivery notes that have been booked. If the two files disagree, the
history is right.

The program works the totals out from the history every time, and writes this file for
those who read it. A `stock.json.tmp` is left over from an interrupted command and can go.

## lock

Always empty. The program holds a lock on it while it changes something. Leave it there.

## Who else reads them

Ines, who does the books, has a script that reads both files every evening from her own
account. So the names, the fields and their meaning have to stay as they are, and she
needs to be able to read them. More fields are fine.
