# The Roaring Gazette

The student newspaper of **Julius West Middle School** (Rockville, MD), published by the JWMS Newspaper Club at
[theroaringgazette.net](https://theroaringgazette.net).

Built with [Astro](https://astro.build) + [Tailwind CSS](https://tailwindcss.com), edited with
[Pages CMS](https://pagescms.org), and hosted for free on **GitHub Pages**.

| Path | What it is |
| --- | --- |
| `src/content/articles/*.md` | One Markdown file per article (frontmatter + body) |
| `public/images/articles/<slug>/` | Images for each article |
| `src/content.config.ts` | Article schema (`title`, `author`, `pubDate`, `category`, `coverImage`, `excerpt`, `draft`, `featured`) |
| `src/lib/categories.ts` | The 16 official categories |
| `src/lib/site.ts` | Site title, subtitle, contact email, social links, navigation |
| `.pages.yml` | Pages CMS editor configuration |
| `.github/workflows/deploy.yml` | Builds and deploys the site on every push to `main` |
| `scripts/scrape_wix.py` | One-time migration from the old Wix site |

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

## 3. Edit articles with Pages CMS

1. Go to [app.pagescms.org](https://app.pagescms.org) and sign in with GitHub.
2. Install the Pages CMS GitHub app on the `roaring-gazette` repository when prompted, then open it.
3. Under **Articles** you can create and edit stories with a rich-text editor, upload images, pick a category,
   mark an article as **featured** (homepage hero), and toggle **draft**.
4. Saving commits the change to GitHub, which automatically rebuilds and redeploys the site.

New articles start as **drafts**. Drafts are visible in `npm run dev` but are left out of the live site.
Untick *Draft* to publish.

To let other club members edit, add them as collaborators on the GitHub repository
(Settings → Collaborators). They can then sign in to Pages CMS with their own GitHub account.

## 4. Re-running the Wix migration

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
category are filed under **JWMS Life** and printed at the end so you can recategorize them in Pages CMS.
