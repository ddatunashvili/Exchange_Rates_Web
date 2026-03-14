import requests
import json
try:
    response = requests.get("https://crystal.ge/api/wi/rate/v1/cryst?key=52ef35743f3c4f5027d82f051c258241")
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
        print(rates)
    else:
        print("Failed to fetch exchange rates:", data.get("message", "Unknown error"))

except requests.RequestException as e:
    print("Error fetching exchange rates:", e)
except ValueError as e:
    print("Error decoding JSON:", e)
