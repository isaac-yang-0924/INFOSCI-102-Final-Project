"""Streamlit screen. Run: streamlit run app.py"""
import calendar

import altair as alt
import pandas as pd
import streamlit as st
from expense import load_wechat_excel, load_alipay_csv, Categorizer, ExchangeRate, ExpenseAnalyzer

st.title("CNY Expense Analyzer")

@st.cache_data  # download the list once, not on every widget click
def get_currencies():
    info = ExchangeRate.currency_info()
    info.pop("CNY")  # CNY is the base, not a target
    return info


st.sidebar.header("Settings")
currencies = get_currencies()
codes = list(currencies)
currency = st.sidebar.selectbox(
    "Home currency", codes, index=codes.index("KRW"), format_func=lambda c: f"({c}) {currencies[c]['name']}"
)
symbol = currencies[currency]["symbol"] or currency  # a few currencies have no symbol: use the code
if symbol[-1].isalpha():  # letter symbols like "Rp" or "CHF" need a space before the number
    symbol += " "
rate_mode = st.sidebar.radio("Exchange rate date", ["Each payment's own day", "One date for all"])
fixed_date = st.sidebar.date_input("Rate date") if rate_mode == "One date for all" else None

def picture_guide(title, images, key):
    """A box with one picture and ◀ ▶ buttons. `key` keeps each guide's page number separate."""
    with st.expander(title, expanded=True):
        st.session_state.setdefault(key, 0)  # which picture is showing
        i = st.session_state[key]
        prev_col, image_col, next_col = st.columns([1, 13, 1], vertical_alignment="center")  # buttons centered next to the picture
        image_col.image(images[i])
        prev_col.button("◀", key=key + "_prev", disabled=i == 0, on_click=lambda: st.session_state.update({key: i - 1}))
        next_col.button("▶", key=key + "_next", disabled=i == len(images) - 1, on_click=lambda: st.session_state.update({key: i + 1}))


file = st.file_uploader("Upload your Transaction Record (.xlsx or .csv)")  # no type= : we show our own error below
if file is None:  # no bill yet: show the how-to guides, then stop here
    wechat_images = ["Wechat process/Wechat Guide 1.PNG", "Wechat process/Wechat Guide 2.PNG", "Wechat process/Wechat Guide 3.PNG"]
    picture_guide("How to download your Transaction Record from WeChat", wechat_images, "wechat_guide")
    alipay_images = ["Alipay process/Alipay Guide 1.PNG", "Alipay process/Alipay Guide 2.PNG"]
    picture_guide("How to download your Transaction Record from Alipay", alipay_images, "alipay_guide")
    st.stop()

name = file.name.lower()  # so .CSV and .XLSX also work
if not name.endswith((".csv", ".xlsx")):
    st.error("Only .csv (Alipay) and .xlsx (WeChat) files are supported.")
    st.stop()
df = load_alipay_csv(file) if name.endswith(".csv") else load_wechat_excel(file)
df = Categorizer().add_to(df)
try:
    df = ExchangeRate(currency, fixed_date).add_to(df)
except ValueError as e:  # no rate for this currency/date
    st.error(f"Could not get the {currency} exchange rate: {e}")
    st.stop()
an = ExpenseAnalyzer(df)

def total_box(label, amount, bg):
    """A rounded colored box with a small label and a big number."""
    return (
        f"<div style='background:{bg};color:white;border-radius:16px;padding:20px;text-align:center'>"
        f"<div style='font-size:14px'>{label}</div>"
        f"<div style='font-size:32px;font-weight:bold'>{amount}</div></div>"
    )


def pick_period(key):
    """From/To date boxes. Returns an analyzer for only those days, or None if the dates are reversed."""
    first_day, last_day = an.period()
    from_col, to_col = st.columns(2)
    from_date = from_col.date_input("From", first_day, min_value=first_day, max_value=last_day, key=key + "_from")
    to_date = to_col.date_input("To", last_day, min_value=first_day, max_value=last_day, key=key + "_to")
    if from_date > to_date:
        st.error("'From' must be on or before 'To'.")
        return None
    return ExpenseAnalyzer(df[df["time"].dt.date.between(from_date, to_date)])


st.subheader("Total Expense")
picked = pick_period("total")
if picked:
    left, right = st.columns(2)
    left.markdown(total_box("CNY", f"{picked.total_cny():,.0f}", "#d93025"), unsafe_allow_html=True)
    right.markdown(total_box(currency, f"{picked.total():,.0f}", "#1a73e8"), unsafe_allow_html=True)

st.subheader("Calendar")
by_day = an.by_day()  # one row per spending day: cny, home
months = sorted({(d.year, d.month) for d in by_day.index}, reverse=True)  # newest first
year, month = st.selectbox("Month", months, format_func=lambda m: f"{m[0]}-{m[1]:02d}")
month_days = [d for d in by_day.index if (d.year, d.month) == (year, month)]
if st.session_state.get("day") not in month_days:  # first run, or the month changed
    st.session_state.day = max(month_days)


def pick_day(d):
    st.session_state.day = d


for col, name in zip(st.columns(7), ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]):
    col.markdown(f"**{name}**")
for week in calendar.Calendar(firstweekday=6).monthdatescalendar(year, month):  # 6 = Sunday
    for col, d in zip(st.columns(7), week):
        if d.month != month:  # days of the previous/next month stay blank
            continue
        has_spending = d in month_days
        if has_spending:
            spent = by_day.loc[d]
            # two spaces + \n = line break inside a button label
            label = f"**{d.day}**  \n:red[¥{spent['cny']:,.0f}]  \n:blue[{symbol}{spent['home']:,.0f}]"
        else:  # same 3-line height as the other boxes, so the grid stays even
            label = f"{d.day}  \n   \n "
        col.button(
            label,
            key=str(d),
            disabled=not has_spending,  # nothing to show for this day
            on_click=pick_day,
            args=(d,),
            type="primary" if d == st.session_state.day else "secondary",
            width="stretch",
        )

st.markdown(f"**Payments on {st.session_state.day}**")
st.dataframe(an.day_detail(st.session_state.day).rename(columns={"cny":"CNY", "home": currency}), hide_index=True)

st.subheader("Daily spending")
spent_home = by_day["home"].rename(index=pd.Timestamp)  # by_day has cny and home columns; plot the home currency
every_day = pd.date_range(f"{year}-{month:02d}-01", periods=calendar.monthrange(year, month)[1])  # the month picked in the calendar
daily_df = spent_home.reindex(every_day, fill_value=0).rename_axis("date").reset_index()  # days with no spending = 0
st.altair_chart(
    alt.Chart(daily_df).mark_line(point=True).encode(
        x=alt.X("date:T", axis=alt.Axis(format="%-d", tickCount="day", labelAngle=0, labelOverlap=False, labelFontSize=10, title=None)),  # every day, day number only (1, 2, ... 30)
        y=alt.Y("home:Q", scale=alt.Scale(domainMin=0), title=currency),
    ),
    use_container_width=True,
)

st.subheader("Monthly Spending")
# One fixed color per category, shared by the monthly bars and the pie chart below.
CATEGORIES = list(Categorizer.RULES) + ["Other"]
COLORS = dict(zip(CATEGORIES, ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2"]))

month_df = an.by_month().rename(index=str).rename_axis("month").reset_index()
bars = alt.Chart(an.by_month_category()).mark_bar().encode(
    x=alt.X("month:N", axis=alt.Axis(labelAngle=0), title=None),  # horizontal labels
    y=alt.Y("home:Q", scale=alt.Scale(domainMin=0), title=currency),  # stacked: one colored piece per category
    color=alt.Color("category:N", scale=alt.Scale(domain=CATEGORIES, range=list(COLORS.values())), title="Category"),
)
month_df["label"] = [f"{symbol}{v:,.0f}" for v in month_df["home"]]  # e.g. ₩1,234,567
totals = alt.Chart(month_df).mark_text(dy=-8).encode(  # the monthly total just above each bar
    x="month:N", y="home:Q", text="label:N",
)
st.altair_chart(bars + totals, use_container_width=True)

st.subheader("Spending by Category")
picked = pick_period("category")
if picked:
    by_category = picked.by_category()
    if by_category.empty:
        st.info("No payments in this period.")
    else:
        pie = by_category.plot.pie(autopct="%1.0f%%", ylabel="", colors=[COLORS[c] for c in by_category.index])
        st.pyplot(pie.figure, clear_figure=True)  # clear: otherwise the next pie is drawn over this one
