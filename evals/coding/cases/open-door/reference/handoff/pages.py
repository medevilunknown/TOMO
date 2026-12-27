"""The few HTML pages."""

from html import escape

LAYOUT = """<!doctype html>
<html><head><meta charset="utf-8"><title>%s</title></head>
<body><h1>%s</h1>
%s
</body></html>
"""

START = """<form id="new"><p><input name="title" placeholder="Title"></p>
<p><textarea name="text" rows="8" cols="60"></textarea></p>
<p><input name="password" type="password" placeholder="Password, if you like"></p>
<p><label><input name="once" type="checkbox"> one time</label></p>
<p><button>Make link</button></p></form><p id="result"></p>
<script>
document.getElementById("new").onsubmit = async function (event) {
  event.preventDefault();
  const f = event.target;
  const answer = await fetch("/api/items", {method: "POST", body: JSON.stringify({
    title: f.title.value, text: f.text.value,
    password: f.password.value || null, once: f.once.checked})});
  const made = await answer.json();
  document.getElementById("result").textContent = made.error ||
    location.origin + made.url + "  (to delete it: " + made.owner_token + ")";
};
</script>"""


def page(title, body):
    return LAYOUT % (escape(title), escape(title), body)


def ask_password(message=""):
    return page("Password needed", """<p>%s</p><form method="post">
<input type="password" name="password"> <button>Open</button></form>""" % escape(message))


def show(item, ticket=""):
    """`ticket` lets the download link work without asking for the password again."""
    if "filename" in item:
        body = '<p>%s (%d bytes)</p><p><a href="/i/%s/raw%s">Download</a></p>' % (
            escape(item["filename"]), item["size"], item["id"],
            "?ticket=" + ticket if ticket else "")
    else:
        body = "<pre>%s</pre>" % escape(item["text"])
    return page(item["title"], body)
