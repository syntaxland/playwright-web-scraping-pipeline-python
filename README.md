# Playwright Web Scraping Pipeline in Python (Pandas)

A simple Python web scraping pipeline built with **Playwright**, **Pandas**, and **python-dotenv**.

It supports:

- paginated pages
- "Load more" pages
- infinite scroll pages
- optional proxy config from `.env`
- resource blocking for faster scraping
- CSV and JSON export

## Features

- **Playwright browser automation**
- **Pagination scraping**
- **Load more scraping**
- **Infinite scroll scraping**
- **Proxy-ready setup**
- **Headless or visible browser mode**
- **CSV / JSON output**
- **Pandas DataFrame export**

---

## Project Structure

```bash
.
├── main.py
├── requirements.txt
├── .env
└── output/
````

---

## Setup

### 1. Create and activate virtual environment

#### Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
```

#### Windows

```bash
python -m venv .venv
.venv\Scripts\activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
playwright install
```

---

## Environment Variables

Create a `.env` file in the project root:

```env
PROXY_SERVER=http://proxy-host:port
PROXY_USER=your-username
PROXY_PASS=your-password
```

If you are not using a proxy, keep `use_proxy=False` in `main.py`.

---

## Run

```bash
python main.py
```

---

## Scraping Modes

In `main.py`, choose one scraping mode depending on the website structure.

### 1. Paginated pages

Use when URLs look like:

```bash
?page=1
?page=2
```

```python
scraper.scrape_paginated_products(
    url="https://sandbox.oxylabs.io/products",
    max_page=2
)
```

### 2. Load More pages

Use when the site has a **Load more** button:

```python
scraper.scrape_load_more_products("https://example.com/products")
```

### 3. Infinite scroll pages

Use when more items load while scrolling:

```python
scraper.scrape_infinite_scroll_products("https://example.com/products")
```

---

## Output

Scraped data is saved to:

```bash
output/products_output.csv
output/products_output.json
```

---

## Notes

* Update selectors like `.product-card`, `.product-card__title`, and `.product-card__price` to match the target website.
* Use `headless=False` while testing and debugging.
* Use `headless=True` for faster background execution.
* `use_blocker=True` blocks images, fonts, and media to improve speed.
* Proxy config is loaded from `.env`.

---

## Example Use Case

This project currently scrapes:

```bash
https://sandbox.oxylabs.io/products
```

and exports the scraped product data to CSV and JSON.

---

## Tech Stack

* Python
* Playwright
* Pandas
* python-dotenv

````

---

## `requirements.txt`

```txt
playwright
pandas
python-dotenv
````

---

## Next Upgrage

- retry logic
- rotating proxies
- async Playwright
- request fingerprint tuning
- queue-based distributed scraping
- Docker deployment
- PostgreSQL or S3 storage
- logging and monitoring

---
