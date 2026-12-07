"""WeChat Pay expense analyzer: logic layers (read -> categorize/convert -> analyze)."""
import io
import json
import urllib.request

import pandas as pd

KEEP_COLUMNS = ["交易时间", "交易类型", "交易对方", "商品", "金额(元)"]


# ---------- Layer 1: read & clean ----------
def load_wechat_excel(file):
    """Read a WeChat bill (path or uploaded file); return money actually spent."""
    raw = pd.read_excel(file, header=None)
    # The real table starts at the row whose first cell is 交易时间; rows above are a summary.
    header_row = raw.index[raw[0] == "交易时间"][0]
    df = raw.iloc[header_row + 1:].copy()
    df.columns = raw.iloc[header_row]
    df = df[df["收/支"] == "支出"]
    status = df["当前状态"]
    # Partial refund looks like 已退款(¥28.00); a full refund is 已全额退款 and does not match.
    refund = status.str.extract(r"已退款\D*([\d.]+)")[0].astype(float)
    # paid / transfer received / transfer sent / partly refunded
    spent = status.isin(["支付成功", "对方已收钱", "已转账"]) | refund.notna()
    df = df.loc[spent, KEEP_COLUMNS].copy()
    df.columns = ["time", "type", "merchant", "item", "cny"]
    df["time"] = pd.to_datetime(df["time"])
    df["cny"] = df["cny"].astype(float) - refund[spent].fillna(0)  # keep only what was not refunded
    return df.reset_index(drop=True)


def load_alipay_csv(file):
    """Read an Alipay bill (.csv, GBK encoded); return successful expenses in the same columns as WeChat."""
    lines = file.read().decode("gbk").splitlines() if hasattr(file, "read") else open(file, encoding="gbk").read().splitlines()
    # The real table starts at the line beginning with 交易时间; lines above are a summary.
    header_row = next(i for i, line in enumerate(lines) if line.startswith("交易时间"))
    df = pd.read_csv(io.StringIO("\n".join(lines[header_row:])), index_col=False)  # index_col=False: lines end with a comma
    df = df[(df["收/支"] == "支出") & (df["交易状态"] == "交易成功")]
    df = df[["交易时间", "交易分类", "交易对方", "商品说明", "金额"]].copy()
    df.columns = ["time", "type", "merchant", "item", "cny"]
    df["time"] = pd.to_datetime(df["time"])
    df["cny"] = df["cny"].astype(float)
    return df.reset_index(drop=True)


# ---------- Layer 2: categorize & exchange rate ----------
class Categorizer:
    """Pick a category by looking for keywords in merchant + item text."""

    RULES = {
        "Food": ["餐", "饭", "面", "食", "咖啡", "奶茶", "茶", "瑞幸", "肯德基", "麦当劳", "全家", "便利", "超市", "饿了么", "美团", "烧烤", "火锅", "炸鸡", "羊肉串", "糕点", "星巴克", "Coffee"],
        "Transport": ["打车", "滴滴", "高德", "地铁", "公交", "单车", "铁路", "12306", "航空", "出行", "通行宝"],
        "Life": ["杜克大学", "速涤"],  # DKU card top-ups, laundry
        "Shopping": ["淘宝", "天猫", "京东", "拼多多", "商城", "旗舰店"],
        "Entertainment": ["电影", "游戏", "KTV", "旅游", "门票", "视频", "音乐"],
        "Transfer": ["转账", "红包", "群收款", "二维码"],
    }

    TRANSFER_TYPES = ["转账", "群收款", "扫二维码付款"]  # money sent to a person

    def __init__(self, rules=None):
        self.rules = rules or self.RULES

    def classify(self, kind, merchant, item):
        if kind in self.TRANSFER_TYPES:  # check the type first: a person's name may contain a keyword
            return "Transfer"
        text = f"{merchant} {item}"
        for category, words in self.rules.items():
            if any(w in text for w in words):
                return category
        return "Other"

    def add_to(self, df):
        df = df.copy()
        df["category"] = [self.classify(t, m, i) for t, m, i in zip(df["type"], df["merchant"], df["item"])]
        return df


class ExchangeRate:
    """Convert CNY to the home currency using the rate of each payment's day (Frankfurter API)."""

    BASE = "https://api.frankfurter.dev/v2"

    def __init__(self, currency="KRW", fixed_date=None):
        self.currency = currency
        self.fixed_date = fixed_date  # None = each payment uses its own day's rate

    @classmethod
    def currency_info(cls):
        """Real-money currencies (crypto excluded), e.g. {'KRW': {'name': 'South Korean Won', 'symbol': '₩'}}."""
        with urllib.request.urlopen(cls.BASE + "/currencies", timeout=15) as r:
            return {c["iso_code"]: {"name": c["name"], "symbol": c["symbol"]} for c in json.load(r) if c["type"] == "currency"}

    def fetch(self, start, end):
        """Return a daily Series (date -> rate). Weekends reuse the previous business day."""
        # Start a week early so a bill that begins on a weekend still has a rate.
        start = pd.Timestamp(start) - pd.Timedelta(days=7)
        url = f"{self.BASE}/rates?base=CNY&quotes={self.currency}&from={start.date()}&to={pd.Timestamp(end).date()}"
        with urllib.request.urlopen(url, timeout=15) as r:
            rows = json.load(r)
        if not rows:
            raise ValueError("no rates returned")
        s = pd.Series({pd.Timestamp(x["date"]): x["rate"] for x in rows})
        return s.reindex(pd.date_range(s.index.min(), pd.Timestamp(end))).ffill()

    def add_to(self, df):
        df = df.copy()
        days = df["time"].dt.normalize()
        if self.fixed_date is None:
            df["rate"] = days.map(self.fetch(days.min(), days.max()))
        else:  # one rate for every payment: the rate on the chosen date
            df["rate"] = self.fetch(self.fixed_date, self.fixed_date).iloc[-1]
        df["home"] = df["cny"] * df["rate"]
        return df


# ---------- Layer 3: analysis ----------
class ExpenseAnalyzer:
    """All the totals the screen needs. Works on the 'home' currency column."""

    def __init__(self, df):
        self.df = df.copy()
        self.df["date"] = self.df["time"].dt.date

    def total(self):
        return self.df["home"].sum()

    def total_cny(self):
        return self.df["cny"].sum()

    def by_month(self):
        return self.df.groupby(self.df["time"].dt.to_period("M"))["home"].sum()

    def by_month_category(self):
        """One row per (month, category): used for the stacked monthly bars."""
        g = self.df.groupby([self.df["time"].dt.to_period("M").astype(str).rename("month"), "category"])["home"].sum()
        return g.reset_index()

    def period(self):
        return self.df["time"].min().date(), self.df["time"].max().date()

    def by_day(self):
        return self.df.groupby("date")[["cny", "home"]].sum()

    def by_category(self):
        return self.df.groupby("category")["home"].sum().sort_values(ascending=False)

    def day_detail(self, day):
        return self.df[self.df["date"] == day][["time", "merchant", "item", "category", "cny", "home"]]
