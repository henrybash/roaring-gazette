# The Roaring Gazette

The student newspaper of **Julius West Middle School** (Rockville, MD), published by the JWMS Newspaper Club at
[theroaringgazette.net](https://theroaringgazette.net).

Built with [Astro](https://astro.build) + [Tailwind CSS](https://tailwindcss.com), edited with
[Decap CMS](https://decapcms.org) at `/admin`, and hosted for free on **GitHub Pages**.

| Path | What it is |
| --- | --- |
| `src/content/articles/*.md` | One Markdown file per article from the last 3 months (frontmatter + body) |
| `src/content/archive/*.md` | Older articles, moved there monthly by `scripts/archive-old.mjs` (same URLs on the site) |
| `public/images/articles/<slug>/` | Images for each article |
| `src/content.config.ts` | Article schema (`title`, `author`, `pubDate`, `category`, `coverImage`, `excerpt`, `draft`, `featured`) |
| `src/lib/categories.ts` | The 16 official categories |
| `src/lib/site.ts` | Site title, subtitle, contact email, social links, navigation |
| `public/admin/` | The newsroom editor (Decap CMS) and its `config.yml` |
| `.github/workflows/deploy.yml` | Builds and deploys the site on every push to `main` |
| `.github/workflows/archive.yml` | On the 1st of each month, moves articles older than 3 months into the archive |
| `scripts/make-thumbs.mjs` | Makes small cover thumbnails (`public/thumbs/`, generated, not committed) before every dev/build |
| `scripts/scrape_wix.py` | One-time migration from the old Wix site |
| `worker/` | Optional heart-counter API (Cloudflare Worker). See `worker/README.md` |

---

## 1. Run it on your computer

Requires [Node.js](https://nodejs.org) 20 or newer.

```bash
npm install
npm run dev        # http://localhost:4321 (live reload)
npm run build      # type-check + build the static site into dist/
npm run preview    # serve the built dist/ folder
```

## 2. Publish with GitHub Pages

1. Push this repository to GitHub (for example `henrybash/roaring-gazette`).
2. On GitHub, open **Settings → Pages** and set **Source** to **GitHub Actions**.
3. Push to `main` (or open **Actions → Deploy to GitHub Pages → Run workflow**).
   After about a minute the site is live at `https://henrybash.github.io/roaring-gazette/`.

The workflow reads the correct URL and base path from GitHub automatically, so links and images work both on the
`github.io/roaring-gazette/` address and on the custom domain. No code changes are needed when switching.

### Point theroaringgazette.net at GitHub (when you're ready to leave Wix)

1. **Settings → Pages → Custom domain**: enter `theroaringgazette.net` and save.
2. At your domain registrar (or in Wix → Domains → *Manage DNS records* if Wix holds the domain):
   - Replace the apex `A` records with GitHub's four IPs:
     `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
   - Set `www` as a `CNAME` to `henrybash.github.io`
3. Wait for DNS to update (minutes to a few hours), then tick **Enforce HTTPS** in Settings → Pages.
4. Re-run the deploy workflow once so the build picks up the new domain.

Tip: in Settings → Pages you can also *verify* the domain for your account to prevent takeovers.

## 3. The newsroom editor (`/admin`)

Editors write and publish articles at **`<your site>/admin/`**, for example
`https://henrybash.github.io/roaring-gazette/admin/` (later `https://theroaringgazette.net/admin/`).
Saving an article commits it to GitHub, and the site redeploys itself in about a minute.

### Turn on username/password logins (one-time setup, about 10 minutes)

The editor needs a login service, because a static site can't safely check passwords by itself.
**DecapBridge** is the recommended one: free for 10 editors, and nobody needs a GitHub account.

1. Create a fine-grained GitHub token: GitHub → Settings → Developer settings → Personal access tokens →
   **Fine-grained tokens** → *Generate new token*. Limit it to the `roaring-gazette` repository with
   **Contents: Read and write**. Copy the token.
2. Sign up at [decapbridge.com](https://decapbridge.com) and click **Create site**:
   - Repository: `henrybash/roaring-gazette`, token: the one from step 1
   - Decap CMS login URL: `https://henrybash.github.io/roaring-gazette/admin/index.html`
     (change it to `https://theroaringgazette.net/admin/index.html` after the domain moves)
   - Auth type: **Classic** (username/email + password on your own `/admin` page)
3. DecapBridge shows a `backend:` block. Paste it over the `backend:` block at the top of
   `public/admin/config.yml`, then commit and push.
4. Open `/admin/`, log in, and in DecapBridge use **Manage collaborators → Invite** to add editors by email.
   Each person gets an email, chooses their own password, and can reset it themselves. Remove someone there to
   cut off their access.

### Writing an article

*Articles → New Article*, then fill in the title, author, date, category, cover image, excerpt, and text.
New articles start as **Draft** (hidden from the site). Untick it to publish, or tick **Feature on homepage**
to put the story in the top-stories area.

### Articles vs. Archive

The editor has two lists. **Articles** holds the last 3 months and opens instantly; **Archive** holds everything
older and only loads when you click it (or use *Search all*). On the 1st of each month a GitHub Action moves
articles older than 3 months into the Archive (drafts are never moved). Nothing changes on the website: links
and images stay the same. To archive right away: *Actions → Archive old articles → Run workflow*.

### Testing the editor on your computer

```bash
npx decap-server   # terminal 1: lets /admin save straight to your local files, no login
npm run dev        # terminal 2
```
Then open http://localhost:4321/admin/index.html.

## 4. Article hearts (optional)

Readers can give articles a heart once the small API in `worker/` is deployed to Cloudflare
(free, about 10 minutes). Follow [worker/README.md](worker/README.md). Until then the buttons stay hidden.

## 5. Re-running the Wix migration

All 382 Wix posts have already been converted into `src/content/articles/`. To re-import (for example if more
posts are added on Wix before the switch):

```bash
pip install requests beautifulsoup4
python scripts/scrape_wix.py               # adds new posts only; existing files are kept
python scripts/scrape_wix.py --force       # re-download and overwrite everything
python scripts/scrape_wix.py --only <slug> # a single post
python scripts/scrape_wix.py --limit 5     # quick test
```

The script reads the Wix sitemap, works out each post's category from the 16 Wix category pages, splits the
author out of titles like *"The Gum, by Alex O."*, converts the post body (headings, bold/italic, lists, quotes,
links, tables, embeds) to Markdown, and downloads images as resized WebP files. Posts that Wix didn't list in any
category are filed under **JWMS Life** and printed at the end so you can recategorize them in the editor.
