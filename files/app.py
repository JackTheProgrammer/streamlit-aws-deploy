import os
import psycopg2
import streamlit as st

st.title("Streamlit + PostgreSQL on AWS EC2")

db_host = os.getenv("DB_HOST")
db_name = os.getenv("DB_NAME", "appdb")
db_user = os.getenv("DB_USER", "appuser")
db_pass = os.getenv("DB_PASS", "SuperSecret123!")

try:
    conn = psycopg2.connect(
        host=db_host, database=db_name, user=db_user, password=db_pass
    )
    cur = conn.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS visits (id SERIAL PRIMARY KEY, note TEXT);")
    conn.commit()

    note = st.text_input("Add a note to PostgreSQL:")
    if st.button("Save") and note:
        cur.execute("INSERT INTO visits (note) VALUES (%s);", (note,))
        conn.commit()
        st.success("Saved to database!")

    cur.execute("SELECT id, note FROM visits ORDER BY id DESC LIMIT 10;")
    rows = cur.fetchall()
    st.subheader("Recent Entries")
    for row in rows:
        st.write(f"#{row[0]}: {row[1]}")

    cur.close()
    conn.close()
except Exception as e:
    st.error(f"Database connection failed: {e}")

