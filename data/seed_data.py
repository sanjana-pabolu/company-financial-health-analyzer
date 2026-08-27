"""
Seed Data Generator for Company Financial Health Analyzer
Populates 21 real-world companies across Technology, Manufacturing, and Consumer Retail
with 5 years of historical financial statement metrics (2020-2024).
"""

import os
import pandas as pd
from data.db import (
    init_db, save_company, save_financial_statement,
    save_z_score_cache
)
from scoring.zscore import compute_z_score_components

# 21 Seed Companies across 3 Sectors
SEED_COMPANIES = [
    # --- TECHNOLOGY ---
    {
        "ticker": "MSFT",
        "name": "Microsoft Corporation",
        "sector": "Technology",
        "industry": "Software - Infrastructure",
        "history": [
            {"year": 2020, "assets": 301311, "ca": 181915, "cl": 72310, "re": 34540, "ebit": 52959, "mkt": 1540000, "liab": 183007, "rev": 143015},
            {"year": 2021, "assets": 333779, "ca": 184406, "cl": 88657, "re": 57055, "ebit": 69916, "mkt": 2040000, "liab": 191791, "rev": 168088},
            {"year": 2022, "assets": 364840, "ca": 169684, "cl": 95082, "re": 84281, "ebit": 83383, "mkt": 1920000, "liab": 198298, "rev": 198270},
            {"year": 2023, "assets": 411976, "ca": 184257, "cl": 104149, "re": 118848, "ebit": 88523, "mkt": 2530000, "liab": 205753, "rev": 211915},
            {"year": 2024, "assets": 512163, "ca": 223400, "cl": 115000, "re": 154000, "ebit": 109433, "mkt": 3150000, "liab": 243686, "rev": 245122}
        ]
    },
    {
        "ticker": "AAPL",
        "name": "Apple Inc.",
        "sector": "Technology",
        "industry": "Consumer Electronics",
        "history": [
            {"year": 2020, "assets": 323888, "ca": 143713, "cl": 105392, "re": 14966, "ebit": 66288, "mkt": 1980000, "liab": 258549, "rev": 274515},
            {"year": 2021, "assets": 351002, "ca": 134836, "cl": 125481, "re": 5562, "ebit": 108949, "mkt": 2450000, "liab": 287912, "rev": 365817},
            {"year": 2022, "assets": 352755, "ca": 135405, "cl": 153982, "re": -3068, "ebit": 119437, "mkt": 2220000, "liab": 302083, "rev": 394328},
            {"year": 2023, "assets": 352583, "ca": 143566, "cl": 145308, "re": -214, "ebit": 114301, "mkt": 2800000, "liab": 290437, "rev": 383285},
            {"year": 2024, "assets": 364980, "ca": 153000, "cl": 148000, "re": 4200, "ebit": 123216, "mkt": 3450000, "liab": 298000, "rev": 391035}
        ]
    },
    {
        "ticker": "GOOGL",
        "name": "Alphabet Inc.",
        "sector": "Technology",
        "industry": "Internet Content & Information",
        "history": [
            {"year": 2020, "assets": 319616, "ca": 174296, "cl": 44853, "re": 163401, "ebit": 41224, "mkt": 1180000, "liab": 97072, "rev": 182527},
            {"year": 2021, "assets": 359268, "ca": 188143, "cl": 64254, "re": 191484, "ebit": 78714, "mkt": 1920000, "liab": 107633, "rev": 257637},
            {"year": 2022, "assets": 365264, "ca": 164795, "cl": 69300, "re": 195563, "ebit": 74842, "mkt": 1150000, "liab": 109122, "rev": 282836},
            {"year": 2023, "assets": 402392, "ca": 177963, "cl": 81682, "re": 218204, "ebit": 84293, "mkt": 1750000, "liab": 118944, "rev": 307394},
            {"year": 2024, "assets": 435000, "ca": 198000, "cl": 89000, "re": 255000, "ebit": 105000, "mkt": 2100000, "liab": 125000, "rev": 348000}
        ]
    },
    {
        "ticker": "INTC",
        "name": "Intel Corporation",
        "sector": "Technology",
        "industry": "Semiconductors",
        "history": [
            {"year": 2020, "assets": 153191, "ca": 35749, "cl": 24898, "re": 77149, "ebit": 23678, "mkt": 204000, "liab": 74153, "rev": 77867},
            {"year": 2021, "assets": 168406, "ca": 57579, "cl": 27361, "re": 85934, "ebit": 19456, "mkt": 209000, "liab": 73015, "rev": 79024},
            {"year": 2022, "assets": 182102, "ca": 50409, "cl": 32158, "re": 87402, "ebit": 2334, "mkt": 109000, "liab": 78816, "rev": 63054},
            {"year": 2023, "assets": 191579, "ca": 43231, "cl": 27159, "re": 83955, "ebit": 93, "mkt": 175000, "liab": 81623, "rev": 54228},
            {"year": 2024, "assets": 193000, "ca": 39000, "cl": 31000, "re": 71000, "ebit": -1800, "mkt": 95000, "liab": 89000, "rev": 52500}
        ]
    },
    {
        "ticker": "SNOW",
        "name": "Snowflake Inc.",
        "sector": "Technology",
        "industry": "Software - Cloud Data",
        "history": [
            {"year": 2021, "assets": 5519, "ca": 4380, "cl": 750, "re": -1445, "ebit": -543, "mkt": 68000, "liab": 1050, "rev": 592},
            {"year": 2022, "assets": 6842, "ca": 4950, "cl": 1150, "re": -2125, "ebit": -715, "mkt": 48000, "liab": 1850, "rev": 1219},
            {"year": 2023, "assets": 7654, "ca": 5210, "cl": 1640, "re": -2920, "ebit": -842, "mkt": 52000, "liab": 2420, "rev": 2056},
            {"year": 2024, "assets": 8950, "ca": 5800, "cl": 2100, "re": -3800, "ebit": -980, "mkt": 45000, "liab": 3200, "rev": 2806}
        ]
    },
    {
        "ticker": "PATH",
        "name": "UiPath Inc.",
        "sector": "Technology",
        "industry": "Software - Enterprise Automation",
        "history": [
            {"year": 2021, "assets": 2450, "ca": 1950, "cl": 380, "re": -720, "ebit": -110, "mkt": 28000, "liab": 510, "rev": 607},
            {"year": 2022, "assets": 2860, "ca": 2200, "cl": 490, "re": -1245, "ebit": -525, "mkt": 11000, "liab": 680, "rev": 892},
            {"year": 2023, "assets": 2980, "ca": 2150, "cl": 560, "re": -1570, "ebit": -328, "mkt": 8500, "liab": 790, "rev": 1058},
            {"year": 2024, "assets": 3120, "ca": 2280, "cl": 610, "re": -1650, "ebit": -80, "mkt": 7200, "liab": 840, "rev": 1308}
        ]
    },
    {
        "ticker": "SQ",
        "name": "Block, Inc.",
        "sector": "Technology",
        "industry": "Fintech & Payments",
        "history": [
            {"year": 2020, "assets": 9870, "ca": 5210, "cl": 4120, "re": -295, "ebit": -19, "mkt": 98000, "liab": 7210, "rev": 9498},
            {"year": 2021, "assets": 18920, "ca": 8940, "cl": 6150, "re": -125, "ebit": 161, "mkt": 74000, "liab": 15880, "rev": 17661},
            {"year": 2022, "assets": 31390, "ca": 13200, "cl": 11400, "re": -665, "ebit": -625, "mkt": 38000, "liab": 14200, "rev": 17532},
            {"year": 2023, "assets": 35400, "ca": 16100, "cl": 13900, "re": -675, "ebit": 245, "mkt": 46000, "liab": 16800, "rev": 21915},
            {"year": 2024, "assets": 38200, "ca": 18500, "cl": 14800, "re": 120, "ebit": 650, "mkt": 48000, "liab": 17900, "rev": 24100}
        ]
    },

    # --- MANUFACTURING & INDUSTRIALS ---
    {
        "ticker": "CAT",
        "name": "Caterpillar Inc.",
        "sector": "Manufacturing",
        "industry": "Heavy Machinery",
        "history": [
            {"year": 2020, "assets": 78324, "ca": 38320, "cl": 26800, "re": 34100, "ebit": 4565, "mkt": 98000, "liab": 63100, "rev": 41748},
            {"year": 2021, "assets": 82793, "ca": 42100, "cl": 28900, "re": 37200, "ebit": 6882, "mkt": 112000, "liab": 66200, "rev": 50971},
            {"year": 2022, "assets": 81943, "ca": 43500, "cl": 31200, "re": 39800, "ebit": 7904, "mkt": 124000, "liab": 66100, "rev": 59427},
            {"year": 2023, "assets": 87483, "ca": 48100, "cl": 33400, "re": 46500, "ebit": 13000, "mkt": 149000, "liab": 68800, "rev": 67060},
            {"year": 2024, "assets": 90500, "ca": 51200, "cl": 34800, "re": 52000, "ebit": 14200, "mkt": 175000, "liab": 70100, "rev": 68200}
        ]
    },
    {
        "ticker": "DE",
        "name": "Deere & Company",
        "sector": "Manufacturing",
        "industry": "Agricultural Machinery",
        "history": [
            {"year": 2020, "assets": 75091, "ca": 41200, "cl": 24100, "re": 26100, "ebit": 3760, "mkt": 83000, "liab": 62100, "rev": 35540},
            {"year": 2021, "assets": 84114, "ca": 47800, "cl": 27300, "re": 31400, "ebit": 7680, "mkt": 105000, "liab": 65700, "rev": 44024},
            {"year": 2022, "assets": 90044, "ca": 52100, "cl": 31500, "re": 37500, "ebit": 9950, "mkt": 128000, "liab": 69200, "rev": 52577},
            {"year": 2023, "assets": 103239, "ca": 61200, "cl": 36100, "re": 47200, "ebit": 13650, "mkt": 115000, "liab": 79800, "rev": 61251},
            {"year": 2024, "assets": 98000, "ca": 56000, "cl": 33000, "re": 50100, "ebit": 9800, "mkt": 110000, "liab": 74000, "rev": 51500}
        ]
    },
    {
        "ticker": "MMM",
        "name": "3M Company",
        "sector": "Manufacturing",
        "industry": "Diversified Industrials",
        "history": [
            {"year": 2020, "assets": 47344, "ca": 16400, "cl": 10600, "re": 44200, "ebit": 7160, "mkt": 101000, "liab": 34400, "rev": 32184},
            {"year": 2021, "assets": 47072, "ca": 15800, "cl": 11200, "re": 46800, "ebit": 7370, "mkt": 102000, "liab": 32000, "rev": 35355},
            {"year": 2022, "assets": 46455, "ca": 15400, "cl": 11800, "re": 47100, "ebit": 6540, "mkt": 67000, "liab": 31700, "rev": 34229},
            {"year": 2023, "assets": 50580, "ca": 15900, "cl": 14200, "re": 38100, "ebit": -7980, "mkt": 59000, "liab": 45600, "rev": 32681},
            {"year": 2024, "assets": 42100, "ca": 14200, "cl": 11500, "re": 40200, "ebit": 5600, "mkt": 72000, "liab": 36100, "rev": 24500}
        ]
    },
    {
        "ticker": "GE",
        "name": "GE Aerospace (General Electric)",
        "sector": "Manufacturing",
        "industry": "Aerospace & Defense Machinery",
        "history": [
            {"year": 2020, "assets": 255500, "ca": 78200, "cl": 64100, "re": 81000, "ebit": -1650, "mkt": 92000, "liab": 218000, "rev": 79619},
            {"year": 2021, "assets": 198900, "ca": 64500, "cl": 53200, "re": 74500, "ebit": 2340, "mkt": 104000, "liab": 158000, "rev": 74196},
            {"year": 2022, "assets": 186300, "ca": 62100, "cl": 49800, "re": 76800, "ebit": 2980, "mkt": 91000, "liab": 149000, "rev": 76555},
            {"year": 2023, "assets": 163000, "ca": 59400, "cl": 45200, "re": 84100, "ebit": 5710, "mkt": 138000, "liab": 133000, "rev": 67954},
            {"year": 2024, "assets": 128000, "ca": 48500, "cl": 36200, "re": 92000, "ebit": 7400, "mkt": 190000, "liab": 98000, "rev": 39200}
        ]
    },
    {
        "ticker": "F",
        "name": "Ford Motor Company",
        "sector": "Manufacturing",
        "industry": "Automotive",
        "history": [
            {"year": 2020, "assets": 267261, "ca": 114200, "cl": 92100, "re": 23400, "ebit": -3810, "mkt": 35000, "liab": 236000, "rev": 127144},
            {"year": 2021, "assets": 257035, "ca": 118400, "cl": 94800, "re": 38900, "ebit": 4470, "mkt": 83000, "liab": 208400, "rev": 136341},
            {"year": 2022, "assets": 255884, "ca": 112300, "cl": 95600, "re": 36100, "ebit": 6270, "mkt": 46000, "liab": 212700, "rev": 158057},
            {"year": 2023, "assets": 273300, "ca": 120500, "cl": 102400, "re": 37200, "ebit": 5460, "mkt": 48000, "liab": 230100, "rev": 176191},
            {"year": 2024, "assets": 282000, "ca": 124000, "cl": 105000, "re": 38500, "ebit": 4800, "mkt": 44000, "liab": 239000, "rev": 182000}
        ]
    },
    {
        "ticker": "BA",
        "name": "The Boeing Company",
        "sector": "Manufacturing",
        "industry": "Aerospace & Defense",
        "history": [
            {"year": 2020, "assets": 152136, "ca": 83100, "cl": 87200, "re": 41200, "ebit": -8659, "mkt": 121000, "liab": 170200, "rev": 58158},
            {"year": 2021, "assets": 138552, "ca": 78200, "cl": 86100, "re": 37400, "ebit": -2898, "mkt": 118000, "liab": 153500, "rev": 62286},
            {"year": 2022, "assets": 137100, "ca": 80100, "cl": 88400, "re": 32800, "ebit": -3540, "mkt": 114000, "liab": 153000, "rev": 66608},
            {"year": 2023, "assets": 137000, "ca": 79400, "cl": 89200, "re": 30400, "ebit": -770, "mkt": 158000, "liab": 154000, "rev": 77794},
            {"year": 2024, "assets": 134000, "ca": 76000, "cl": 92000, "re": 26100, "ebit": -3900, "mkt": 108000, "liab": 158000, "rev": 71200}
        ]
    },
    {
        "ticker": "NKLA",
        "name": "Nikola Corporation",
        "sector": "Manufacturing",
        "industry": "Zero-Emission Commercial Vehicles",
        "history": [
            {"year": 2021, "assets": 1280, "ca": 580, "cl": 240, "re": -1180, "ebit": -694, "mkt": 3900, "liab": 390, "rev": 0.2},
            {"year": 2022, "assets": 1190, "ca": 410, "cl": 310, "re": -1960, "ebit": -784, "mkt": 1200, "liab": 510, "rev": 50},
            {"year": 2023, "assets": 885, "ca": 290, "cl": 340, "re": -2920, "ebit": -940, "mkt": 850, "liab": 620, "rev": 36},
            {"year": 2024, "assets": 640, "ca": 180, "cl": 290, "re": -3540, "ebit": -620, "mkt": 320, "liab": 580, "rev": 42}
        ]
    },

    # --- CONSUMER RETAIL ---
    {
        "ticker": "WMT",
        "name": "Walmart Inc.",
        "sector": "Consumer Retail",
        "industry": "Discount Stores & Grocery",
        "history": [
            {"year": 2020, "assets": 236495, "ca": 61806, "cl": 77790, "re": 83943, "ebit": 20568, "mkt": 325000, "liab": 154600, "rev": 523964},
            {"year": 2021, "assets": 252496, "ca": 90067, "cl": 92645, "re": 88763, "ebit": 22548, "mkt": 395000, "liab": 164965, "rev": 559151},
            {"year": 2022, "assets": 244860, "ca": 81070, "cl": 87379, "re": 86909, "ebit": 25942, "mkt": 380000, "liab": 152969, "rev": 572754},
            {"year": 2023, "assets": 243197, "ca": 75655, "cl": 92198, "re": 83253, "ebit": 20428, "mkt": 435000, "liab": 160000, "rev": 611289},
            {"year": 2024, "assets": 252435, "ca": 76800, "cl": 94100, "re": 87400, "ebit": 27011, "mkt": 550000, "liab": 168000, "rev": 648125}
        ]
    },
    {
        "ticker": "COST",
        "name": "Costco Wholesale Corporation",
        "sector": "Consumer Retail",
        "industry": "Warehouse Clubs",
        "history": [
            {"year": 2020, "assets": 55556, "ca": 28114, "cl": 22915, "re": 15215, "ebit": 5435, "mkt": 152000, "liab": 36851, "rev": 166761},
            {"year": 2021, "assets": 59268, "ca": 29853, "cl": 25055, "re": 17540, "ebit": 6708, "mkt": 201000, "liab": 41190, "rev": 195929},
            {"year": 2022, "assets": 64166, "ca": 32800, "cl": 28900, "re": 20400, "ebit": 7793, "mkt": 215000, "liab": 43500, "rev": 226954},
            {"year": 2023, "assets": 68994, "ca": 35700, "cl": 31200, "re": 23600, "ebit": 8114, "mkt": 250000, "liab": 44300, "rev": 242290},
            {"year": 2024, "assets": 73200, "ca": 38400, "cl": 32800, "re": 27100, "ebit": 9300, "mkt": 380000, "liab": 46500, "rev": 254400}
        ]
    },
    {
        "ticker": "TGT",
        "name": "Target Corporation",
        "sector": "Consumer Retail",
        "industry": "General Merchandise Stores",
        "history": [
            {"year": 2020, "assets": 51248, "ca": 16600, "cl": 16200, "re": 12800, "ebit": 4658, "mkt": 88000, "liab": 36800, "rev": 93561},
            {"year": 2021, "assets": 53811, "ca": 19800, "cl": 19500, "re": 14100, "ebit": 8946, "mkt": 110000, "liab": 40900, "rev": 106005},
            {"year": 2022, "assets": 53335, "ca": 18200, "cl": 20100, "re": 12900, "ebit": 3848, "mkt": 71000, "liab": 42100, "rev": 109120},
            {"year": 2023, "assets": 55356, "ca": 17800, "cl": 19800, "re": 13900, "ebit": 5711, "mkt": 66000, "liab": 41900, "rev": 107412},
            {"year": 2024, "assets": 54800, "ca": 18100, "cl": 19200, "re": 15200, "ebit": 5650, "mkt": 69000, "liab": 41200, "rev": 106500}
        ]
    },
    {
        "ticker": "HD",
        "name": "The Home Depot, Inc.",
        "sector": "Consumer Retail",
        "industry": "Home Improvement Retail",
        "history": [
            {"year": 2020, "assets": 70581, "ca": 22400, "cl": 21800, "re": 58100, "ebit": 18278, "mkt": 285000, "liab": 67282, "rev": 132110},
            {"year": 2021, "assets": 71876, "ca": 29055, "cl": 26900, "re": 66800, "ebit": 23040, "mkt": 420000, "liab": 73400, "rev": 151158},
            {"year": 2022, "assets": 76449, "ca": 28900, "cl": 27200, "re": 74100, "ebit": 24035, "mkt": 320000, "liab": 74900, "rev": 157403},
            {"year": 2023, "assets": 76500, "ca": 26800, "cl": 26100, "re": 78200, "ebit": 21740, "mkt": 345000, "liab": 75100, "rev": 152669},
            {"year": 2024, "assets": 88500, "ca": 29500, "cl": 28900, "re": 82100, "ebit": 22400, "mkt": 395000, "liab": 84200, "rev": 155000}
        ]
    },
    {
        "ticker": "M",
        "name": "Macy's, Inc.",
        "sector": "Consumer Retail",
        "industry": "Department Stores",
        "history": [
            {"year": 2020, "assets": 15814, "ca": 6250, "cl": 5600, "re": 2400, "ebit": -4200, "mkt": 3500, "liab": 13400, "rev": 17346},
            {"year": 2021, "assets": 16980, "ca": 7120, "cl": 5890, "re": 3650, "ebit": 2180, "mkt": 7800, "liab": 13800, "rev": 24460},
            {"year": 2022, "assets": 16750, "ca": 6890, "cl": 5940, "re": 4480, "ebit": 1820, "mkt": 5900, "liab": 12600, "rev": 24442},
            {"year": 2023, "assets": 16210, "ca": 6450, "cl": 5710, "re": 4320, "ebit": 1050, "mkt": 5400, "liab": 12100, "rev": 23092},
            {"year": 2024, "assets": 15800, "ca": 6100, "cl": 5500, "re": 4100, "ebit": 780, "mkt": 4800, "liab": 11900, "rev": 22400}
        ]
    },
    {
        "ticker": "BBBY",
        "name": "Bed Bath & Beyond Inc. (Historical Case)",
        "sector": "Consumer Retail",
        "industry": "Home Furnishings (Chapter 11)",
        "history": [
            {"year": 2020, "assets": 6620, "ca": 2720, "cl": 2140, "re": 1420, "ebit": -610, "mkt": 2100, "liab": 5280, "rev": 9283},
            {"year": 2021, "assets": 5280, "ca": 2150, "cl": 2210, "re": 480, "ebit": -480, "mkt": 1500, "liab": 5120, "rev": 7868},
            {"year": 2022, "assets": 4401, "ca": 1680, "cl": 2410, "re": -1200, "ebit": -980, "mkt": 250, "liab": 5200, "rev": 5344},
            {"year": 2023, "assets": 3200, "ca": 920, "cl": 2850, "re": -3100, "ebit": -1450, "mkt": 45, "liab": 4900, "rev": 3800}
        ]
    },
    {
        "ticker": "GME",
        "name": "GameStop Corp.",
        "sector": "Consumer Retail",
        "industry": "Specialty Retail",
        "history": [
            {"year": 2020, "assets": 2707, "ca": 1680, "cl": 1820, "re": -310, "ebit": -238, "mkt": 1200, "liab": 2270, "rev": 5089},
            {"year": 2021, "assets": 3816, "ca": 2780, "cl": 1640, "re": -690, "ebit": -368, "mkt": 11500, "liab": 2210, "rev": 6011},
            {"year": 2022, "assets": 3113, "ca": 2350, "cl": 1580, "re": -995, "ebit": -313, "mkt": 5800, "liab": 1790, "rev": 5927},
            {"year": 2023, "assets": 3140, "ca": 2380, "cl": 1460, "re": -1010, "ebit": 18, "mkt": 5400, "liab": 1810, "rev": 5273},
            {"year": 2024, "assets": 4850, "ca": 4200, "cl": 1250, "re": -980, "ebit": 65, "mkt": 9200, "liab": 1520, "rev": 4600}
        ]
    }
]


def seed_database():
    """Seeds the SQLite database and generates sample CSV files."""
    init_db()
    all_rows = []

    for comp in SEED_COMPANIES:
        ticker = comp["ticker"]
        name = comp["name"]
        sector = comp["sector"]
        industry = comp["industry"]

        save_company(ticker, name, sector, industry)

        for rec in comp["history"]:
            year = rec["year"]
            ta = rec["assets"]
            ca = rec["ca"]
            cl = rec["cl"]
            re = rec["re"]
            ebit = rec["ebit"]
            mkt = rec["mkt"]
            tl = rec["liab"]
            rev = rec["rev"]

            save_financial_statement(
                ticker=ticker,
                year=year,
                total_assets=ta,
                current_assets=ca,
                current_liabilities=cl,
                retained_earnings=re,
                ebit=ebit,
                market_cap=mkt,
                total_liabilities=tl,
                total_revenue=rev
            )

            score_data = compute_z_score_components(
                total_assets=ta,
                current_assets=ca,
                current_liabilities=cl,
                retained_earnings=re,
                ebit=ebit,
                market_cap=mkt,
                total_liabilities=tl,
                total_revenue=rev
            )
            save_z_score_cache(ticker, year, score_data)

            all_rows.append({
                "Ticker": ticker,
                "Company Name": name,
                "Sector": sector,
                "Industry": industry,
                "Year": year,
                "Total Assets ($M)": ta,
                "Current Assets ($M)": ca,
                "Current Liabilities ($M)": cl,
                "Retained Earnings ($M)": re,
                "EBIT ($M)": ebit,
                "Market Cap ($M)": mkt,
                "Total Liabilities ($M)": tl,
                "Total Revenue ($M)": rev,
                "Altman Z-Score": score_data["z_score"],
                "Risk Zone": score_data["zone"]
            })

    # Save to CSV
    csv_dir = os.path.dirname(os.path.abspath(__file__))
    sample_df = pd.DataFrame(all_rows)
    sample_df.to_csv(os.path.join(csv_dir, "sample_companies.csv"), index=False)

    # Save Template CSV
    template_df = pd.DataFrame([
        {
            "Ticker": "SAMPLE",
            "Company Name": "Sample Corp",
            "Sector": "Technology",
            "Industry": "Enterprise Software",
            "Year": 2024,
            "Total Assets": 10000.0,
            "Current Assets": 4500.0,
            "Current Liabilities": 2000.0,
            "Retained Earnings": 3500.0,
            "EBIT": 1200.0,
            "Market Cap": 25000.0,
            "Total Liabilities": 4000.0,
            "Total Revenue": 8000.0
        }
    ])
    template_df.to_csv(os.path.join(csv_dir, "financial_template.csv"), index=False)
    print(f"Database seeded successfully with {len(SEED_COMPANIES)} companies and {len(all_rows)} financial records.")


if __name__ == "__main__":
    seed_database()
