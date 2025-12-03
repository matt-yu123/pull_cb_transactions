import requests, json, time, hmac, hashlib, base64
from urllib.parse import urlparse
import pandas as pd 
import traceback
from dotenv import load_dotenv
import os

# Load the .env variables
load_dotenv()

API_KEY = os.getenv("API_KEY")
PASSPHRASE = os.getenv("PASSPHRASE")
SECRET_KEY = os.getenv("SECRET_KEY")

# Handle the case where environment variables are not set
if not API_KEY or not PASSPHRASE or not SECRET_KEY:
    raise ValueError("API_KEY, PASSPHRASE, and SECRET_KEY must be set in the .env file")

custody_portfolio_id = "6400aa01-3fa0-4351-9e7a-098c58c2a788"

## Set the cursor for pagination 
next_cursor = None

## This captures the filtered blockchain results that we need, this gets converted to a df and a csv later 
all_results = []

## This captures the raw JSON results that we need, intended to allow for us to return all the raw data that we need 
raw_json_results = []

while True:
  uri = f"https://api.prime.coinbase.com/v1/portfolios/{custody_portfolio_id}/transactions"

  if next_cursor:
    uri = f"https://api.prime.coinbase.com/v1/portfolios/{custody_portfolio_id}/transactions?cursor={next_cursor}"

  url_path = urlparse(uri).path
  timestamp = str(int(time.time()))
  message = timestamp + 'GET' + url_path
  signature_b64 = base64.b64encode(hmac.digest(SECRET_KEY.encode(), message.encode(), hashlib.sha256))

  headers = {
  'X-CB-ACCESS-SIGNATURE': signature_b64,
  'X-CB-ACCESS-TIMESTAMP': timestamp,
  'X-CB-ACCESS-KEY': API_KEY,
  'X-CB-ACCESS-PASSPHRASE': PASSPHRASE,
  'Accept': 'application/json'
  }

  # Pass any params for tokens here. 
  params = {
    # "symbols": "BTC"
  }

  response = requests.get(uri, headers=headers, params=params)
  response_data = json.loads(response.text)
  data_page = response_data.get("transactions")
  

  try:
    if not data_page:
      print("skipping a null item found in transaction list")
    
    else: 
      for item in data_page:      
        transfer_from = item.get("transfer_from", {})
        transfer_to = item.get("transfer_to") or {}

        raw_json_results.append(item)
        print("currently trying to pull from API, getting entries, the id is ", item.get("id"))

        ## Record of all the data that gets pulled 
        record = {
          "id": item.get("id"),
          "wallet_id": item.get("wallet_id"),
          "portfolio_id": item.get("portfolio_id"),
          "created_at": item.get("created_at"),
          "completed_at": item.get("completed_at"),
          "transaction_id": item.get("transaction_id"),
          "amount": item.get("amount"),
          "symbol": item.get("symbol"),

          "transfer_from_type": transfer_from.get("type"),
          "transfer_from_value": transfer_from.get("value"),
          "transfer_from_address":transfer_from.get("address"),
          "transfer_from_account_identifier":transfer_from.get("account_identifier"),

          "transfer_to_type": transfer_to.get("type"),
          "transfer_to_value": transfer_to.get("value"),
          "transfer_to_address":transfer_to.get("address"),
          "transfer_to_account_identifier":transfer_to.get("account_identifier"),

          "network_fees": item.get("network_fees"),
          "fees": item.get("fees"),
          "fee_symbol": item.get("fee_symbol"),
          "blockchain_ids": item.get("blockchain_ids"),
          "network": item.get("network"),

          "idempotency_key": item.get("idemopotency_key")
        }
        all_results.append(record)

    ## Paginate through the rest of the data here
    paginate_data = response_data.get("pagination",{})
    has_next = paginate_data.get("has_next", False)

    if has_next:
      next_cursor = paginate_data.get("next_cursor")
    else:
      print("Has next is false, and there are no more data to paginate through")
      break

  
  except Exception as e:
    print(f"there are errors, the error is {e}")
    print("traceback error", traceback.print_exc())
    break

## The code in the section below will take a random sample of the data that is pulled and select 5000 units
df = pd.DataFrame(all_results)
df_sample = df.sample(n=min(5000, len(df)), replace=False)
df_sample.to_csv('transaction_pulled_5000_sample.csv',index=False)

print("your file successfully selected 5000 random items")