import requests
from bs4 import BeautifulSoup
from flask import Flask, jsonify
from flask_cors import CORS
from flask_caching import Cache
import logging
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from apscheduler.schedulers.background import BackgroundScheduler
import json
app = Flask(__name__)
CORS(app)

# Initialize cache
cache = Cache(app, config={'CACHE_TYPE': 'simple'})

# Initialize rate limiter
limiter = Limiter(app)

# Initialize logging
logging.basicConfig(filename='exchange_rates.log', level=logging.INFO)

def fetch_exchange_rates():
    """
    Fetch exchange rates from the website.
    """
    res = requests.get("https://meter.ge/records.json")
    data = res.json()["banks"]

    # Define bank name mapping
    bank_names = {
        "bb": "ბაზის ბანკი",
        "bog": "საქართველოს ბანკი",
        "lb": "ლიბერთი ბანკი",
        "tbc": "TBC ბანკი"
    }

    # Define currency codes
    currency_codes = ["CNY", "EUR", "GBP", "RUR", "USD"]

    exchange_rates_data = {}

    # Iterate through each bank
    for bank_code, currencies in data.items():
        bank_name = bank_names.get(bank_code)
        if bank_name:  # Check if bank code is in the mapping
            exchange_rates_data[bank_name] = {}

            # Iterate through each currency code
            for currency_code in currency_codes:
                # Check if the currency code is available for the current bank
                if currency_code in currencies:
                    # Extract relevant information
                    currency_info = currencies[currency_code]
                    currency_id = currency_info["id"]
                    date = currency_info["date"]
                    buy_rate = currency_info["buy"]
                    sell_rate = currency_info["sell"]

                    # Add currency info to exchange_rates_data under the current bank
                    exchange_rates_data[bank_name][currency_code] = {
                        "currency_id": currency_id,
                        "date": date,
                        "buying_rate": buy_rate,
                        "selling_rate": sell_rate
                    }

    return exchange_rates_data

def fetch_rico():
    url = "https://rico.ge"
    try:
        response = requests.get(url, verify=False)  # Disable SSL certificate verification
        response.raise_for_status()  # Raise an exception for 4xx or 5xx status codes
        
        soup = BeautifulSoup(response.text, 'html.parser')       
        # Find the table containing exchange rates
        table = soup.find('table', class_='table-borderless')
        if table:
            tbody = table.find('tbody')
            if tbody:
                bank_name = "RICO GROUP"
                rates = {}
                # Iterate over each row in the table body
                for row in tbody.find_all('tr'):
                    # Extract currency and exchange rate data from each row
                    columns = row.find_all('td')
                    if len(columns) == 3:
                        currency_code = columns[0].text.strip()
                        buy_rate = columns[1].text.strip()
                        sell_rate = columns[2].text.strip()
                        
                        rates[currency_code] = {
                            "currency_id": 1,
                            "date": None,
                            "buying_rate": buy_rate,
                            "selling_rate": sell_rate
                        }    
                return rates
                
    except requests.HTTPError as e:
        logging.error(f"Failed to retrieve the webpage: {e}")
    except requests.RequestException as e:
        logging.error(f"Request error: {e}")
    return {}


def fetch_crystal():
    try:
        response = requests.get("https://crystal.ge/api/wi/rate/v1/cryst?key=52ef35743f3c4f5027d82f051c258241", verify=False)
        response.raise_for_status()  # Raise an exception for 4xx or 5xx status codes
        
        data = response.json()

        success = data.get("success")
        exchange_rates_data = data.get("data", {})
        

        exchange_rates_data = json.loads(exchange_rates_data)["data"]  # Parse as JSON
        print(exchange_rates_data)
        if success and exchange_rates_data:
            currency_data = exchange_rates_data.get("CurrencyRate", [])
            rates = {}
            for currency in currency_data:
                currency_code = currency.get("ISO", "")
                buy_rate = currency.get("AMOUNT_BUY", "")
                sell_rate = currency.get("AMOUNT_SELL", "")
                rates[currency_code] = {
                    "currency_id": 1,
                    "date": None,
                    "buying_rate": buy_rate,
                    "selling_rate": sell_rate
                }
            return rates
        else:
            print("Failed to fetch exchange rates:", data.get("message", "Unknown error"))

    except requests.RequestException as e:
        print("Error fetching exchange rates:", e)



@app.route('/exchange-rates', methods=['GET'])
@limiter.limit("10 per hour", key_func=get_remote_address)  # Limit to 10 requests per hour per IP
def exchange_rates():
    """
    Endpoint to get exchange rates.
    """
    try:
        # Try to get exchange rates from cache
        rates = cache.get('exchange_rates_data')

        if not rates:  # If cache is empty or expired, fetch new rates
            rates = fetch_exchange_rates()
            rico_rates = fetch_rico()
            if rico_rates:
                rates["რიკო ჯგუფი"] = rico_rates
            crystall = fetch_crystal()  
            
            if crystall:
                rates["კრისტალი"] = crystall
                
            cache.set('exchange_rates_data', rates, timeout=3600)  # Cache for 1 hour

        return jsonify(rates)

    except Exception as e:
        logging.error('Error fetching exchange rates: %s', e)
        return jsonify({"error": "Failed to fetch exchange rates"}), 500

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=25565, debug=False)
