import psycopg2
import pandas as pd

conn = psycopg2.connect(
    dbname="panorgan",
    user="mathew",
    password="mathew"
)

df = pd.read_csv("./csvfiles/2022_Brbic_NatureMethods_reformat.csv")
cur = conn.cursor()

cur.execute("CREATE TABLE _2022_Brbic_NatureMethods (id serial PRIMARY KEY, x integer, y integer, region_imaged varchar, cell_type varchar);")

for _, row in df.head(100).iterrows():
    placeholders = ", ".join(["%s"] * len(row))
    insert_query = f"INSERT INTO _2022_Brbic_NatureMethods (x,y,region_imaged,cell_type) VALUES ({placeholders})"
    cur.execute(insert_query, tuple(row))

cur.execute(f"SELECT * FROM _2022_Brbic_NatureMethods LIMIT 5;")
print(cur.fetchall())

conn.commit()

cur.close()
conn.close()