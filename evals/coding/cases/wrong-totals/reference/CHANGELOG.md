# Changelog

## Unreleased

- Since the tills start again at receipt 1 every morning, sales of different
  days were taken for the same sale. Totals, makers' earnings and stock were
  wrong from 24 February on. February and March are closed again with the right
  figures.

## 1.4.0 (2025-03-29)

- The card fee is now rounded half to even, the way the card company does it.
  Until now it was always rounded up.
- `sellers` sorts by name.

## 1.3.1 (2025-02-25)

- Reads the new date format of the tills.

## 1.3.0 (2024-11-02)

- `stock`: pieces left per item since the last count.
- Exports may overlap; sales that are in two files are counted once.
