# contact@collegefbanalytics.com: free Cloudflare Email Routing (owner steps)

**Purpose:** mail to `contact@collegefbanalytics.com` is forwarded to the owner's private inbox. The private address is never published, committed or shown on the site.

**Cost:** Cloudflare Email Routing is free and needs no paid plan.

**Who can do it:** these steps need the owner's Cloudflare login. Automation has no access to the account and does not need any.

## Set up forwarding
1. Sign in at https://dash.cloudflare.com and choose the `collegefbanalytics.com` zone.
2. Open **Email → Email Routing** and select **Get started** (or **Enable Email Routing**).
3. **Destination addresses → Add destination address:** enter the private inbox, then open the verification email Cloudflare sends and confirm it.
4. **Routing rules → Create address:**
   - Custom address: `contact`.
   - Action: **Send to an email**.
   - Destination: the verified inbox.
   - Save.
5. When asked, let Cloudflare **add the DNS records** automatically:
   - three `MX` records (route1/2/3.mx.cloudflare.net);
   - an SPF `TXT` record (`v=spf1 include:_spf.mx.cloudflare.net ~all`).

   If the zone already has other MX records, Cloudflare asks before replacing them. The domain has no mail today, so accept.
6. Leave **Catch-all** disabled, so only `contact@` is accepted.

## Test
1. From any other account, send a message to `contact@collegefbanalytics.com`. It should arrive within a minute.
2. Check **Email Routing → Activity log**, which shows each delivery or rejection.

## Replying (optional, free)
- Forwarding receives mail only. Replies come from the private address unless a "send as" alias is set up.
- **Gmail:** Settings → Accounts → **Send mail as** → add `contact@collegefbanalytics.com`.
  - Use Gmail's own SMTP (`smtp.gmail.com`, port 587) with a Google **app password**.
  - Confirm with the code that arrives through the new forwarding rule.
- Extend SPF if Gmail sends for the domain: `v=spf1 include:_spf.mx.cloudflare.net include:_spf.google.com ~all`.

## Afterwards
Tell Claude or ChatGPT that delivery works. The privacy and contact pages (PR #269) can then be published.
