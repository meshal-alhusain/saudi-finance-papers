# Saudi finance papers

Two working papers with the code and data behind every number. They are not peer reviewed.

| Paper | Main result |
| --- | --- |
| [Saudi card spending follows two calendars](hijri-pos/hijri-seasons-saudi-pos.pdf) | Weekly card spending is 35% higher in the last ten days of Ramadan. Hijri dates cut the four-week forecast error from 7.0% to 4.9%. |
| [What a flat rate costs](flat-rate/flat-rate-cost-saudi-arabia.pdf) | A 3% flat rate over 60 months costs 5.79% a year on the Saudi Central Bank's APR formula. |

## Run it

```bash
pip install -r requirements.txt
python flat-rate/flat_rate.py
cd hijri-pos && python analysis.py && python -m pytest -q
```

`build.py` makes the PDFs and also needs Node.js with Playwright.

## Data

The files in `hijri-pos/raw` come from the [KAPSARC Data Portal](https://datasource.kapsarc.org), which republishes weekly point-of-sale reports by the Saudi Central Bank. KAPSARC lists them as public domain.

## Disclosure

An AI assistant helped with coding, literature search and drafting. The papers are educational and are not financial advice.
