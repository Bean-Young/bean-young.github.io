# Google Scholar citation updates

The homepage reads citation data from the `google-scholar-stats` branch.
Counts come from Google Scholar, not OpenAlex or Semantic Scholar.

## SerpAPI setup

1. Register for the **Free** plan at https://serpapi.com/users/sign_up?plan=free.
2. Add the API key as the repository Actions secret `SERPAPI_API_KEY`.
   Do not commit it, paste it into issues, or put it in frontend JavaScript.
3. Run **Get Citation Data** using **Run workflow** on `main`.
4. Verify `gs_update_status.json` has `status: ok`, a new `last_success`,
   and `gs_data.json` has `source: Google Scholar via SerpAPI`.

With the secret configured, the crawler uses the Google Scholar Author API.
One response supplies both total citations and publication citation counts.
Without the secret it retains the direct public-profile fetch as a fallback;
GitHub-hosted runners may be blocked by Google with HTTP 403.

The schedule runs once daily (02:17 UTC / 10:17 Asia/Shanghai), with at most
two attempts per run. Typical usage is 28-31 calls per month; two attempts
on every run would use at most 62. Push/manual runs also use quota.
As verified on 2026-12-08, the provider lists 250 free searches per month.
Choose the Free plan; this code never purchases a plan or upgrades an account.
Quota exhaustion retains the last known count and records stale status.

The API key is sent only to `https://serpapi.com/search.json` during the
Actions fetch step, never to a visitor's browser. Error logs omit the
authenticated request URL and provider error response body.

`last_success` records the actual successful fetch, not a scheduled attempt.
Expected access restrictions preserve cached data and produce a warning;
unexpected pipeline failures still fail the workflow.
