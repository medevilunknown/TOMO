# Closing a month

`close` writes the figures of a month to `data/closed/<month>.json`. From then
on `report` and `sellers` show those figures, whatever later exports say.

`reopen` throws the frozen figures away, so the month is worked out afresh.

If closed months turn out wrong because of a mistake in stallbook, reopen and
close every month the mistake touched, not only the one somebody noticed, and
write a line for each in `data/closed/NOTES.md`. A month that has been filed
with the tax office stays as it was filed; `NOTES.md` says which ones.
