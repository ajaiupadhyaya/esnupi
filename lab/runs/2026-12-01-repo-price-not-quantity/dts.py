import pandas as pd
d=pd.read_csv("data/dts_tga.csv"); print(len(d)); print(d.groupby("account_type").record_date.agg(["min","max","count"]))