import pandas as pd, requests, io, os
os.makedirs("data",exist_ok=True)
for s in ["SOFR","IORB","RRPONTSYD","WRESBAL","WTREGEN","WALCL","RESBALNS","WDTGAL","SOFR99","DFEDTARU"]:
    try:
        r=requests.get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={s}",timeout=60)
        df=pd.read_csv(io.StringIO(r.text)); df.to_csv(f"data/{s}.csv",index=False)
        print(s,len(df),df.iloc[0,0],df.iloc[-1,0],df.iloc[-1,1])
    except Exception as e: print(s,"ERR",e)
u="https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance?fields=record_date,account_type,open_today_bal,close_today_bal&filter=record_date:gte:2021-06-01&page[size]=10000&format=json"
r=requests.get(u,timeout=60);j=r.json();print(j.get("meta",{}).get("total-count"));print(j["data"][:3])
