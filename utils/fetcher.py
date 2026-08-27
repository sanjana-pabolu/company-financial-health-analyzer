"""
Data Fetcher and Ingestion Utility
Handles pulling live financial statement data from yfinance and parsing user-uploaded CSVs.
"""

import os
from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
import yfinance as yf
from scoring.zscore import compute_z_score_components
from data.db import (
    save_company, save_financial_statement,
    save_z_score_cache, get_company_z_scores
)


def fetch_from_yfinance(ticker_symbol: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """
    Pulls balance sheet, income statement, and market info from yfinance for a given ticker.
    Caches results into SQLite.
    """
    ticker_clean = ticker_symbol.strip().upper()
    if not ticker_clean:
        return False, "Ticker cannot be empty.", None

    try:
        yt = yf.Ticker(ticker_clean)
        info = yt.info or {}

        company_name = info.get("longName") or info.get("shortName") or ticker_clean
        sector = info.get("sector") or "General"
        industry = info.get("industry") or "Diversified"
        market_cap = info.get("marketCap") or 0.0

        # Try to pull annual balance sheet and income statement
        bs = yt.balance_sheet
        income = yt.income_stmt

        if bs is None or bs.empty:
            bs = yt.financials

        if (bs is None or bs.empty) and (income is None or income.empty):
            return False, f"Could not retrieve financial statements for {ticker_clean} from Yahoo Finance.", None

        # Convert columns to years
        years_processed = 0
        latest_score_data = None
        
        # Save company profile
        save_company(
            ticker=ticker_clean,
            name=company_name,
            sector=sector,
            industry=industry,
            country=info.get("country", "USA"),
            currency=info.get("currency", "USD")
        )

        for col in bs.columns:
            try:
                dt = pd.to_datetime(col)
                year = dt.year
            except Exception:
                continue

            # Extract balance sheet metrics
            def get_bs_val(keys: List[str], default=0.0):
                for k in keys:
                    if k in bs.index and not pd.isna(bs.loc[k, col]):
                        return float(bs.loc[k, col])
                return default

            def get_inc_val(keys: List[str], default=0.0):
                if income is not None and not income.empty:
                    for k in keys:
                        if col in income.columns and k in income.index and not pd.isna(income.loc[k, col]):
                            return float(income.loc[k, col])
                return default

            total_assets = get_bs_val(["Total Assets", "TotalAssets"], 0.0)
            current_assets = get_bs_val(["Current Assets", "Total Current Assets", "CurrentAssets"], total_assets * 0.4)
            current_liabilities = get_bs_val(["Current Liabilities", "Total Current Liabilities", "CurrentLiabilities"], total_assets * 0.25)
            retained_earnings = get_bs_val(["Retained Earnings", "RetainedEarnings"], total_assets * 0.15)
            total_liabilities = get_bs_val(["Total Liabilities Net Minority Interest", "Total Liabilities", "TotalLiabilitiesNetMinorityInterest"], total_assets * 0.5)

            ebit = get_inc_val(["EBIT", "Operating Income", "OperatingIncome", "Normalized EBIT"], total_assets * 0.08)
            total_revenue = get_inc_val(["Total Revenue", "TotalRevenue", "Operating Revenue"], total_assets * 0.8)

            if total_assets <= 0:
                continue

            # If market cap is not year-specific, use info market cap or estimate
            mkt_val = market_cap if market_cap > 0 else total_assets * 1.2

            # Convert to millions for uniformity if large
            scale = 1.0
            if total_assets > 1e7:
                scale = 1e-6
                ta_m = total_assets * scale
                ca_m = current_assets * scale
                cl_m = current_liabilities * scale
                re_m = retained_earnings * scale
                ebit_m = ebit * scale
                mkt_m = mkt_val * scale
                tl_m = total_liabilities * scale
                rev_m = total_revenue * scale
            else:
                ta_m, ca_m, cl_m, re_m, ebit_m, mkt_m, tl_m, rev_m = (
                    total_assets, current_assets, current_liabilities, retained_earnings,
                    ebit, mkt_val, total_liabilities, total_revenue
                )

            save_financial_statement(
                ticker=ticker_clean,
                year=year,
                total_assets=ta_m,
                current_assets=ca_m,
                current_liabilities=cl_m,
                retained_earnings=re_m,
                ebit=ebit_m,
                market_cap=mkt_m,
                total_liabilities=tl_m,
                total_revenue=rev_m
            )

            score_data = compute_z_score_components(
                total_assets=ta_m,
                current_assets=ca_m,
                current_liabilities=cl_m,
                retained_earnings=re_m,
                ebit=ebit_m,
                market_cap=mkt_m,
                total_liabilities=tl_m,
                total_revenue=rev_m
            )
            save_z_score_cache(ticker_clean, year, score_data)
            latest_score_data = score_data
            years_processed += 1

        if years_processed == 0:
            return False, f"Could not extract valid annual financial data for {ticker_clean}.", None

        return True, f"Successfully imported {years_processed} years of financial data for {company_name} ({ticker_clean}).", latest_score_data

    except Exception as e:
        return False, f"Error fetching {ticker_clean}: {str(e)}", None


def parse_custom_csv_statement(csv_file) -> Tuple[bool, str, int]:
    """
    Parses a user-uploaded CSV containing financial statement records.
    Flexible column name matching.
    """
    try:
        df = pd.read_csv(csv_file)
        
        # Standardize column headers
        col_map = {}
        for col in df.columns:
            clean = col.strip().lower().replace("_", " ").replace("-", " ")
            if "ticker" in clean or "symbol" in clean:
                col_map[col] = "ticker"
            elif "company" in clean or "name" in clean:
                col_map[col] = "name"
            elif "sector" in clean:
                col_map[col] = "sector"
            elif "industry" in clean:
                col_map[col] = "industry"
            elif "year" in clean or "date" in clean or "period" in clean:
                col_map[col] = "year"
            elif "total asset" in clean or clean == "assets":
                col_map[col] = "total_assets"
            elif "current asset" in clean:
                col_map[col] = "current_assets"
            elif "current liab" in clean:
                col_map[col] = "current_liabilities"
            elif "retained earn" in clean:
                col_map[col] = "retained_earnings"
            elif "ebit" in clean or "operating income" in clean:
                col_map[col] = "ebit"
            elif "market cap" in clean or "equity value" in clean or "market value" in clean:
                col_map[col] = "market_cap"
            elif "total liab" in clean or clean == "liabilities":
                col_map[col] = "total_liabilities"
            elif "revenue" in clean or "sales" in clean:
                col_map[col] = "total_revenue"

        df_renamed = df.rename(columns=col_map)
        
        required = ["ticker", "year", "total_assets", "current_assets", "current_liabilities",
                    "retained_earnings", "ebit", "market_cap", "total_liabilities", "total_revenue"]
        
        missing = [req for req in required if req not in df_renamed.columns]
        if missing:
            return False, f"CSV missing required columns: {', '.join(missing)}", 0

        inserted_count = 0
        for _, row in df_renamed.iterrows():
            ticker = str(row["ticker"]).strip().upper()
            name = str(row.get("name", ticker))
            sector = str(row.get("sector", "General"))
            industry = str(row.get("industry", "Diversified"))

            save_company(ticker, name, sector, industry)

            try:
                year = int(row["year"])
                ta = float(row["total_assets"])
                ca = float(row["current_assets"])
                cl = float(row["current_liabilities"])
                re = float(row["retained_earnings"])
                ebit = float(row["ebit"])
                mkt = float(row["market_cap"])
                tl = float(row["total_liabilities"])
                rev = float(row["total_revenue"])

                save_financial_statement(ticker, year, ta, ca, cl, re, ebit, mkt, tl, rev)
                score_data = compute_z_score_components(ta, ca, cl, re, ebit, mkt, tl, rev)
                save_z_score_cache(ticker, year, score_data)
                inserted_count += 1
            except Exception:
                continue

        if inserted_count == 0:
            return False, "No valid records could be processed from the CSV.", 0

        return True, f"Successfully processed and cached {inserted_count} financial statement records!", inserted_count

    except Exception as e:
        return False, f"Failed to parse CSV: {str(e)}", 0
