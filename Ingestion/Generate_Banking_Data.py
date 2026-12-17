import os
import random
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

OUTPUT_DIR = "data/raw"
os.makedirs(OUTPUT_DIR, exist_ok=True)

np.random.seed(42)
random.seed(42)

def fetch_treasury_yields(days: int = 90) -> pd.DataFrame:
    """Pull live 10-Year Treasury rate from FRED, with a realistic fallback if blocked."""
    url = "https://stlouisfed.org"
    print("Fetching 10-Year Treasury yields...")
    try:
        import io
        import requests
        
        headers = {"User-Agent": "Mozilla/5.0"}
        resp = requests.get(url, headers=headers, timeout=10)
        resp.raise_for_status()

        # Verify we actually got CSV data and not an HTML page
        if "<html" in resp.text.lower():
            raise ValueError("Received HTML instead of CSV from FRED")
        
        df = pd.read_csv(io.StringIO(resp.text))
        df.columns = ["rate_date", "treasury_10y_yield"]
        df = df[df["treasury_10y_yield"] != "."].copy()
        df["treasury_10y_yield"] = df["treasury_10y_yield"].astype(float)
        df = df.tail(days).reset_index(drop=True)
    except Exception as e:
        print(f"Live FRED fetch unavailable ({e}); generating realistic synthetic Treasury rates...")
        dates = pd.date_range(end=datetime.utcnow().date(), periods=days, freq="B")
        yields = np.round(4.25 + np.cumsum(np.random.normal(0, 0.03, size=len(dates))), 2)
        df = pd.DataFrame({
            "rate_date": dates.strftime("%Y-%m-%d"),
            "treasury_10y_yield": yields,
            })
    df["ingested_at"] = datetime.utcnow().isoformat()
    return df


def generate_clients(num_clients: int = 50) -> pd.DataFrame:
    """Generate synthetic Private Banking client profiles (simulating SAP/CRM extract)."""
    first_names = ["Eleanor", "Marcus", "Sophia", "David", "Priya", "Arthur", "Claire", "Julian", "Hannah", "Victor"]
    last_names = ["Sterling", "Vance", "Patel", "Kowalski", "Mercer", "Chen", "Sinclair", "Okafor", "Alvarez", "Bennett"]
    tiers = ["Private Wealth", "Ultra High Net Worth", "Family Office"]
    risk_profiles = ["Conservative", "Moderate", "Balanced Growth", "Aggressive Growth"]
    regions = ["Midwest - Chicago", "Northeast - New York", "West - San Francisco", "Southeast - Miami"]

    records = []
    for i in range(1, num_clients + 1):
        fname = random.choice(first_names)
        lname = random.choice(last_names)
        client_id = f"PB-{1000 + i}"
        email = f"{fname.lower()}.{lname.lower()}{i}@examplewealth.com"
        records.append({
            "client_id": client_id,
            "first_name": fname,
            "last_name": lname,
            "email": email,
            "advisory_tier": random.choices(tiers, weights=[0.55, 0.30, 0.15])[0],
            "risk_profile": random.choice(risk_profiles),
            "region": random.choice(regions),
            "onboarded_date": (datetime(2020, 1, 1) + timedelta(days=random.randint(0, 2000))).strftime("%Y-%m-%d"),
            "relationship_manager_id": f"RM-{random.randint(101, 112)}"
        })
    return pd.DataFrame(records)


def generate_holdings(clients_df: pd.DataFrame) -> pd.DataFrame:
    """Generate synthetic client portfolio holdings across equities, fixed income, and cash."""
    securities = [
        {"ticker": "SPY", "asset_class": "US Equities", "base_price": 585.00},
        {"ticker": "QQQ", "asset_class": "US Tech Equities", "base_price": 505.00},
        {"ticker": "AGG", "asset_class": "Investment Grade Bonds", "base_price": 98.50},
        {"ticker": "MUB", "asset_class": "Municipal Bonds", "base_price": 107.20},
        {"ticker": "GLD", "asset_class": "Commodities", "base_price": 245.00},
        {"ticker": "CASH_USD", "asset_class": "Cash & Equivalents", "base_price": 1.00},
    ]

    holdings = []
    as_of_date = datetime.utcnow().strftime("%Y-%m-%d")

    for _, client in clients_df.iterrows():
        account_id = f"ACCT-{client['client_id'].split('-')[1]}-01"
        chosen_secs = random.sample(securities, k=random.randint(3, 5))
        for sec in chosen_secs:
            if sec["ticker"] == "CASH_USD":
                quantity = round(random.uniform(50_000, 750_000), 2)
            else:
                quantity = round(random.uniform(250, 8_500), 2)

            price_noise = np.random.normal(1.0, 0.015)
            market_price = round(sec["base_price"] * price_noise, 2)
            market_value = round(quantity * market_price, 2)

            holdings.append({
                "as_of_date": as_of_date,
                "account_id": account_id,
                "client_id": client["client_id"],
                "ticker": sec["ticker"],
                "asset_class": sec["asset_class"],
                "quantity": quantity,
                "market_price": market_price,
                "market_value_usd": market_value,
            })

    # Inject dirty records (null price, duplicate row) for Week 2 Silver cleaning
    dirty_row = holdings[0].copy()
    dirty_row["market_price"] = None
    holdings.append(dirty_row)
    holdings.append(holdings[1].copy())

    return pd.DataFrame(holdings)


if __name__ == "__main__":
    treasury_df = fetch_treasury_yields(days=90)
    clients_df = generate_clients(num_clients=50)
    holdings_df = generate_holdings(clients_df)

    treasury_df.to_csv(f"{OUTPUT_DIR}/fred_treasury_yields.csv", index=False)
    clients_df.to_csv(f"{OUTPUT_DIR}/sap_private_clients.csv", index=False)
    holdings_df.to_csv(f"{OUTPUT_DIR}/sap_client_holdings.csv", index=False)

    print(f"Saved {len(treasury_df)} treasury rate rows -> {OUTPUT_DIR}/fred_treasury_yields.csv")
    print(f"Saved {len(clients_df)} client rows -> {OUTPUT_DIR}/sap_private_clients.csv")
    print(f"Saved {len(holdings_df)} holding rows -> {OUTPUT_DIR}/sap_client_holdings.csv")

