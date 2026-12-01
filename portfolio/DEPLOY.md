# Abhishek Kumar Portfolio — Netlify + IndexPulse Setup

## 1. First Deploy (30 seconds)
1. Open https://app.netlify.com/drop
2. Drag and drop this `portfolio/` folder onto the page.
3. Netlify will give you a live URL, e.g. `https://abhishek-portfolio-123.netlify.app`.

## 2. Update Domain in Sitemap & Robots
Replace `YOUR-SITE.netlify.app` in `portfolio/sitemap.xml` and `portfolio/robots.txt` with your live Netlify domain.

## 3. Add Verification Files for IndexPulse & Search Console
1. In **IndexPulse** (`http://localhost:3001/sites`), add your Netlify domain (e.g. `abhishek-portfolio-123.netlify.app`).
2. Download the `<key>.txt` file and place it directly inside `portfolio/`.
3. In **Google Search Console** (`https://search.google.com/search-console/welcome`), add `https://abhishek-portfolio-123.netlify.app/` under **URL prefix** and place the downloaded `google....html` file directly inside `portfolio/`.
4. Re-deploy `portfolio/` in Netlify (**Deploys** tab → drag & drop `portfolio/`).
5. Verify in Google Search Console, add `abhishek@ferrous-purpose-410910.iam.gserviceaccount.com` as **Owner**, then click **Verify now** on both Google and IndexNow in IndexPulse.
