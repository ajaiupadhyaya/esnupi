import requests,pandas as pd
u="https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance?fields=record_date,account_type,open_today_bal,close_today_bal&filter=record_date:gte:2022-04-18,record_date:lte:2022-04-20&page[size]=100&format=json"
for r in requests.get(u).json()["data"]: print(r)