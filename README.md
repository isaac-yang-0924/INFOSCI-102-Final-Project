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

## How to start

You need [Python 3](https://www.python.org/downloads/) and an internet connection (for Frankfurther API).

1. Open a terminal in the project folder (the one that contains `app.py`):

   ```bash
   cd INFOSCI-102-Final-Project
   ```

   If you downloaded the ZIP, the folder is named `INFOSCI-102-Final-Project-main`.

2. Install the required libraries:

   ```bash
   python -m pip install -U streamlit pandas altair matplotlib openpyxl
   ```

3. Start the app:

   ```bash
   python -m streamlit run app.py
   ```

4. Your browser opens at <http://localhost:8501>. Upload your WeChat Pay (`.xlsx`) or Alipay (`.csv`) record. The first page shows how to download it from each app.

* If you don't want to download your own transaction record, you can use `wechat_sample.xlsx`.

To stop the app, press `Ctrl + C` in the terminal.

## AI Usage

I used generative AI (Claude Code) substantially in this project.

**My part**

- Chose the problem and the target users, based on my own experience as an international student.
- Decided what the app should do and how it should look, and asked for changes after trying it.
- Switched the plan from a payment API to exported transaction files after finding that the APIs are only for merchant accounts.
- Chose Streamlit as the visualization framework after comparing with tkinter.
- Designed the overall structure of the code.
- Wrote the first draft of code by myself, assisted by Claude code once I face problems.

**Claude Code's part**

- Suggested Streamlit as the framework.
- Helped writing code from my requests, including the Streamlit screen, the Alipay loader, and the charts.
- Generated the fake data in `sample_data/`.
- Helped understanding the code in detail.

## Note

- Transaction record files are processed locally and are not stored.