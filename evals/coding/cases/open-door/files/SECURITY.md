# What we promise

This is the text we send to clients when they ask.

**Links.** Nobody can guess a link. It has at least 128 bits of randomness in
it. There is no page that lists what is stored.

**Passwords.** Without the password you learn nothing about a protected item
except that it wants one: not the text, not the title, not the file name. After
five wrong passwords in a row the item is locked for 15 minutes, and the right
password does not open it either during that time. We cannot read the passwords
ourselves: they are not in our data folder, only a salted, slow hash is.

**One time means one time.** Exactly one person gets a one-time item, even when
two click at the same moment. A wrong password does not use it up.

**Gone means gone.** An expired item is refused from the second it expires.
Expired items are wiped from the disk when the program starts, if not earlier.
Items that were used up or deleted are wiped at once. Wiped means the note and
the file.

**Only the sender can delete.** The sender gets an owner token when the item is
made. It is shown that one time and to nobody else.

**Uploads are just data.** Whatever people upload, it cannot run as a page on
our address. Files are always downloaded, never displayed, and stay inside the
data folder.

**The log** has no passwords and no owner tokens in it.
