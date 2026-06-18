import os
import sys
import pandas as pd
import requests
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

# Load environment variables
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    print("Error: DATABASE_URL not found in environment variables or .env file.")
    sys.exit(1)

# Ensure DATABASE_URL uses synchronous driver (postgresql:// or postgresql+psycopg2://) for pandas
if DATABASE_URL.startswith("postgresql+asyncpg://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://", 1)
elif DATABASE_URL.startswith("postgresql://"):
    pass
else:
    # If using standard postgres schema
    DATABASE_URL = DATABASE_URL

# Define tables and their columns in order as they appear in Microsoft OLTP CSVs (without headers)
TABLE_COLUMNS = {
    "ProductCategory": ["ProductCategoryID", "Name", "rowguid", "ModifiedDate"],
    "Customer": ["CustomerID", "PersonID", "StoreID", "TerritoryID", "AccountNumber", "rowguid", "ModifiedDate"],
    "Product": [
        "ProductID", "Name", "ProductNumber", "MakeFlag", "FinishedGoodsFlag", "Color",
        "SafetyStockLevel", "ReorderPoint", "StandardCost", "ListPrice", "Size",
        "SizeUnitMeasureCode", "WeightUnitMeasureCode", "Weight", "DaysToManufacture",
        "ProductLine", "Class", "Style", "ProductSubcategoryID", "ProductModelID",
        "SellStartDate", "SellEndDate", "DiscontinuedDate", "rowguid", "ModifiedDate"
    ],
    "SalesTerritory": [
        "TerritoryID", "Name", "CountryRegionCode", "Group", "SalesYTD",
        "SalesLastYear", "CostYTD", "CostLastYear", "rowguid", "ModifiedDate"
    ],
    "Employee": [
        "BusinessEntityID", "NationalIDNumber", "LoginID", "OrganizationNode", "OrganizationLevel",
        "JobTitle", "BirthDate", "MaritalStatus", "Gender", "HireDate", "SalariedFlag",
        "VacationHours", "SickLeaveHours", "CurrentFlag", "rowguid", "ModifiedDate"
    ],
    "SalesOrderHeader": [
        "SalesOrderID", "RevisionNumber", "OrderDate", "DueDate", "ShipDate", "Status",
        "OnlineOrderFlag", "SalesOrderNumber", "PurchaseOrderNumber", "AccountNumber",
        "CustomerID", "SalesPersonID", "TerritoryID", "BillToAddressID", "ShipToAddressID",
        "ShipMethodID", "CreditCardID", "CreditCardApprovalCode", "CurrencyRateID",
        "SubTotal", "TaxAmt", "Freight", "TotalDue", "Comment", "rowguid", "ModifiedDate"
    ],
    "SalesOrderDetail": [
        "SalesOrderID", "SalesOrderDetailID", "CarrierTrackingNumber", "OrderQty",
        "ProductID", "SpecialOfferID", "UnitPrice", "UnitPriceDiscount", "LineTotal",
        "rowguid", "ModifiedDate"
    ]
}

COLUMN_DESCRIPTIONS = {
    "Customer": {
        "CustomerID": "Unique identifier for each customer.",
        "PersonID": "Foreign key to Person table, representing the customer's personal details.",
        "StoreID": "Foreign key to Store table, indicating the store associated with the customer.",
        "TerritoryID": "Foreign key to SalesTerritory table, identifying the customer's region.",
        "AccountNumber": "Unique customer account number.",
        "rowguid": "ROWGUIDCOL number uniquely identifying the record.",
        "ModifiedDate": "Date and time the record was last updated."
    },
    "ProductCategory": {
        "ProductCategoryID": "Unique identifier for each product category.",
        "Name": "Name of the product category.",
        "rowguid": "ROWGUIDCOL number uniquely identifying the record.",
        "ModifiedDate": "Date and time the record was last updated."
    },
    "Product": {
        "ProductID": "Unique identifier for each product.",
        "Name": "Name of the product.",
        "ProductNumber": "Unique product identification number.",
        "MakeFlag": "Flag indicating if product is manufactured in-house (1) or purchased (0).",
        "FinishedGoodsFlag": "Flag indicating if product is sellable (1) or is a component (0).",
        "Color": "Product color.",
        "SafetyStockLevel": "Minimum inventory quantity before reordering.",
        "ReorderPoint": "Inventory level that triggers a reorder.",
        "StandardCost": "Standard cost of manufacturing or purchasing the product.",
        "ListPrice": "Selling price of the product.",
        "Size": "Product size.",
        "SizeUnitMeasureCode": "Unit of measure for the Size column.",
        "WeightUnitMeasureCode": "Unit of measure for the Weight column.",
        "Weight": "Product weight.",
        "DaysToManufacture": "Number of days required to manufacture the product.",
        "ProductLine": "Product line classification code.",
        "Class": "Product class (High, Medium, Low).",
        "Style": "Product style (Womens, Mens, Universal).",
        "ProductSubcategoryID": "Foreign key linking the product to a subcategory.",
        "ProductModelID": "Foreign key linking the product to a product model.",
        "SellStartDate": "Date the product was available for sale.",
        "SellEndDate": "Date the product was no longer available for sale.",
        "DiscontinuedDate": "Date the product was discontinued.",
        "rowguid": "ROWGUIDCOL number uniquely identifying the record.",
        "ModifiedDate": "Date and time the record was last updated."
    },
    "SalesTerritory": {
        "TerritoryID": "Unique identifier for each sales territory.",
        "Name": "Name of the sales territory.",
        "CountryRegionCode": "Country or region code associated with the territory.",
        "Group": "Sales region group (e.g., North America, Europe).",
        "SalesYTD": "Sales volume year-to-date.",
        "SalesLastYear": "Sales volume for the previous year.",
        "CostYTD": "Cost of sales year-to-date.",
        "CostLastYear": "Cost of sales for the previous year.",
        "rowguid": "ROWGUIDCOL number uniquely identifying the record.",
        "ModifiedDate": "Date and time the record was last updated."
    },
    "Employee": {
        "BusinessEntityID": "Unique identifier for each employee.",
        "NationalIDNumber": "National identification number (SSN, etc.).",
        "LoginID": "Network login identification.",
        "OrganizationNode": "Hierarchical organization structure node.",
        "OrganizationLevel": "Level in the organization hierarchy.",
        "JobTitle": "Title of the employee's job.",
        "BirthDate": "Date of birth.",
        "MaritalStatus": "Marital status (M = Married, S = Single).",
        "Gender": "Gender (M = Male, F = Female).",
        "HireDate": "Date hired.",
        "SalariedFlag": "Flag indicating if the employee is salaried (1) or hourly (0).",
        "VacationHours": "Number of vacation hours available.",
        "SickLeaveHours": "Number of sick leave hours available.",
        "CurrentFlag": "Flag indicating if the employee is currently active (1) or inactive (0).",
        "rowguid": "ROWGUIDCOL number uniquely identifying the record.",
        "ModifiedDate": "Date and time the record was last updated."
    },
    "SalesOrderHeader": {
        "SalesOrderID": "Unique identifier for each sales order.",
        "RevisionNumber": "Revision number of the sales order.",
        "OrderDate": "Date the order was placed.",
        "DueDate": "Date the order is due.",
        "ShipDate": "Date the order was shipped.",
        "Status": "Order status (1 = In process, 2 = Approved, etc.).",
        "OnlineOrderFlag": "Flag indicating if order was placed online (1) or by salesperson (0).",
        "SalesOrderNumber": "Unique sales order number.",
        "PurchaseOrderNumber": "Purchase order number from customer.",
        "AccountNumber": "Customer account number.",
        "CustomerID": "Foreign key to Customer table.",
        "SalesPersonID": "Foreign key to Employee table.",
        "TerritoryID": "Foreign key to SalesTerritory table.",
        "BillToAddressID": "Foreign key for billing address.",
        "ShipToAddressID": "Foreign key for shipping address.",
        "ShipMethodID": "Foreign key for shipping method.",
        "CreditCardID": "Foreign key for credit card details.",
        "CreditCardApprovalCode": "Approval code from credit card provider.",
        "CurrencyRateID": "Foreign key for currency exchange rate.",
        "SubTotal": "Sales order subtotal before taxes and freight.",
        "TaxAmt": "Tax amount applied to the order.",
        "Freight": "Freight cost applied to the order.",
        "TotalDue": "Total amount due (SubTotal + TaxAmt + Freight).",
        "Comment": "Comments or notes about the sales order.",
        "rowguid": "ROWGUIDCOL number uniquely identifying the record.",
        "ModifiedDate": "Date and time the record was last updated."
    },
    "SalesOrderDetail": {
        "SalesOrderID": "Foreign key linking to SalesOrderHeader.",
        "SalesOrderDetailID": "Unique identifier for each detail line item.",
        "CarrierTrackingNumber": "Tracking number from shipper.",
        "OrderQty": "Quantity of products ordered.",
        "ProductID": "Foreign key to Product table.",
        "SpecialOfferID": "Foreign key to SpecialOffer table.",
        "UnitPrice": "Selling price per unit.",
        "UnitPriceDiscount": "Discount applied per unit.",
        "LineTotal": "Calculated total for the line item (UnitPrice * OrderQty * (1 - Discount)).",
        "rowguid": "ROWGUIDCOL number uniquely identifying the record.",
        "ModifiedDate": "Date and time the record was last updated."
    }
}

GITHUB_BASE_URL = "https://raw.githubusercontent.com/microsoft/sql-server-samples/master/samples/databases/adventure-works/oltp-install-script/"
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "adventureworks"

def download_file(filename: str) -> Path:
    """Downloads a file from GitHub if it does not already exist locally."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    local_path = DATA_DIR / filename
    if local_path.exists():
        print(f"Using local cached copy of {filename}")
        return local_path

    url = f"{GITHUB_BASE_URL}{filename}"
    print(f"Downloading {filename} from GitHub...")
    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        local_path.write_bytes(response.content)
        print(f"Successfully downloaded {filename}")
        return local_path
    except Exception as e:
        print(f"Warning: Failed to download {filename}: {e}")
        return None

def generate_mock_df(table_name: str, columns: list) -> pd.DataFrame:
    """Generates simple mock data in case GitHub/Kaggle downloads fail."""
    print(f"Generating fallback mock data for {table_name}...")
    mock_data = []
    
    # Simple row templates
    if table_name == "ProductCategory":
        mock_data = [
            [1, "Bikes", "cfbdae30-d581-437b-87d5-e02d1631ee7b", "2026-01-01"],
            [2, "Components", "cfbdae30-d581-437b-87d5-e02d1631ee7c", "2026-01-01"],
            [3, "Clothing", "cfbdae30-d581-437b-87d5-e02d1631ee7d", "2026-01-01"],
            [4, "Accessories", "cfbdae30-d581-437b-87d5-e02d1631ee7e", "2026-01-01"]
        ]
    elif table_name == "Customer":
        mock_data = [
            [1, 291, None, 1, "AW00000001", "cfbdae30-d581-437b-87d5-e02d1631ee80", "2026-01-01"],
            [2, 293, None, 1, "AW00000002", "cfbdae30-d581-437b-87d5-e02d1631ee81", "2026-01-01"],
            [3, 295, None, 4, "AW00000003", "cfbdae30-d581-437b-87d5-e02d1631ee82", "2026-01-01"]
        ]
    elif table_name == "Product":
        mock_data = [
            [1, "Mountain Bike", "BK-M18B-42", 1, 1, "Black", 100, 75, 500.0, 999.99, "42", "CM", "LB", 25.0, 1, "M", "H", "U", 1, 1, "2026-01-01", None, None, "cfbdae30-d581-437b-87d5-e02d1631ee83", "2026-01-01"],
            [2, "Road Bike", "BK-R19B-44", 1, 1, "Red", 100, 75, 450.0, 899.99, "44", "CM", "LB", 20.0, 1, "R", "H", "U", 2, 2, "2026-01-01", None, None, "cfbdae30-d581-437b-87d5-e02d1631ee84", "2026-01-01"]
        ]
    elif table_name == "SalesTerritory":
        mock_data = [
            [1, "Northwest", "US", "North America", 1000000.0, 950000.0, 400000.0, 380000.0, "cfbdae30-d581-437b-87d5-e02d1631ee85", "2026-01-01"],
            [4, "Southwest", "US", "North America", 1200000.0, 1100000.0, 500000.0, 480000.0, "cfbdae30-d581-437b-87d5-e02d1631ee86", "2026-01-01"]
        ]
    elif table_name == "Employee":
        mock_data = [
            [274, "123456789", "adventure-works\stephen0", "0x", 1, "Sales Representative", "1980-01-01", "M", "M", "2010-01-01", 1, 40, 20, 1, "cfbdae30-d581-437b-87d5-e02d1631ee87", "2026-01-01"]
        ]
    elif table_name == "SalesOrderHeader":
        mock_data = [
            [43659, 8, "2026-01-01", "2026-01-12", "2026-01-08", 5, 0, "SO43659", "PO12345", "10-4020-000001", 1, 274, 1, 1, 1, 5, None, None, None, 1000.0, 80.0, 25.0, 1105.0, None, "cfbdae30-d581-437b-87d5-e02d1631ee88", "2026-01-01"]
        ]
    elif table_name == "SalesOrderDetail":
        mock_data = [
            [43659, 1, "4A82-4C3A-AD", 1, 1, 1, 999.99, 0.0, 999.99, "cfbdae30-d581-437b-87d5-e02d1631ee89", "2026-01-01"]
        ]
    else:
        # Default empty row
        mock_data = [[None] * len(columns)]

    return pd.DataFrame(mock_data, columns=columns)

def load_data():
    print("Initializing SQLAlchemy database engine...")
    engine = create_engine(DATABASE_URL)
    
    # Check connections
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("Connected to database successfully.")
    except Exception as e:
        print(f"Database connection failed: {e}")
        print("\nPlease ensure your local database is running or your SUPABASE_DB_URL/DATABASE_URL is active.")
        sys.exit(1)

    # Make sure schema_cache table exists
    with engine.connect() as conn:
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS schema_cache (
                id SERIAL PRIMARY KEY,
                table_name VARCHAR(100),
                column_name VARCHAR(100),
                data_type VARCHAR(100),
                description TEXT
            )
        """))
        conn.commit()

    loaded_counts = {}
    schema_cache_rows = []

    for table_name, columns in TABLE_COLUMNS.items():
        csv_filename = f"{table_name}.csv"
        csv_path = download_file(csv_filename)
        
        df = None
        if csv_path:
            try:
                # Microsoft OLTP CSVs are tab-delimited, do not have headers, and are often UTF-16LE or UTF-8 encoded
                # We try standard parsing configurations
                for encoding in ['utf-16', 'utf-8', 'latin1']:
                    try:
                        df = pd.read_csv(csv_path, sep='\t', names=columns, header=None, encoding=encoding)
                        if not df.empty and df.shape[1] == len(columns):
                            print(f"Parsed {csv_filename} successfully with {encoding} encoding and tab delimiter.")
                            break
                    except Exception:
                        continue
                
                # If tab separation failed or got wrong column count, try comma separation
                if df is None or df.shape[1] != len(columns):
                    for encoding in ['utf-8', 'latin1', 'utf-16']:
                        try:
                            df = pd.read_csv(csv_path, sep=',', names=columns, header=None, encoding=encoding)
                            if not df.empty and df.shape[1] == len(columns):
                                print(f"Parsed {csv_filename} successfully with {encoding} encoding and comma delimiter.")
                                break
                        except Exception:
                            continue
            except Exception as e:
                print(f"Error parsing CSV file {csv_filename}: {e}")

        # Fallback to Mock Data if download failed or parser could not resolve columns correctly
        if df is None or df.empty:
            print(f"\n--- FALLBACK INSTRUCTIONS FOR {table_name} ---")
            print(f"If you prefer to load the official AdventureWorks dataset:")
            print(f"1. Download AdventureWorks CSV files from Kaggle (or clone the Microsoft sql-server-samples repo).")
            print(f"2. Place the file '{csv_filename}' into the directory: {DATA_DIR}")
            print(f"3. Run this script again.")
            print("------------------------------------------\n")
            df = generate_mock_df(table_name, columns)

        # Write data to Postgres using pandas to_sql
        print(f"Writing {table_name} to database ({len(df)} rows)...")
        df.to_sql(table_name.lower(), con=engine, if_exists="replace", index=False)
        loaded_counts[table_name] = len(df)

        # Collect column metadata for schema_cache
        for col in columns:
            desc = COLUMN_DESCRIPTIONS.get(table_name, {}).get(col, f"Information about the {col} column in the {table_name} table.")
            # Map pandas dtype to user-friendly database type string
            pd_type = str(df[col].dtype)
            if 'int' in pd_type:
                db_type = 'INTEGER'
            elif 'float' in pd_type:
                db_type = 'NUMERIC'
            elif 'datetime' in pd_type or 'date' in col:
                db_type = 'TIMESTAMP'
            else:
                db_type = 'VARCHAR/TEXT'
            
            schema_cache_rows.append({
                "table_name": table_name.lower(),
                "column_name": col,
                "data_type": db_type,
                "description": desc
            })

    # Clear old schema cache and save new records
    print("\nUpdating schema_cache...")
    with engine.connect() as conn:
        conn.execute(text("DELETE FROM schema_cache WHERE table_name IN :tables"), {
            "tables": tuple(t.lower() for t in TABLE_COLUMNS.keys())
        })
        for row in schema_cache_rows:
            conn.execute(text("""
                INSERT INTO schema_cache (table_name, column_name, data_type, description)
                VALUES (:table_name, :column_name, :data_type, :description)
            """), row)
        conn.commit()

    # Verify and print row counts
    print("\n--- DATA LOADING COMPLETE ---")
    print("Table Name (PostgreSQL) -> Row Count")
    print("-----------------------------------")
    for table_name, count in loaded_counts.items():
        print(f"{table_name.lower()}: {count} rows")
    
    # Query database directly to confirm row counts
    print("\nVerifying database storage:")
    with engine.connect() as conn:
        for table_name in TABLE_COLUMNS.keys():
            res = conn.execute(text(f"SELECT COUNT(*) FROM {table_name.lower()}"))
            db_count = res.scalar()
            print(f" - {table_name.lower()}: verified {db_count} rows in DB")
        
        cache_count = conn.execute(text("SELECT COUNT(*) FROM schema_cache")).scalar()
        print(f" - schema_cache: verified {cache_count} entries in DB")

if __name__ == "__main__":
    load_data()
