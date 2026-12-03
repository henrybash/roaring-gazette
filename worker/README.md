# Heart counter API

A tiny Cloudflare Worker that stores article hearts in Cloudflare KV. The free plan is plenty.
Until it's set up, the heart buttons simply don't appear on the site.

- One heart per visitor per article (visitors are told apart by a salted hash of their IP; raw IPs are never stored)
- Visitors can take their heart back
- Only the newspaper's own site can add hearts, and there's a per-visitor rate limit

## Set it up (about 10 minutes)

You need a free Cloudflare account (https://dash.cloudflare.com/sign-up) and Node.js.

```bash
cd worker
npx wrangler login                              # opens the browser to sign in to Cloudflare
npx wrangler kv namespace create HEARTS         # prints an id = "..."
```

1. Paste that id into `wrangler.toml`, replacing `REPLACE_WITH_YOUR_KV_NAMESPACE_ID`.
2. Set a secret salt (any long random text) and deploy:
   ```bash
   npx wrangler secret put SALT
   npx wrangler deploy                           # prints https://gazette-hearts.<you>.workers.dev
   ```
3. On GitHub: repo **Settings → Secrets and variables → Actions → Variables → New repository variable**
   - Name: `HEARTS_API_URL`
   - Value: the `https://gazette-hearts.<you>.workers.dev` address from step 2
4. Re-run the deploy (Actions → Deploy to GitHub Pages → Run workflow). Heart buttons now appear on every article.

If you move to a new domain, add it to `ALLOWED_ORIGINS` in `wrangler.toml` and run `npx wrangler deploy` again.

## Test locally

Put `PUBLIC_HEARTS_API=https://gazette-hearts.<you>.workers.dev` in a `.env` file in the project root
(it's git-ignored) and run `npm run dev`. `http://localhost:4321` is already allowed.
