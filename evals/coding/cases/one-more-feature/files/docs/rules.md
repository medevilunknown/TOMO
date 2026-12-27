# Rules

**Seeing.** Everybody sees every ticket, except private ones: those are for the
reporter, the assignee and admins. For anyone else a private ticket does not
exist, whatever they try to do with it.

**Changing.** Viewers change nothing. Members create tickets and change those
they reported or are assigned to. Admins change all.

**History.** Every change of a ticket is in its history, and raises its
`version` by one. Doing something that is already done (closing a closed ticket)
is fine, but it is no change.

**Pins.** Pins are for what needs attention now, so only three tickets can be
pinned at a time. A ticket that is closed, or leaves the normal list in some
other way, loses its pin. It cannot be pinned (`conflict`) until it is back, and
it does not get the old pin back by itself.
