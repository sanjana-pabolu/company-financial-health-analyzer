"""
SQLite Database & Caching Manager
Caches company profiles, financial statements, and precomputed Altman Z-scores.
"""

import sqlite3
import os
import json
from typing import List, Dict, Any, Optional
import pandas as pd

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "financial_health.db")


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initializes the database schema if tables do not already exist."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS companies (
        ticker TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        sector TEXT NOT NULL,
        industry TEXT,
        country TEXT DEFAULT 'USA',
        currency TEXT DEFAULT 'USD',
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS financial_statements (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticker TEXT NOT NULL,
        year INTEGER NOT NULL,
        total_assets REAL NOT NULL,
        current_assets REAL NOT NULL,
        current_liabilities REAL NOT NULL,
        retained_earnings REAL NOT NULL,
        ebit REAL NOT NULL,
        market_cap REAL NOT NULL,
        total_liabilities REAL NOT NULL,
        total_revenue REAL NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(ticker, year),
        FOREIGN KEY (ticker) REFERENCES companies(ticker) ON DELETE CASCADE
    );
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS z_scores_cache (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticker TEXT NOT NULL,
        year INTEGER NOT NULL,
        z_score REAL NOT NULL,
        zone TEXT NOT NULL,
        ratio_a REAL NOT NULL,
        ratio_b REAL NOT NULL,
        ratio_c REAL NOT NULL,
        ratio_d REAL NOT NULL,
        ratio_e REAL NOT NULL,
        score_json TEXT NOT NULL,
        computed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(ticker, year),
        FOREIGN KEY (ticker) REFERENCES companies(ticker) ON DELETE CASCADE
    );
    """)

    conn.commit()
    conn.close()


def save_company(ticker: str, name: str, sector: str, industry: str = "", country: str = "USA", currency: str = "USD"):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO companies (ticker, name, sector, industry, country, currency, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(ticker) DO UPDATE SET
            name=excluded.name,
            sector=excluded.sector,
            industry=excluded.industry,
            country=excluded.country,
            currency=excluded.currency,
            updated_at=CURRENT_TIMESTAMP
    """, (ticker.upper(), name, sector, industry, country, currency))
    conn.commit()
    conn.close()


def save_financial_statement(
    ticker: str,
    year: int,
    total_assets: float,
    current_assets: float,
    current_liabilities: float,
    retained_earnings: float,
    ebit: float,
    market_cap: float,
    total_liabilities: float,
    total_revenue: float
):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO financial_statements (
            ticker, year, total_assets, current_assets, current_liabilities,
            retained_earnings, ebit, market_cap, total_liabilities, total_revenue
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(ticker, year) DO UPDATE SET
            total_assets=excluded.total_assets,
            current_assets=excluded.current_assets,
            current_liabilities=excluded.current_liabilities,
            retained_earnings=excluded.retained_earnings,
            ebit=excluded.ebit,
            market_cap=excluded.market_cap,
            total_liabilities=excluded.total_liabilities,
            total_revenue=excluded.total_revenue
    """, (
        ticker.upper(), int(year), float(total_assets), float(current_assets),
        float(current_liabilities), float(retained_earnings), float(ebit),
        float(market_cap), float(total_liabilities), float(total_revenue)
    ))
    conn.commit()
    conn.close()


def save_z_score_cache(ticker: str, year: int, score_data: Dict[str, Any]):
    conn = get_db_connection()
    cursor = conn.cursor()
    r = score_data["ratios"]
    cursor.execute("""
        INSERT INTO z_scores_cache (
            ticker, year, z_score, zone, ratio_a, ratio_b, ratio_c, ratio_d, ratio_e, score_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(ticker, year) DO UPDATE SET
            z_score=excluded.z_score,
            zone=excluded.zone,
            ratio_a=excluded.ratio_a,
            ratio_b=excluded.ratio_b,
            ratio_c=excluded.ratio_c,
            ratio_d=excluded.ratio_d,
            ratio_e=excluded.ratio_e,
            score_json=excluded.score_json,
            computed_at=CURRENT_TIMESTAMP
    """, (
        ticker.upper(), int(year), score_data["z_score"], score_data["zone"],
        r["A"]["ratio"], r["B"]["ratio"], r["C"]["ratio"], r["D"]["ratio"], r["E"]["ratio"],
        json.dumps(score_data)
    ))
    conn.commit()
    conn.close()


def get_all_companies(sector_filter: Optional[str] = None) -> List[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if sector_filter and sector_filter != "All":
        cursor.execute("SELECT * FROM companies WHERE sector = ? ORDER BY ticker ASC", (sector_filter,))
    else:
        cursor.execute("SELECT * FROM companies ORDER BY ticker ASC")
        
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_company_financials(ticker: str) -> List[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM financial_statements
        WHERE ticker = ?
        ORDER BY year ASC
    """, (ticker.upper(),))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_company_z_scores(ticker: str) -> List[Dict[str, Any]]:
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM z_scores_cache
        WHERE ticker = ?
        ORDER BY year ASC
    """, (ticker.upper(),))
    rows = cursor.fetchall()
    conn.close()
    
    results = []
    for r in rows:
        d = dict(r)
        d["score_data"] = json.loads(d["score_json"])
        results.append(d)
    return results


def get_sector_peers(sector: str) -> List[Dict[str, Any]]:
    """
    Returns latest financial scores and ratios for all companies in a sector.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT c.ticker, c.name, c.sector, z.year, z.z_score, z.zone,
               z.ratio_a, z.ratio_b, z.ratio_c, z.ratio_d, z.ratio_e, z.score_json
        FROM companies c
        JOIN z_scores_cache z ON c.ticker = z.ticker
        WHERE c.sector = ?
        AND z.year = (SELECT MAX(year) FROM z_scores_cache WHERE ticker = c.ticker)
        ORDER BY z.z_score DESC
    """, (sector,))
    rows = cursor.fetchall()
    conn.close()

    peers = []
    for r in rows:
        peers.append({
            "ticker": r["ticker"],
            "name": r["name"],
            "sector": r["sector"],
            "year": r["year"],
            "latest_z_score": r["z_score"],
            "zone": r["zone"],
            "latest_ratios": {
                "A": r["ratio_a"],
                "B": r["ratio_b"],
                "C": r["ratio_c"],
                "D": r["ratio_d"],
                "E": r["ratio_e"]
            }
        })
    return peers


def get_all_companies_summary() -> pd.DataFrame:
    """
    Returns a unified summary dataframe of all companies with their latest Z-score and metrics.
    """
    conn = get_db_connection()
    query = """
    SELECT 
        c.ticker AS "Ticker",
        c.name AS "Company Name",
        c.sector AS "Sector",
        c.industry AS "Industry",
        z.year AS "Latest Year",
        z.z_score AS "Z-Score",
        z.zone AS "Risk Zone",
        ROUND(z.ratio_a, 3) AS "Ratio A (WC/TA)",
        ROUND(z.ratio_b, 3) AS "Ratio B (RE/TA)",
        ROUND(z.ratio_c, 3) AS "Ratio C (EBIT/TA)",
        ROUND(z.ratio_d, 3) AS "Ratio D (Mkt/Liab)",
        ROUND(z.ratio_e, 3) AS "Ratio E (Sales/TA)"
    FROM companies c
    JOIN z_scores_cache z ON c.ticker = z.ticker
    WHERE z.year = (SELECT MAX(year) FROM z_scores_cache WHERE ticker = c.ticker)
    ORDER BY z.z_score DESC
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df
