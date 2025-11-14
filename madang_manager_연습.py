import streamlit as st
import sqlite3
import pandas as pd
import time
from pathlib import Path

# === 1. SQLite DB 연결 함수 ===
BASE_DIR = Path(__file__).parent
DB_PATH = BASE_DIR / "madang.db"

@st.cache_resource
def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row  # dict처럼 사용 가능
    return conn

conn = get_conn()
cursor = conn.cursor()

def query(sql, params=None):
    if params is None:
        params = ()
    cursor.execute(sql, params)
    rows = cursor.fetchall()
    return [dict(r) for r in rows]

# === 2. Book 목록 불러오기 ===
books = [None]
result = query("SELECT bookid || ',' || bookname AS label FROM Book;")
for res in result:
    books.append(res["label"])

# === 3. Streamlit UI ===
tab1, tab2 = st.tabs(["고객조회", "거래 입력"])

name = ""
custid = 999
result_df = pd.DataFrame()
name = tab1.text_input("고객명")
select_book = ""

# 고객 조회
if len(name) > 0:
    sql = """
        SELECT c.custid, c.name, b.bookname, o.orderdate, o.saleprice
        FROM Customer c
        JOIN Orders o ON c.custid = o.custid
        JOIN Book b   ON o.bookid = b.bookid
        WHERE c.name = ?
    """
    rows = query(sql, (name,))
    if len(rows) == 0:
        tab1.write("조회 결과가 없습니다.")
    else:
        result_df = pd.DataFrame(rows)
        tab1.write(result_df)
        custid = result_df["custid"][0]

        tab2.write("고객번호: " + str(custid))
        tab2.write("고객명: " + name)

        select_book = tab2.selectbox("구매 서적:", books)

        if select_book is not None:
            bookid = select_book.split(",")[0]
            dt = time.strftime("%Y-%m-%d", time.localtime())

            # 신규 orderid 계산 (MAX+1)
            row = query("SELECT COALESCE(MAX(orderid), 0) AS max_id FROM Orders;")[0]
            orderid = row["max_id"] + 1

            price = tab2.text_input("금액", value="0")

            if tab2.button("거래 입력"):
                insert_sql = """
                    INSERT INTO Orders (orderid, custid, bookid, saleprice, orderdate)
                    VALUES (?, ?, ?, ?, ?);
                """
                cursor.execute(
                    insert_sql,
                    (orderid, custid, int(bookid), int(price), dt),
                )
                conn.commit()
                tab2.write("거래가 입력되었습니다.")
