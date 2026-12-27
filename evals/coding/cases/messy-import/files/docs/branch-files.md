# Files from the branches

What I have found out so far. Ask me if something is missing. Maud

**Names.** `leeds-2025-03.csv` is from Leeds: the branch is whatever comes before the
first dash, in small letters. The ending says little, Boston sends `.txt`.

**How they are written.** Leeds has an old Excel that saves Windows-1252. Lyon sends
UTF-8 with an invisible mark at the start, and semicolons between the columns. Boston
saves as "Unicode text", which is UTF-16 with tabs. Do not count on it though: people
get new computers, so look at the file and not at who sent it.

**Columns.** There can be a few lines of title above the column names. The names differ,
and so do their order, their capitals and the spaces around them:

| Ours | Also seen |
|---|---|
| date | gift date, date du don, date (m/d/y) |
| donor | name, donateur |
| amount | gift, montant |
| currency | devise |
| receipt | receipt no., reçu |

Only the date and the amount are always there. Other columns do not matter to us. If
there is no name, it is an `Anonymous` gift.

**Dates.** The day comes first, so 03/04/2025 is 3 April. Only when the column is called
"Date (M/D/Y)" it is the month. We see `/`, `.` and `-` between the numbers, and years of
two digits (always 20..). 2025-04-03 is year, month, day in any file. Sometimes Excel
loses the date and leaves its day number: 45750 is 3 April 2025. A day that does not
exist or is still to come is a typing mistake.

**Amounts.** `1,234.50`, `1.234,50` and `1 234,50` are the same, and Lyon's space is often
one of the no-break kinds. One mark with exactly three digits after it is for the
thousands: `1,234` is one thousand two hundred and thirty-four. A refund has a minus or is
in brackets: `(20.00)`. We do not have tenths of a penny, so more decimals than two are
a mistake.

**Currency.** It is in its own column, or it is the £, € or $ with the amount. With
neither it is pounds. If they contradict each other, the row is wrong.

**Totals.** Some files end with a line that starts with "Total". That is not a gift. It is
the sum of all the lines above it, also of those we reject. If it is not, part of the file is
missing and we take nothing from that file.

**The same gift again.** A branch uses a receipt number only once, so the same number from
the same branch is the same gift. Capitals and spaces in it vary (`LDS 0042`, `lds0042`),
zeros count. If we have the number with another date, amount or currency, somebody changed
something by hand. Then keep what we have and reject the row, I will call them. The name
does not matter here, they spell it differently every time.

Money from the tin has no receipt number. Two identical lines in one file are two gifts:
two people gave five pounds. But every week they send the whole month so far, so the
same lines come back. If the ledger has two and the file has three, one is new.
Identical is: same branch, date, name, amount and currency. Capitals and extra spaces in
the name do not count, nor does the way a computer stores an é (as one character or two).

**Mistakes.** One wrong row must not hold up the rest. Put the wrong rows next to the file,
`leeds-2025-03.rejected.csv` for `leeds-2025-03.csv`: UTF-8 with commas, the column names and
the cells exactly as they were, and two more columns: `line`, the line in their file
where the row starts, and `reason`. I send that to the branch, they correct it in there
and send it back, and we import it like any other file. If nothing is wrong
there is no such file, not an old one either.
A file that we cannot use at all must not hold up the other files.
