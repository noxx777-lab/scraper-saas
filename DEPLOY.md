# Deploy WebExtract (scraper-saas) to Production

## What you need (Ned — these are the blockers)

| Blocker | Signup URL | What we need |
|---------|-----------|--------------|
| **GitHub PAT** | https://github.com/settings/tokens/new | Classic token with `repo` scope. Set as `GH_TOKEN` env var. |
| **Vercel account** | https://vercel.com/signup | Free hobby tier. Import from GitHub or CLI. |
| **Stripe account** | https://dashboard.stripe.com/register | Live secret key. Set as `STRIPE_SECRET_KEY` env var. |
| **Gumroad account** | https://app.gumroad.com/signup | Free to list products — they take 10% cut. |

## Step 1: Push to GitHub

Once `GH_TOKEN` is set:

```bash
cd /opt/data/repos/scraper-saas
gh auth login --with-token <<< "$GH_TOKEN"
gh repo create scraper-saas --public --source=. --push
```

## Step 2: Deploy to Vercel (free tier)

Vercel auto-detects Python/Flask. It needs a `vercel.json` config file
(the CLI is at `/opt/hermes/.venv/bin/vercel` but may need `npx vercel` fallback).

### Create vercel.json

Already created below. The file tells Vercel this is a Python Flask app.

### Deploy commands

```bash
cd /opt/data/repos/scraper-saas

# Option A: Vercel CLI (if auth works)
vercel login                        # opens browser — follow prompts
vercel                              # first deploy, creates project
vercel --prod                       # production deploy

# Option B: Vercel Dashboard (no CLI needed)
# 1. Go to https://vercel.com/new
# 2. Import scraper-saas repo from GitHub
# 3. Vercel auto-detects Python. Click Deploy.
# 4. Set env var: STRIPE_SECRET_KEY = sk_live_...
```

### vercel.json config

```json
{
  "builds": [
    {
      "src": "app.py",
      "use": "@vercel/python"
    }
  ],
  "routes": [
    {
      "src": "/(.*)",
      "dest": "app.py"
    }
  ]
}
```

## Step 3: Stripe payment integration

The app already has `/api/create-checkout` wired up. It needs one thing:

```bash
vercel env add STRIPE_SECRET_KEY
# Paste: sk_live_xxxxxxxxxxxxxxxxxxxx
```

### Get your Stripe keys

1. Go to https://dashboard.stripe.com/apikeys
2. Copy **Secret key** (starts with `sk_live_`)
3. Set it as `STRIPE_SECRET_KEY` in Vercel (see above)
4. **Also set it locally** for testing:
   ```bash
   export STRIPE_SECRET_KEY=sk_live_...
   ```

### Create a Stripe product (optional — the code does it programmatically)

The checkout endpoint creates a €9/mo subscription on-the-fly.
Stripe handles the billing, invoices, and payment pages.

**Pricing page URL (Stripe-hosted):** Once deployed and STRIPE key is active,
visiting the site and clicking "Get Pro — €9/mo" will redirect to a
Stripe Checkout page.

## Step 4: List on Gumroad (free marketing channel)

Gumroad takes 10% per sale. No monthly fees.

### Steps

1. Sign up at https://app.gumroad.com/signup
2. Click **Products → New product**
3. Fill in:
   - **Name:** WebExtract Pro
   - **Description:** Extract structured data from any URL. Full text,
     links, images, OpenGraph metadata. JSON API + web dashboard.
   - **Price:** €9/month (subscription)
   - **Product type:** Digital product → subscription
   - **Call to action URL:** Your Vercel URL e.g. `https://scraper-saas.vercel.app`
   - **Thumbnail:** Screenshot of the dashboard
4. Click **Publish**
5. Share the Gumroad link on Twitter, Reddit, Indie Hackers

### Gumroad product description template

```
## Extract structured data from any URL in seconds

Paste a URL → get clean text, all links (with internal/external labels),
every image, headings hierarchy, and OpenGraph metadata. All via a clean
dark-themed web dashboard or REST API.

### Features
- 📄 Full text extraction from any webpage
- 🔗 Link discovery with internal/external classification
- 🖼️ Image catalog with alt text
- 🏷️ OpenGraph, meta description, canonical URL detection
- ⚡ JSON REST API for automation
- 🌙 Dark mode dashboard

### Pricing
€9/month — unlimited extractions, API access, batch processing.

### Use cases
- SEO audits
- Competitor research
- Content aggregation
- Lead generation
- Data journalism
```

## Step 5: Alternative deployment options

If Vercel doesn't work:

### Railway (https://railway.app)
```bash
railway login
railway init
railway up
```

### Fly.io (https://fly.io)
```bash
flyctl launch    # auto-detects Dockerfile
flyctl deploy
```

### Render (https://render.com)
- Go to https://dashboard.render.com
- New Web Service → connect GitHub repo
- Build command: `pip install -r requirements.txt`
- Start command: `python app.py`

## Step 6: Verify everything works

```bash
# Health check
curl https://YOUR_URL.vercel.app/api/health

# Test extraction
curl -X POST https://YOUR_URL.vercel.app/api/extract \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com"}'

# Test checkout (should return 503 with helpful message until Stripe key is set)
curl -X POST https://YOUR_URL.vercel.app/api/create-checkout
```

## Cost summary

| Service | Cost |
|---------|------|
| Vercel hosting | Free (hobby) |
| GitHub | Free |
| Stripe | 1.5% + €0.25 per transaction |
| Gumroad | 10% per sale |
| **Total fixed costs** | **€0/month** |

## What's already done

- ✅ Flask app with extraction engine (150 lines)
- ✅ BeautifulSoup + httpx fetching
- ✅ Dark-themed web UI with live results
- ✅ Stripe checkout endpoint (activates when key is set)
- ✅ 29 tests, all passing
- ✅ Dockerfile for container deployment
- ✅ docker-compose ready
