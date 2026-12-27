# Files from the tills

## `data/exports/*.csv`

Someone exports the tills every two weeks or so. The file is named after the
day of the export, so sorting by name sorts by age.

| column | meaning |
|---|---|
| `till` | `T1` (counter) or `T2` (garden room) |
| `date` | day of the sale |
| `receipt` | number printed on the receipt |
| `line` | line on that receipt, from 1 |
| `item`, `qty`, `price` | what was sold, how many, price of one in EUR |
| `seller` | the maker who gets the money |

Things to know:

- Exports overlap. The same sale is often in two files and counts once.
- When a line was corrected at the till, the newer export has the corrected
  line. The newest export is right, for the money as well as for the stock.
- Both tills got new software on 24 February 2025. Before, dates looked like
  `21/02/2025` and receipt numbers just went on and on. Now dates look like
  `2025-02-21`, and each till starts again at receipt 1 every morning. The new
  software also writes older sales with the new kind of date.

## `data/refunds.csv`

`date` is the day we gave the money back, and the refund belongs to that month.
`till`, `sale_date`, `receipt` and `line` say which sale it was. The refund is
`qty` times the price of that line and is taken off that line's seller. The
pieces go back on the shelf.

## `data/stock.csv`

The last count of each item. Sales and refunds from `counted_on` onwards change
the number; we count before opening.
