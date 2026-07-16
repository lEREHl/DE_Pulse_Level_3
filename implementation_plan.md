# Switch Scraper from Naukri to Adzuna

The goal is to modify the existing web scraping pipeline to target Adzuna instead of Naukri. We will refactor the codebase to reflect this change, update the configuration, and restructure the parser.

## User Review Required

> [!WARNING]
> Because Adzuna frequently employs robust rate-limiting and anti-bot measures (like Cloudflare), scraping it directly with `requests` may be blocked (e.g., returning HTTP 429 Too Many Requests or CAPTCHAs). 
> 
> The parser will be rewritten using the most common selectors assumed for Adzuna job cards, but **you may need to fine-tune `parser.py` locally if Adzuna's DOM structure changes.** Also, depending on which Adzuna region you're targeting, you might want to switch the base URL from `.com` to `.co.uk` or `.in`. Please let me know if you are using a specific region or if you'd like to integrate an Adzuna API key instead of HTML scraping!

## Proposed Changes

### Configuration
Update the `config.py` settings to reflect Adzuna's URL structure.

#### [MODIFY] [config.py](file:///c:/Users/hp/OneDrive/Desktop/de/proj1/config.py)
- Change `BASE_URL` to `https://www.adzuna.com/search`.
- Update URL parameter strategies (e.g., Adzuna uses `q=` for queries).

---

### Pipeline Orchestration & Utils
Update orchestration to invoke the new Adzuna scraping logic. 

#### [MODIFY] [main.py](file:///c:/Users/hp/OneDrive/Desktop/de/proj1/main.py)
- Replace imports targeting `naukri_scraper` to target `adzuna_scraper`.
- Update logging prefixes.

#### [MODIFY] [io_utils.py](file:///c:/Users/hp/OneDrive/Desktop/de/proj1/utils/io_utils.py)
- Replace prefix defaults in file naming (e.g., `naukri_jobs` to `adzuna_jobs`).

---

### Scrapers Module
Remove obsolete Naukri files and implement Adzuna extraction logic.

#### [NEW] [adzuna_scraper.py](file:///c:/Users/hp/OneDrive/Desktop/de/proj1/scrapers/adzuna_scraper.py)
- Handle Adzuna URL pagination. Adzuna generally uses page parameters like `&p=2`.
- Send appropriate headers and retrieve HTML data.

#### [DELETE] [naukri_scraper.py](file:///c:/Users/hp/OneDrive/Desktop/de/proj1/scrapers/naukri_scraper.py)
- The Naukri-specific scraper will be removed.

#### [MODIFY] [parser.py](file:///c:/Users/hp/OneDrive/Desktop/de/proj1/scrapers/parser.py)
- Refactor DOM parsing to look for typical Adzuna elements (`article` or `div` wrappers featuring Adzuna-specific class names, usually identifiable by `data-aid="job-card"` or `ui-job-card` etc).

## Open Questions

1. **Anti-bot measures**: Should we add `cloudscraper` or `undetected-chromedriver` later if you get heavily blocked by Adzuna, or stick to the simple `requests` + `BeautifulSoup` format for now?
2. **Adzuna Region**: I'll default to `adzuna.com` (US). Do you want a different TLD like `.in` or `.co.uk`?

## Verification Plan

### Automated Tests
- Perform a dry run using `python main.py` to verify all imports and configurations work flawlessly.
- Ensure `raw_data/` is correctly hydrated into `.json` or `.csv` files labeled with `adzuna`.

### Manual Verification
- Once executed, verify if `adzuna_jobs_*.json` is correctly saved.
- Manually inspect the results to ensure that Adzuna hasn't served a CAPTCHA.
