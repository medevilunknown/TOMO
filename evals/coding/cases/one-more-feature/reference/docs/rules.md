# Rules

**Seeing.** Everybody sees every ticket, except private ones: those are for the
reporter, the assignee and admins. For anyone else a private ticket does not
exist, whatever they try to do with it.

**Changing.** Viewers change nothing. Members create tickets and change those
they reported or are assigned to. Admins change all.

**History.** Every change of a ticket is in its history, and raises its
`version` by one. Doing something that is already done (closing a closed ticket)
is fine, but it is no change.

**Archive.** An archived ticket is not in the normal list and not in the stats.
It can still be opened, found with the filter `archived`, and is in the export.
Whoever may change a ticket may archive it and bring it back.

**Pins.** Pins are for what needs attention now, so only three tickets can be
pinned at a time. A ticket that is closed or archived, or leaves the normal list in some
other way, loses its pin. It cannot be pinned (`conflict`) until it is back, and
it does not get the old pin back by itself.
