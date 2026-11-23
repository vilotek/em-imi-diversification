# EM IMI: Diversification Analysis

Is an emerging markets ETF really diversified, or is it exposed to just a few things: the dollar, chips and China?

**Tech Stack:** Python · PostgreSQL · Docker · SQL  · Pytest · Jupyter · ETL · Pipeline


<p align="center">
  <img src="outputs/country_weights.png" alt="Country weights of the iShares Core MSCI EM IMI index" width="700">
</p>

The iShares Core MSCI EM IMI ETF (EIMI.L) holds more than 3,000 companies in about 25 countries. On paper, that is as diversified as an equity fund gets.

Then I looked at the weights. Taiwan and South Korea are 48% of the fund. Three chip makers (TSMC, Samsung, SK hynix) are about a quarter of it. China, the country most people think of first when they hear "emerging markets", is only third, with 17.6%.

So I asked a simple question: **if I put this fund next to the S&P 500, what am I actually buying?** To find out, I built a data pipeline, a PostgreSQL database, and three analysis notebooks. I compared EIMI.L with the S&P 500 (CSPX.L) and with All-World (VWRA.L).

> **Important:** the numbers in this README and in the notebook text come from a run on 2026-11-21. The database keeps getting new data (prices, macro series, live holdings from yfinance), so when you rerun the pipeline and the notebooks, your numbers will be different. The overall picture stayed the same between my own runs, but exact figures and anything about the last 12 months did not. Treat them as a snapshot, not as fixed results.

---

## The Short Answer

From 2014 to 2026, EM IMI was concentrated, riskier than the S&P 500, and was not paid for it. It also did not clearly depend on any one of the dollar, chips or China.. What the data says:

*   **By weight, it is concentrated.** Taiwan and South Korea are 48%, three chip makers are about 25%.
*   **It is riskier.** Volatility is 19.4% against 15.8%. After the 2021 peak, it stayed underwater for 1,614 days (February 2021 to July 2025). The S&P 500 needed 654 to 714 days in the same episodes.
*   **It was not paid for the risk.** Since 2014, the return is 4.9% a year against 12.6% for the S&P 500.
*   **It diversifies less than expected.** Correlation with the S&P 500 is 0.73, and jumps to 0.83 when VIX is above 25 (0.67 when it is calm). The same holds in each of three sub-periods, and in the worst 10% of S&P weeks the 80/20 mix lost only about 0.1 percentage point less.
*   **The dollar matters** (correlation -0.57), but macro factors do not explain EM much more than they explain the S&P 500: 60% against 57% on weekly data.
*   **I could not separate the chip effect or the China effect.** A semiconductor ETF (SOXX) adds little beyond the S&P 500, and I had no China proxy.

### Key Metrics (May 2014 to present)

| Metric | EM IMI (EIMI.L) | S&P 500 (CSPX.L) |
| :--- | :--- | :--- |
| Return per year (CAGR) | 4.9% | 12.6% |
| Volatility | 19.4% | 15.8% |
| Max drawdown | -38.7% | -33.9% |
| Sharpe ratio | 0.34 | 0.83 |
| Calmar ratio | 0.13 | 0.37 |


---

## Analysis Overview

### 1. What is inside the fund (notebook 01)

Before any analysis, I spent time on data quality. Three ETFs, about 8,500 daily rows, and a few things that looked wrong. I found 3 missing days, 240 rows with zero volume (almost all in the first year or two of each listing), and one odd day (2025-10-24) where all three funds showed something strange at once. I believe that is a Yahoo Finance feed problem, not a market event. Everything I checked is in a short data quality log.

Then the returns. All three funds have fat tails (high kurtosis). The worst day of the S&P 500 fund (-9.8% on 12 March 2020) is about 10 standard deviations from an average day. EM IMI beat the S&P 500 in only 2 of 11 full calendar years (2017 and 2025).

### 2. When markets break (notebook 02)

I defined eight historical crises in SQL (COVID, Fed hikes, China tech crackdown and others) and measured loss, drawdown and time to recover for each fund.

The biggest gaps between EM and the S&P 500 show up in the three China-related windows. But look closer: during the China Tech & Education Crackdown window, EM did not fall. It gained 16.9%. The S&P 500 gained 46.2%. The gap of -29 points says more about the US market rally than about a crash in EM. In COVID, EM actually did slightly better (+1.9 points).

Recovery is where EM looks clearly worse. The overlapping crises of 2021 to 2023 merged into one continuous drawdown that lasted 1,614 days.

<p align="center">
  <img src="outputs/drawdown_history.png" alt="Drawdown history of EM IMI and the S&P 500" width="800">
</p>
<p align="center"><em>Drawdowns of EM IMI (red) and the S&P 500 (blue). EM falls deeper and stays under water for longer.</em></p>

### 3. What it moves with (notebook 03)

The beta to the S&P 500 is 0.90, so EM IMI is not a leveraged copy. But the rolling beta swings between 0.25 and about 2.0, and the correlation goes up when markets panic. This is the classic diversification trap: correlations spike exactly when you need them to stay low.

I regressed EM returns on the dollar index (DTWEXBGS), VIX and the US 10-year yield. They explain 60% of the weekly variance, against 57% for the S&P 500. Adding SOXX moves R-squared from 0.665 to 0.689, a very small effect.

<p align="center">
  <img src="outputs/macro_correlations.png" alt="Rolling correlation of EM IMI with the dollar, VIX and the US 10-year yield" width="800">
</p>
<p align="center"><em>Rolling 90-day correlation of EM IMI with the dollar index, VIX and the US 10-year yield.</em></p>

Last, a simple portfolio test: mix the S&P 500 with EM IMI in 90/10, 80/20 and 70/30 portfolios. Going to 70/30 cut the return from 12.6% to 10.4% a year, while volatility only dropped from 15.6% to 15.4%. I repeated the test in three sub-periods and in the worst 10% of S&P weeks. The return and the Sharpe ratio were lower in every period.

---

## What did not go the way I expected

*   **I assumed China would be the story.** By weight, it is third, and chip makers are bigger than Tencent and Alibaba combined.
*   **I expected EM to be much more macro-driven than the S&P 500.** On weekly data, it is only a few percentage points more.
*   **The invasion of Ukraine does not appear in the top 5 daily moves of any fund.** It was a slow drift, not a one-day crash. I cannot separate it from the Fed hikes that started at the same time.

<p align="center">
  <img src="outputs/ukraine_vs_covid_shape.png" alt="Cumulative return around the Ukraine invasion and around COVID" width="800">
</p>
<p align="center"><em>COVID was a sharp fall, the Ukraine invasion was a slow drift.</em></p>


---

## How it is built (ETL Pipeline)

```text
     [ DATA SOURCES ]                  [ ETL PIPELINE ]                      [ STORAGE ]           [ ANALYTICS ]

  yfinance (REST API)  ─┐
  FRED API (REST API)  ─┼─> Python Ingest Scripts ──> [Docker Container] ──> SQL Queries ──> Jupyter Notebooks
  iShares CSV (Manual) ─┘   (Retry, Upserts, Data Quality)   PostgreSQL 16        
```

- Incremental loads: each script fetches only data newer than what is already in the database.
- Upserts (`ON CONFLICT DO UPDATE`): every script is idempotent and safe to rerun.
- Retry decorator with exponential backoff for flaky external APIs.
- Database schema: 5 tables and 1 view (`v_returns_daily`) with log returns.
- SQL: window functions for drawdowns, rolling volatility and recovery time.
- Testing: 27 pytest tests that run without a database and without internet.

Country weights come from a manually downloaded iShares CSV, because the site blocks plain scraping scripts.

## Repository structure

```text
.
├── src/
│   ├── refresh_data.py            # daily prices (yfinance)
│   ├── ingest_macro.py            # USD index, VIX, US10Y (FRED)
│   ├── ingest_composition.py      # country weights from iShares CSV
│   ├── ingest_sector_weights.py   # sector weights (yfinance)
│   ├── db.py                      # database connection
│   └── utils.py                   # logging, retry decorator
├── sql/
│   ├── init/                      # schema and 8 market events
│   └── queries/                   # EDA, drawdowns, recovery, composition, macro
├── notebooks/
│   ├── 01_intro_and_eda.ipynb
│   ├── 02_risk_and_crises.ipynb
│   └── 03_relationships_and_macro.ipynb
├── outputs/                       # charts saved by the notebooks
├── tests/
├── data/raw/                      # iShares CSV goes here
├── pytest.ini
├── requirements.txt
├── docker-compose.yml
├── .env.example
├── LICENSE
└── README.md
```

## Getting started

Prerequisites: Docker with Docker Compose, Python 3.10+ and a free [FRED API key](https://fred.stlouisfed.org/docs/api/api_key.html).

1. Clone the repo and install the packages:
   ```bash
   git clone https://github.com/vilotek/em-imi-diversification.git
   cd em-imi-diversification
   pip install -r requirements.txt
   ```
2. Create a `.env` file in the project root (see `.env.example`):
   ```text
   POSTGRES_USER=em_user
   POSTGRES_PASSWORD=em_password
   POSTGRES_DB=em_db
   DB_PORT=5433
   FRED_API_KEY=your_key_here
   ```
3. Start the database. On the first start, the scripts in `sql/init/` create the tables and load the events:
   ```bash
   docker compose up -d
   ```
4. The fund's holdings CSV is already included in data/raw/. (If you want the latest data, you can download a fresh copy from the iShares website).
5. Load the data:
   ```bash
   python src/refresh_data.py
   python src/ingest_macro.py
   python src/ingest_sector_weights.py
   python src/ingest_composition.py data/raw/<your_file>.csv
   ```
6. Open the notebooks in order, from 01 to 03. Your numbers will not match the text exactly, because new data arrives every day.

## Tests

```bash
pip install pytest
pytest
```

The tests cover the retry logic, the CSV parser, the FRED parser (including a check that the API key never ends up in an error message), the price cleaning and the composition save. They use fake data and an in-memory SQLite database, so they do not touch your real one.

## Limitations

- The eight events are my own choice, with my own start and end dates. Some windows overlap (Evergrande, Ukraine and the Fed hikes), and the windows have very different lengths. The event results describe those windows, they are not a statistical test.
- The sample is 2014 to 2026, a period of very strong US stock performance. The conclusion "EM was not paid for its risk" may not hold in other periods.
- Part of the gap in the China-related windows comes from the S&P 500 rising a lot, not from EM falling.
- Time to recover is measured from the highest price before an event. If EM was already below an older peak, the number includes that older drawdown.
- R-squared in notebook 03 shows how well factors fit returns on the same days. It does not show a cause.
- The broad dollar index contains EM currencies, so part of the link between the dollar and EM may be mechanical.
- SOXX is a US-listed fund full of US companies, so it is a weak stand-in for TSMC and Samsung. I did not test a China proxy at all.
- ETF prices are LSE closes at 16:30 London time, which is a different moment than US or Asian closes. I checked the main results on weekly data to limit the effect.
- Holdings and SOXX are downloaded live from yfinance, so reruns can give slightly different numbers. The results in the text are from 2026-11-21.
- Country weights need a manual CSV download.

## Ideas for next steps

- Add a China proxy (an ETF or an index) and test it the same way as SOXX.
- Add the March 2026 EM sell-off to the events table.
- Test whether the difference between 0.67 and 0.83 correlation is statistically significant.
- Schedule the data refresh with Airflow.

## Data and disclaimer

Prices and sector weights come from Yahoo Finance through `yfinance`. Macro series come from FRED. Country weights come from an iShares holdings file. A snapshot of this file is included in data/raw/ for reproducibility purposes. This is a learning project, not investment advice.

## Author

**Kornel Kopek** 
<br>
[![LinkedIn](https://img.shields.io/badge/LinkedIn-0077B5?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/kornel-kopek-96a3a639a/)