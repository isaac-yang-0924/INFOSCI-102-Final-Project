# CNY Expense Analyzer

A Streamlit web app that turns WeChat Pay and Alipay transaction exports into a clear spending report, converted into your home currency using historical exchange rates.

## Overview

International students and travelers who pay in CNY often cannot tell how much they actually spend in their own currency. CNY Expense Analyzer reads the transaction record you export from WeChat Pay or Alipay, categorizes every payment, converts each one to your home currency at the rate of the day it was made, and summarizes the result by month, day, and category.

## Tech Stack

| Area | Tools |
|---|---|
| Language | Python 3 |
| UI | Streamlit |
| Data processing | pandas |
| Visualization | Altair |
| Exchange rates | Frankfurter API (`urllib`, no API key required) |

## Features

- **Two supported formats:** WeChat Pay (`.xlsx`) and Alipay (`.csv`) exports.
- **Automatic categorization:** Keyword-based rules sort payments into Food, Transport, Life, Shopping, Entertainment, Transfer, and Other.
- **Historical exchange rates:** Converts CNY to any supported currency using daily rates from the [Frankfurter API](https://frankfurter.dev/v2). Choose either each payment's own-day rate or a single rate date for all payments.
- **Spending summaries:** Totals by month, by day, and by category, plus a per-day transaction detail view.
- **Interactive charts:** Built with Altair and Streamlit.
- **Export guides:** Step-by-step screenshots showing how to download your transaction record from each app.

## Note

- Transaction record files are processed locally and are not stored.