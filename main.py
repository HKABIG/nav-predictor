import os 
from pathlib import Path
import requests
import json
from constants import HOLDINGS_URL
from send_mail import send_mail

msg = ""

def load_json_file(file_name):
    try:
        with open(file_name, 'r') as file:
            return json.load(file)
    except Exception as e:
        print(f"Error loading JSON file '{file_name}': {e}")
        return None

def fetch_api_data(url):
    # Placeholder for API data fetching logic
    print(f"Fetching data from API: {url}")
    try: 
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/109.0.0.0 Safari/537.36"
        }
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        print(f"Error fetching API data from '{url}': {e}")
        return None

def initialize_mappings(static_map):
    global company_to_symbol 
    global symbol_to_company
    company_to_symbol = {}
    symbol_to_company = {}

    for symbol, company in static_map.items():
        # Ensure both symbol and company are strings
        if isinstance(symbol, str) and isinstance(company, str):
            company_to_symbol[company] = symbol
            symbol_to_company[symbol] = company
        else:
            print(f"Skipping invalid mapping: {symbol} -> {company}")

    print(f"Initialized mappings for {len(company_to_symbol)} companies")
    return company_to_symbol, symbol_to_company

def write_to_file(filename, data):
    """Write data to JSON file with error handling."""
    try:
        with open(filename, 'w') as file: 
            json.dump(data, file, indent=4)
        print(f"Data written to {filename} successfully.")
    except IOError as e:
        print(f"Error writing to file {filename}: {e}")
    
def start_analysis(static_map):
    prices_data = fetch_api_data(HOLDINGS_URL)
    company_to_symbol, symbol_to_company = initialize_mappings(static_map)
    holdings_data = fetch_api_data(static_map["url"])
    price_changes = compare_stock_prices(prices_data, holdings_data)
    print("\nCalculating estimated NAV change...")
    previous_nav = (holdings_data.get("nav") or 
                   holdings_data.get("current_nav") or 
                   holdings_data.get("latest_nav") or
                   holdings_data.get("navValue"))
    
    if previous_nav:
        try:
            previous_nav = float(previous_nav)
            estimated_nav = calculate_estimated_nav_fall(prices_data, holdings_data, previous_nav)
            if estimated_nav:
                print(f"NAV calculation completed successfully")
            else:
                print("NAV calculation failed")
        except (ValueError, TypeError):
            print(f"Invalid NAV value: {previous_nav}")
    else:
        print("No previous NAV found in holdings data")
        print("Available keys in holdings data:", list(holdings_data.keys()))
    
    print("\n=== ANALYSIS COMPLETE ===")

def compare_stock_prices(prices_data, holdings_data):
    price_changes = []
    
    # Get stock data
    stocks = prices_data.get("total", {}).get("data", [])
    if not stocks:
        print("No stock data found in prices_data")
        return price_changes
    
    # Get holdings data
    holdings = holdings_data.get("holdings", [])
    if not holdings:
        # Try alternative keys
        for key in ['data', 'stocks', 'portfolio']:
            if holdings_data.get(key):
                holdings = holdings_data[key]
                break
    
    if not holdings:
        print("No holdings data found")
        return price_changes
    
    # Create a set of symbols from holdings
    holdings_symbols = set()
    holdings_companies = []
    
    for holding in holdings:
        company_name = (holding.get("company_name") or 
                       holding.get("name") or 
                       holding.get("companyName") or 
                       holding.get("stock_name"))
        
        if company_name:
            holdings_companies.append(company_name)
            symbol = company_to_symbol.get(company_name)
            if symbol:
                holdings_symbols.add(symbol)
    
    print(f"Holdings companies found: {len(holdings_companies)}")
    print(f"Holdings symbols mapped: {len(holdings_symbols)}")
    print(f"Holdings symbols: {holdings_symbols}")
    
    # Compare prices for matching stocks
    matches_found = 0
    for stock in stocks:
        symbol = stock.get("symbol")
        if symbol not in holdings_symbols:
            continue
            
        matches_found += 1
        today_price = stock.get("lastPrice")
        yesterday_price = stock.get("previousClose")
        
        if today_price and yesterday_price:
            change = ((today_price - yesterday_price) / yesterday_price) * 100
            price_changes.append({
                "symbol": symbol,
                "company_name": symbol_to_company.get(symbol, "Unknown"),
                "today_price": today_price,
                "yesterday_price": yesterday_price,
                "price_change": today_price - yesterday_price,
                "percentage_change": round(change, 2)
            })
            print(f"{symbol}: {yesterday_price} -> {today_price} ({change:.2f}%)")
    
    print(f"Price comparisons completed for {matches_found} stocks")
    
    # Write the price changes to a file
    write_to_file("price_changes.json", price_changes)
    print("Price changes for holdings written to price_changes.json")
    
    return price_changes

def calculate_estimated_nav_fall(prices_data, holdings_data, previous_nav):
    if not previous_nav:
        print("No previous NAV provided")
        return None
    
    stocks = prices_data.get("total", {}).get("data", [])
    holdings = holdings_data.get("holdings", [])
    
    if not holdings:
        # Try alternative keys
        for key in ['data', 'stocks', 'portfolio']:
            if holdings_data.get(key):
                holdings = holdings_data[key]
                break
    
    if not stocks or not holdings:
        print("Missing stock or holdings data for NAV calculation")
        return None
    
    # Create price changes mapping
    price_changes = {}
    for stock in stocks:
        symbol = stock.get("symbol")
        last_price = stock.get("lastPrice")
        prev_close = stock.get("previousClose")
        
        if last_price and prev_close and prev_close != 0:
            change_pct = ((last_price - prev_close) / prev_close) * 100
            price_changes[symbol] = change_pct
    
    print(f"Price changes calculated for {len(price_changes)} stocks")
    
    # Calculate weighted NAV impact
    total_nav_impact = 0
    total_weight_processed = 0
    processed_holdings = 0
    
    nav_calculation_details = []
    
    for holding in holdings:
        company_name = (holding.get("company_name") or 
                       holding.get("name") or 
                       holding.get("companyName") or 
                       holding.get("stock_name"))
        
        if not company_name:
            continue
            
        symbol = company_to_symbol.get(company_name)
        if not symbol:
            continue
            
        # Try different possible field names for weight/percentage
        weight = (holding.get("corpus_per") or 
                 holding.get("weightage") or 
                 holding.get("percentage") or 
                 holding.get("weight") or 
                 holding.get("allocation") or 0)
        
        if symbol in price_changes and weight > 0:
            weight_decimal = weight / 100
            price_change_pct = price_changes[symbol]
            price_change_decimal = price_change_pct / 100
            nav_impact = weight_decimal * price_change_decimal
            
            total_nav_impact += nav_impact
            total_weight_processed += weight_decimal
            processed_holdings += 1
            
            detail = {
                "symbol": symbol,
                "company_name": company_name,
                "weight_percent": round(weight, 2),
                "price_change_percent": round(price_change_pct, 2),
                "nav_impact": round(nav_impact, 6)
            }
            nav_calculation_details.append(detail)
            
            print(f"{symbol}: Weight={weight:.2f}%, Price Change={price_change_pct:.2f}%, NAV Impact={nav_impact:.6f}")
    
    estimated_nav = previous_nav * (1 + total_nav_impact)
    nav_change_percent = total_nav_impact * 100
    
    print(f"\n=== NAV CALCULATION SUMMARY ===")
    print(f"Holdings processed: {processed_holdings}")
    print(f"Total weight processed: {total_weight_processed:.2f} ({total_weight_processed*100:.2f}%)")
    print(f"Previous NAV: {previous_nav}")
    print(f"Total NAV Impact: {total_nav_impact:.6f} ({nav_change_percent:.4f}%)")
    print(f"Estimated NAV: {estimated_nav:.4f}")
    print(f"Estimated NAV Change: {estimated_nav - previous_nav:.4f}")
    
    # Save detailed calculation
    nav_calculation_summary = {
        "previous_nav": previous_nav,
        "estimated_nav": round(estimated_nav, 4),
        "nav_change": round(estimated_nav - previous_nav, 4),
        "nav_change_percent": round(nav_change_percent, 4),
        "total_weight_processed": round(total_weight_processed * 100, 2),
        "holdings_processed": processed_holdings,
        "calculation_details": nav_calculation_details
    }
    
    write_to_file("nav_calculation.json", nav_calculation_summary)
    print("NAV calculation details written to nav_calculation.json")
    send_mail(message=f"Estimated NAV: {estimated_nav:.4f}\nNAV Change: {nav_change_percent:.4f}%")
    return estimated_nav

def main():
    folder_path = Path("./funds")
    if not folder_path.exists():
        print(f"Folder '{folder_path}' does not exist.")
        return
    prices_data = {}
    for file in folder_path.iterdir():
        if file.is_file():
            static_map = load_json_file(folder_path / file.name)
            start_analysis(static_map)
        else:
            print(f"Skipping non-file item: {file.name}")

if __name__ == "__main__":
    main()