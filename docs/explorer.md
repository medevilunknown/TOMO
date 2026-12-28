# Explorer and website

The explorer is one HTML file with every entry. It works offline, needs no server and contains no tracking.

```sh
tomo export --format explorer      # or: python3 export.py
```

Open `Explorer.html` in a browser. You can search in plain words, filter, read entries, copy prompts, compare up to a few alternatives, follow connections and keep bookmarks. Bookmarks stay in your browser.

Describe a look, such as "realistic graphics", and the first result holds the professional words with a prompt to copy.

Search uses the same rules as the `tomo` command. A test compares the results of both.

## Publish it as a website

The [website workflow](../.github/workflows/website.yml) puts the same file on GitHub Pages. It runs only when a maintainer starts it.

1. In the repository settings, open **Pages** and choose **GitHub Actions** as the source.
2. Open **Actions**, choose **Website** and select **Run workflow**.

It has not been published yet.
