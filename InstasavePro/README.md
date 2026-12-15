# InstasavePro

A FastAPI + Jinja2 website with one primary Instagram Video Downloader homepage, dedicated Reels, Photos, Stories, Carousels and Highlights guides/tools, expanded SEO editorial content, blog guides and trust/legal pages.

## Run on Windows
1. Install Python 3.10 or newer and ensure the Python launcher (`py`) is available.
2. Extract the ZIP file.
3. Double-click `run_windows.bat`, or open CMD in this folder and run:
   `python -m pip install -r requirements.txt`
   `python -m uvicorn app:app --host 127.0.0.1 --port 8000`
4. Visit http://127.0.0.1:8000

## Main page and dedicated pages
- `/` — the single primary Instagram Video Downloader homepage.
- `/instagram-video-downloader` — permanent redirect to `/` to prevent a duplicate video-downloader landing page.
- `/instagram-reels-downloader`
- `/instagram-photo-downloader`
- `/instagram-story-downloader`
- `/instagram-highlights-downloader`
- `/blog` and individual article pages
- `/about`, `/contact`, `/privacy-policy`, `/terms-of-service`, `/disclaimer`, `/dmca`

## Configuration
Copy `.env.example` to `.env` and configure `SITE_URL`, `SUPPORT_EMAIL`, `ADSENSE_PUBLISHER_ID`, and `IGRAM_API_KEY`. Add your private IGramAPI key to `IGRAM_API_KEY` (never paste it into browser JavaScript or commit `.env`). When a key is configured, public posts, Reels, photos and carousels use IGramAPI. Without a key, the app continues using the existing yt-dlp extractor.

## Downloader limitations
The downloader can use IGramAPI for public posts, Reels, photos and carousels. It first requests media metadata (`GET /v1/media`), then asks IGramAPI to prepare each file (`POST /v1/downloads`) and securely retrieves the returned temporary download URL. Carousel items are packaged into a ZIP. The existing yt-dlp path remains as a fallback when no IGramAPI key is configured, and is still used for Story links because IGramAPI lists Stories and Highlights as paid-plan APIs. IGramAPI free plan currently advertises 100 credits/month; media lookup costs 1 credit, image preparation 1 credit and video preparation 2 credits. Actual successful downloads still need live testing with your own authorized public links. The app does not request Instagram passwords, access private accounts, or bypass access controls.

## Stock previews
Editorial preview images use Unsplash image CDN URLs and are illustrative stock photography, not Instagram content. They require internet access in the visitor's browser.

## SEO content structure
The homepage includes a detailed guide, download workflow, supported-link guidance, quality and mobile notes, privacy/copyright information, troubleshooting and FAQs. Each dedicated format page has its own explanatory sections, steps, FAQs and related-tool links. Blog articles include additional practical guidance and internal links. Content is written to explain real limitations; no guaranteed download access, private-account access, or specific media quality is promised.


## InstasavePro rebrand
The header/footer wordmark, SVG logo, browser favicon, page title, application name, and brand references have been updated to InstasavePro. The original `.env` file is intentionally not included in this ZIP to protect the private IGramAPI key. Create `.env` from `.env.example` and enter your own `IGRAM_API_KEY` and final `SITE_URL` before deployment.

## Language selector
The header includes English, Urdu, Arabic, Spanish, and French interface options. The selected language is saved in the visitor's browser. Core navigation, downloader controls, and guide headings are translated; long-form SEO articles and all dedicated-page editorial copy remain in English. Urdu and Arabic switch the page direction to right-to-left.


## Full SEO article library
Three complete responsive HTML articles (room for up to five, see `MAX_ARTICLES` in `app.py`) are stored in `content/articles/` and are served through the existing blog routes. They are listed on `/blog` and each uses `/blog/<slug>`:

- `/blog/instagram-carousel-posts-online-free` — How to Download Instagram Carousel Posts Online Free (`content/articles/instagram-carousel-posts-online-free.html`)
- `/blog/instagram-growth-2026-guide` — How to Instagram Growth in 2026: Proven Tips and Strategies to Grow Organically (`content/articles/instagram-growth-2026-guide.html`)
- `/blog/instagram-highlights-without-login` — How to Download Instagram Highlights Without Login or Sign Up (`content/articles/instagram-highlights-without-login.html`)

The original article wording, headings, lists and SEO metadata are retained. Each page includes site navigation, internal links to the main tools, and canonical/social metadata.
