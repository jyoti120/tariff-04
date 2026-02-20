import streamlit as st
import yfinance as yf
import pandas as pd
import requests
from datetime import datetime
import sqlite3
import nltk
from nltk.sentiment.vader import SentimentIntensityAnalyzer

nltk.download('vader_lexicon')

# -------------------------------
# PAGE CONFIG
# -------------------------------
st.set_page_config(page_title="Tariff Impact on Indian Stocks", layout="wide")
st.title("📈 Tariff Impact Analysis: BSE Sensex & NIFTY 50 (Apr 2025–Feb 2026)")

# -------------------------------
# DATABASE
# -------------------------------
conn = sqlite3.connect("tariff_impacts.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS news (
    title TEXT,
    published_date TEXT,
    sentiment REAL
)
""")
conn.commit()

# -------------------------------
# DATE RANGE
# -------------------------------
start_dt = datetime(2025, 4, 1)
end_dt = datetime(2026, 2, 28)

# -------------------------------
# FETCH HISTORICAL PRICES
# -------------------------------

st.header("📊 Historical Price Data")

def get_history(symbol):
    df = yf.download(symbol, start=start_dt, end=end_dt)
    df.reset_index(inplace=True)
    return df

# BSE Sensex symbol in Yahoo Finance
sensex_symbol = "^BSESN"  
nifty_symbol = "^NSEI"    

sensex_df = get_history(sensex_symbol)
nifty_df = get_history(nifty_symbol)

st.subheader("BSE Sensex Prices")
st.line_chart(sensex_df.set_index('Date')['Close'])

st.subheader("NIFTY 50 Prices")
st.line_chart(nifty_df.set_index('Date')['Close'])

# -------------------------------
# FETCH & ANALYZE NEWS
# -------------------------------

st.header("📰 Tariff War News & Sentiment")

# Example news API or search – simple demonstration
news_sources = [
    "https://timesofindia.indiatimes.com/rssfeedstopstories.cms",
]

sid = SentimentIntensityAnalyzer()

all_news = []

for url in news_sources:
    response = requests.get(url)
    if response.status_code != 200:
        continue

    # Simple parse for <item> entries
    from xml.etree import ElementTree as ET
    root = ET.fromstring(response.content)

    for item in root.findall('.//item'):
        title = item.find('title').text or ""
        pub_date = item.find('pubDate').text or ""
        try:
            parsed_dt = datetime.strptime(pub_date[:25], "%a, %d %b %Y %H:%M:%S")
        except:
            continue

        if start_dt <= parsed_dt <= end_dt:
            sentiment = sid.polarity_scores(title)['compound']
            all_news.append((title, parsed_dt, sentiment))
            cursor.execute("INSERT INTO news VALUES (?,?,?)", (title, str(parsed_dt), sentiment))

conn.commit()

news_df = pd.DataFrame(all_news, columns=["Title", "Date", "Sentiment"])

if not news_df.empty:
    st.dataframe(news_df)
    st.area_chart(news_df.set_index("Date")["Sentiment"])
else:
    st.write("No tariff news found in range — check source URLs.")

# -------------------------------
# SHOW STORED NEWS
# -------------------------------

st.header("📂 Stored News (SQLite)")

stored_news = pd.read_sql("SELECT * FROM news", conn)
stored_news["published_date"] = pd.to_datetime(stored_news["published_date"])
st.dataframe(stored_news)
