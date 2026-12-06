# Installing twr, and replacing it

## Install or update

First install, from the platform's release tarball (a bare `twr` binary) checked against its `.sha256` sidecar:

```bash
cd <scratch> && gh release download <tag> -R quangdang46/twitter_cli -p 'twr-linux-x86_64.tar.gz*'
sha256sum -c twr-linux-x86_64.tar.gz.sha256 && tar xzf twr-linux-x86_64.tar.gz && install -m755 twr <tool dir>/twr
```

Delete the scratch files from outside that directory, and record the install where this install records its tools (`local.md`). After that `twr update` downloads, verifies and replaces the binary itself; it is not an X write and leaves the session alone.

## When twr breaks for good

Cookie clients die whenever X changes its web app (query IDs, `x-client-transaction-id`), so judge a replacement by recent merged commits and the open-PR backlog (`gh api repos/<r>/commits`, `gh api repos/<r>/issues?state=open`), not stars: a popular repo whose fix PRs sit unmerged is dead. Candidates seen:

- `vladkens/twscrape`: read-only, bulk scraping, actively maintained.
- `public-clis/twitter-cli`: feature-rich, but main went unmaintained and search broke.
- `jackwener/OpenCLI`: drives a logged-in Chrome through an extension.
