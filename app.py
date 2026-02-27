import requests
import os
import json
from datetime import datetime
from fuzzywuzzy import fuzz
from fuzzywuzzy import process
import re

PRICE_API_URL = "https://www.nseindia.com/api/live-analysis-stocksTraded" 
# HOLDINGS_API_URL = "https://groww.in/v1/api/data/mf/web/v4/scheme/search/motilal-oswal-most-focused-midcap-30-fund-direct-growth"
HOLDINGS_API_URL = "https://groww.in/v1/api/data/mf/web/v4/scheme/search/motilal-oswal-small-cap-fund-direct-growth"

# Static mapping dictionary for symbols to company names
STATIC_SYMBOL_TO_COMPANY_MAP = {
    "AGARWALEYE": "Dr. Agarwal's Health Care Ltd.",
    "KARURVYSYA": "Karur Vysya Bank Ltd.",
    "CCL": "CCL Products (India) Ltd.",
    "CAMPUS": "Campus Activewear Ltd.",
    "V2RETAIL": "V2 Retail Ltd.",
    "MCX": "Multi Commodity Exchange Of India Ltd.",
    "RUBICON": "Rubicon Research Ltd.",
    "WABAG": "VA Tech Wabag Ltd.",
    "PRICOL": "Pricol Ltd.",
    "SHAILY": "Shaily Engineering Plastics Ltd.",
    "VIJAYA": "Vijaya Diagnostic Centre Ltd.",
    "ASAHIINDIA": "Asahi India Glass Ltd.",
    "VMART": "V-Mart Retail Ltd.",
    "ECLERX": "eClerx Services Ltd.",
    "FIVESTAR": "Five-Star Business Finance Ltd.",
    "JMFINANCIL": "JM Financial Ltd.",
    "APARINDS": "Apar Industries Ltd.",
    "SKYGOLD": "Sky Gold And Diamonds Ltd.",
    "BDL": "Bharat Dynamics Ltd.",
    "RAINBOW": "Rainbow Children's Medicare Ltd.",
    "STYRENIX": "Styrenix Performance Materials Ltd.",
    "KEI": "Kei Industries Ltd.",
    "ADITYAVISION": "Aditya Vision Ltd.",
    "VARROC": "Varroc Engineering Ltd.",
    "GABRIEL": "Gabriel India Ltd.",
    "AEGISCHEM": "Aegis Vopak Terminals Ltd.",
    "CUB": "City Union Bank Ltd.",
    "TIRUMALCHM": "Thirumalai Chemicals Ltd.",
    "CHALET": "Chalet Hotels Ltd.",
    "GEVTD": "GE Vernova T&D India Ltd",
    "CHOLAHLDNG": "Cholamandalam Financial Holdings Ltd.",
    "PGEL": "PG Electroplast Ltd.",
    "SONATSOFTW": "Sonata Software Ltd.",
    "CDSL": "Central Depository Services (India) Ltd.",
    "GOKEX": "Gokaldas Exports Ltd.",
    "CHOLAFIN": "Cholamandalam Investment and Finance Company Ltd.",
    "DEEPAKFERT": "Deepak Fertilisers And Petrochemicals Corporation Ltd.",
    "DCBBANK": "DCB Bank Ltd.",
    "KEC": "KEC International Ltd.",
    "BSOFT": "Birlasoft Ltd.",
    "TRITURBINE": "Triveni Turbine Ltd.",
    "SYRMA": "Syrma SGS Technology Ltd.",
    "PREMIER": "Premier Energies Ltd.",
    "WEWORK":"WeWork India Management Ltd.",
    "TRIL": "Transformers And Rectifiers India Ltd.",
    "PNGJEWELLER": "P N Gadgil Jewellers Ltd.",
    "SAGILITY": "Sagility Ltd.",
    "ROSSARI": "Rossari Biotech Ltd.",
    "JAINREC": "Jain Resource Recycling Ltd.",
    "MTARTECH": "MTAR Technologies Ltd.",
    "CPPLUS": "Aditya Infotech Ltd.",
    "ABREAL": "Aditya Birla Real Estate Ltd."
}

# STATIC_SYMBOL_TO_COMPANY_MAP = {
#     "PERSISTENT": "Persistent Systems Ltd.",
#     "COFORGE": "Coforge Ltd.",
#     "PAYTM": "One97 Communications Ltd. (Paytm)",
#     "KALYANKJIL": "Kalyan Jewellers India Ltd.",
#     "DIXON": "Dixon Technologies (India) Ltd.",
#     "ZOMATO": "Eternal Ltd. (formerly Zomato Ltd.)",
#     "BHARTIARTL": "Bharti Airtel Ltd.",
#     "KEI": "KEI Industries Ltd.",
#     "ABCAPITAL": "Aditya Birla Capital Ltd.",
#     "BHARTIHEXA": "Bharti Hexacom Ltd.",
#     "POLYCAB": "Polycab India Ltd.",
#     "L&TFH": "L&T Finance Ltd.",
#     "TUBEINVEST": "Tube Investments of India Ltd.",
#     "PRESTIGE": "Prestige Estates Projects Ltd.",
#     "BSE": "BSE Ltd.",
#     "KAYNES": "Kaynes Technology India Ltd.",
#     "POLICYBZR": "PB Fintech Ltd. (PolicyBazaar)",
#     "ADANIENSOL": "Adani Energy Solutions Ltd.",
#     "RELIANCE": "Reliance Industries Ltd.",
#     "JSL": "Jindal Stainless Ltd."
# }


# Global mappings
company_to_symbol = {}
symbol_to_company = {}

def initialize_mappings():
    """Initialize both company-to-symbol and symbol-to-company mappings."""
    global company_to_symbol, symbol_to_company
    
    for symbol, company in STATIC_SYMBOL_TO_COMPANY_MAP.items():
        company_to_symbol[company] = symbol
        symbol_to_company[symbol] = company
    
    print(f"Initialized mappings for {len(company_to_symbol)} companies")
    return company_to_symbol, symbol_to_company

def fetch_api_data(API_URL):
    """Fetch data from API with proper error handling."""
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        response = requests.get(API_URL, headers=headers)
        response.raise_for_status()  
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error fetching API data from {API_URL}: {e}")
        return None

def write_to_file(filename, data):
    """Write data to JSON file with error handling."""
    try:
        with open(filename, 'w') as file: 
            json.dump(data, file, indent=4)
        print(f"Data written to {filename} successfully.")
    except IOError as e:
        print(f"Error writing to file {filename}: {e}")

def load_json_file(filename):
    """Load data from JSON file with error handling."""
    try:
        with open(filename, 'r') as file:
            return json.load(file)
    except (IOError, json.JSONDecodeError) as e:
        print(f"Error loading JSON file {filename}: {e}")
        return None

def normalize_text(text):
    """Normalize text by removing special characters and converting to lowercase."""
    if not text:
        return ""
    return re.sub(r'[^a-zA-Z0-9]', '', text).lower()

def debug_data_structure(prices_data, holdings_data):
    """Debug function to understand the structure of API responses."""
    print("\n=== DEBUGGING DATA STRUCTURES ===")
    
    print("=== PRICES DATA STRUCTURE ===")
    if prices_data:
        print("Top level keys:", list(prices_data.keys()))
        if prices_data.get("total", {}).get("data"):
            sample_stock = prices_data["total"]["data"][0]
            print("Sample stock data:")
            print(json.dumps(sample_stock, indent=2))
            print(f"Total stocks available: {len(prices_data['total']['data'])}")
        else:
            print("No stock data found in expected structure")
    
    print("\n=== HOLDINGS DATA STRUCTURE ===")
    if holdings_data:
        print("Top level keys:", list(holdings_data.keys()))
        if holdings_data.get("holdings"):
            sample_holding = holdings_data["holdings"][0]
            print("Sample holding data:")
            print(json.dumps(sample_holding, indent=2))
            print(f"Total holdings: {len(holdings_data['holdings'])}")
        else:
            print("No holdings data found in expected structure")
            # Try to find holdings in different locations
            for key in holdings_data.keys():
                if isinstance(holdings_data[key], list) and len(holdings_data[key]) > 0:
                    print(f"Found potential holdings data in key '{key}':")
                    print(json.dumps(holdings_data[key][0], indent=2))
                    break
    print("=== END DEBUGGING ===\n")

def check_and_update_mapping(holdings_data):
    """Check if all companies in holdings are mapped and suggest updates."""
    holdings = holdings_data.get("holdings", [])
    if not holdings:
        # Try alternative keys for holdings data
        for key in ['data', 'stocks', 'portfolio']:
            if holdings_data.get(key):
                holdings = holdings_data[key]
                break
    
    unmapped_companies = []
    mapped_companies = []
    
    for holding in holdings:
        # Try different possible field names for company name
        company_name = (holding.get("company_name") or 
                       holding.get("name") or 
                       holding.get("companyName") or 
                       holding.get("stock_name"))
        
        if company_name:
            if company_name in company_to_symbol:
                mapped_companies.append(company_name)
            else:
                unmapped_companies.append(company_name)
    
    print(f"Mapped companies: {len(mapped_companies)}")
    print(f"Unmapped companies: {len(unmapped_companies)}")
    
    if unmapped_companies:
        print("\nThe following companies are not present in the static mapping:")
        for company in unmapped_companies:
            print(f"- {company}")
        
        print("\nSuggesting best matches using fuzzy matching:")
        for company in unmapped_companies:
            normalized_company = normalize_text(company)
            best_match, score = process.extractOne(
                company, 
                list(STATIC_SYMBOL_TO_COMPANY_MAP.values()), 
                scorer=fuzz.ratio
            )
            print(f"Company: {company}")
            print(f"  Suggested Match: {best_match} (Score: {score})")
            if score > 80:
                # Find the symbol for this match
                symbol = company_to_symbol.get(best_match)
                print(f"  Suggested Symbol: {symbol}")
            print()

def compare_stock_prices(prices_data, holdings_data):
    """Compare today's stock prices with yesterday's closing prices for stocks in holdings."""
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
    """Calculate the estimated fall in NAV based on stock price changes."""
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
                "weight_percent": weight,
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
    
    return estimated_nav

def start_analysis():
    """Placeholder function for additional analysis."""
    print("Starting analysis... (This is a placeholder function)")

def main():
    """Main function to orchestrate the entire process."""
    print("=== STOCK ANALYSIS TOOL ===")
    
    # Initialize mappings
    initialize_mappings()
    
    # Check if we need to update data
    curr_time = datetime.now()
    last_update_time = os.path.getmtime("prices_data.json") if os.path.exists("prices_data.json") else 0
    diff_time = (curr_time.timestamp() - last_update_time) / 60
    print(f"Time since last update: {diff_time:.2f} minutes")
    
    # Fetch data from APIs
    print("Fetching data from APIs...")
    prices_data = fetch_api_data(PRICE_API_URL)
    holdings_data = fetch_api_data(HOLDINGS_API_URL)
    
    if not prices_data:
        print("Failed to fetch prices data. Trying to load from file...")
        prices_data = load_json_file("prices_data.json")
    
    if not holdings_data:
        print("Failed to fetch holdings data. Trying to load from file...")
        holdings_data = load_json_file("holdings_data.json")
    
    if not prices_data or not holdings_data:
        print("Failed to get both prices and holdings data. Exiting.")
        return
    
    print("Data fetched successfully.")
    
    # Debug data structure
    debug_data_structure(prices_data, holdings_data)
    
    # Save fetched data
    write_to_file("prices_data.json", prices_data)
    write_to_file("holdings_data.json", holdings_data)
    
    # Start analysis
    start_analysis()
    
    # Check mappings
    print("Checking and updating static mappings...")
    check_and_update_mapping(holdings_data)
    
    # Compare stock prices
    print("\nComparing stock prices...")
    price_changes = compare_stock_prices(prices_data, holdings_data)
    
    if price_changes:
        print(f"Found price changes for {len(price_changes)} stocks")
        
        # Sort by percentage change to see biggest movers
        price_changes_sorted = sorted(price_changes, key=lambda x: abs(x['percentage_change']), reverse=True)
        print("\nTop 5 biggest movers:")
        for i, change in enumerate(price_changes_sorted[:5]):
            print(f"{i+1}. {change['symbol']}: {change['percentage_change']}%")
    else:
        print("No price changes calculated")
    
    # Calculate NAV
    print("\nCalculating estimated NAV change...")
    
    # Try to get previous NAV from different possible fields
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

if __name__ == "__main__":
    main()