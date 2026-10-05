import requests
from dotenv import load_dotenv
import os
import tkinter as tk
from datetime import datetime, timedelta
import pandas as pd
from tksheet import Sheet

root = tk.Tk()

canvas = tk.Canvas(root, width=1000, height=1000)
canvas.grid(row=0, column=0, sticky="nsew")

load_dotenv()
STOCK_NAME = "TSL"
COMPANY_NAME = "TESLA Inc"

TODAY = datetime.today().strftime('%Y-%m-%d')
print(TODAY)
YESTERDAY = (datetime.today() - timedelta(days=1)).strftime('%Y-%m-%d')
print(YESTERDAY)
DAY_BEFORE_YESTERDAY = (datetime.today() - timedelta(days=2)).strftime('%Y-%m-%d')
MONTH_AGO = (datetime.today() - timedelta(days=30)).strftime('%Y-%m-%d')
print(MONTH_AGO)

def convert_to_frame(data):
    if isinstance(data, dict) and "historical" in data:
        data_list = data["historical"]
    elif isinstance(data, list):
        data_list= data
    else:
        raise ValueError(
            f"Unsupported JSON format or API error. Received structure keys: {list(data.keys()) if isinstance(data, dict) else type(data)}"
        )
    df = pd.DataFrame(data_list)
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date").reset_index(drop=True)

    return df


def convert_to_sheet(data):
    df=convert_to_frame(data)

    sheet_data = df.values.tolist()
    sheet_headers = df.columns.tolist()

    sheet = Sheet(
        root,
        data=sheet_data,
        headers=sheet_headers,
        show_row_index=True
    )

    print("\n--- DataFrame Head ---")
    print(df.head())

    print(df)
    sheet.grid(row=0, column=0, sticky="nswe")
    sheet.enable_bindings()

    canvas.delete("all")
    canvas.create_text(10, 10, anchor="nw", text=df.to_string())

    return df


def get_news_data(company_name):
     url="https://newsapi.org/v2/everything"
     news_params = {
         "apiKey": os.getenv("API_KEY_NEWS"),
         "qInTitle": COMPANY_NAME,
     }
     r=requests.get(url,params=news_params)
     article=r.json().get("articles",[])
     news = [f"{item['title']}, {item['url']}" for item in article[:3]]
     return "\n\n".join(news)

def compare_stock_data(data):
    df=convert_to_frame(data)
    yesterday_close=df['close'].iloc[-1]
    before_yesterday=df['close'].iloc[-2]
    difference = (((before_yesterday - yesterday_close)/before_yesterday)*100)

    message = (
        f"From {DAY_BEFORE_YESTERDAY} to {YESTERDAY}, "
        f"{COMPANY_NAME} stocks grew by 🔺 {difference:.2f}%"
        if difference >= 0
        else
        f"From {DAY_BEFORE_YESTERDAY} to {YESTERDAY}, "
        f"{COMPANY_NAME} stocks fell by 🔻 {abs(difference):.2f}%"
    )

    send_notification(message)
    if abs(difference) >= 0.1:
        message1 = (get_news_data(COMPANY_NAME))
        send_notification(message1)

def send_notification(message_text:str):
    tg_token = os.getenv("TG_BOT_TOKEN")
    tg_chat_id = os.getenv("CHAT_ID")

    if not tg_token or not tg_chat_id:
        print("Error: TG_TOKEN or TG_CHAT_ID is missing or incorrect.")


    url = f"https://api.telegram.org/bot{tg_token}/sendMessage"
    response = requests.post(url, json={"chat_id": tg_chat_id, "text": message_text})

    return response.json

def get_stock_data():
    api_key = os.getenv("API_KEY")
    if not api_key:
        print("Error: API_KEY is missing or incorrect.")

    parametrs = {
        "from": MONTH_AGO,
        "to": TODAY,

    }
    url="https://financialmodelingprep.com/stable/historical-price-eod/full?symbol=TSLA&apikey="+api_key
    r = requests.get(url,params=parametrs)

    print("Status Code:", r.status_code)
    print("Response Data:", r.json())
    print("Requested URL:", r.url)

    data = r.json()
    convert_to_sheet(data)
    compare_stock_data(data)






get_stock_data()
button = tk.Button(root, text="Load API", command=get_stock_data)
button.grid(row=1, column=0, sticky="ew")
canvas.grid(row=0, column=0, sticky="nsew")
root.mainloop()
