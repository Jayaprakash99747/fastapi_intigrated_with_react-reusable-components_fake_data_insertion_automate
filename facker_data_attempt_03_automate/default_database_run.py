import argparse
import inspect
import os
import sys
import time
import traceback
import json
import csv
from datetime import datetime
import pandas as pd  # For Excel and CSV

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import utilities (assuming they exist or will be created)
try:
    from faster_data_insert_utils import get_seed_count, get_total_count
except ImportError:
    print("⚠️ faster_data_insert_utils not found. Using default count.")
    def get_seed_count(default=10000):
        return default
    def get_total_count(engine, table_name):
        return 0

try:
    from database import create_database_if_not_exists, engine
except ImportError:
    print("⚠️ Database modules not found. DB output will be limited.")
    engine = None

SCRIPTS = [
    ("users.py", "seed_users"),
    ("categories.py", "seed_categories"),
    ("products.py", "seed_products"),
    ("product_images.py", "seed_product_images"),
    ("inventory.py", "seed_inventory"),
    ("coupons.py", "seed_coupons"),
    ("banners.py", "seed_banners"),
    # ("hero_sections.py", "seed_hero_sections"),
    ("refresh_tokens.py", "seed_refresh_tokens"),
    ("password_reset_codes.py", "seed_password_reset_codes"),
    ("orders.py", "seed_orders"),
    ("order_items.py", "seed_order_items"),
    ("payments.py", "seed_payments"),
    ("reviews.py", "seed_reviews"),
    ("cart_items.py", "seed_cart_items"),
    ("wishlist_items.py", "seed_wishlist_items"),
    ("notifications.py", "seed_notifications"),
]

def ensure_output_dir(output_format: str):
    """Create output directory for file-based formats"""
    if output_format in ["csv", "json", "excel"]:
        output_dir = f"seeded_data_{output_format}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        os.makedirs(output_dir, exist_ok=True)
        print(f"📁 Output directory created: {output_dir}")
        return output_dir
    return None

def save_to_csv(data, filename, output_dir):
    """Save list of dicts to CSV"""
    if not data:
        return
    filepath = os.path.join(output_dir, filename)
    df = pd.DataFrame(data)
    df.to_csv(filepath, index=False)
    print(f"💾 Saved {len(data):,} records to {filepath}")

def save_to_json(data, filename, output_dir):
    """Save list of dicts to JSON"""
    if not data:
        return
    filepath = os.path.join(output_dir, filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, default=str, ensure_ascii=False)
    print(f"💾 Saved {len(data):,} records to {filepath}")

def save_to_excel(data, filename, output_dir):
    """Save list of dicts to Excel"""
    if not data:
        return
    filepath = os.path.join(output_dir, filename)
    df = pd.DataFrame(data)
    df.to_excel(filepath, index=False, engine='openpyxl')
    print(f"💾 Saved {len(data):,} records to {filepath}")

def run_all(count: int = None, output_format: str = "db"):
    count = count if count is not None else get_seed_count(default=10000)
   
    print(f"🚀 Starting Dummy Data Seeding - Format: {output_format.upper()}\n")
    
    output_dir = ensure_output_dir(output_format)
    
    # === FIRST TIME SETUP: Create DB + Tables (only for DB format) ===
    if output_format == "db":
        print("🔧 First-time setup: Creating database and tables...")
        try:
            from database import create_database_if_not_exists
            from database_tables import create_all_tables_if_not_exists
            create_database_if_not_exists()
            create_all_tables_if_not_exists()
            print("✅ Database and tables are ready!\n")
        except Exception as e:
            print(f"⚠️ DB setup failed: {e}")
    
    start = time.time()
    results = []
    
    for script, func_name in SCRIPTS:
        script_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), script)
        if not os.path.exists(script_path):
            print(f"⚠️ {script} not found — skipping")
            results.append((script, "skipped"))
            continue
        
        print(f"🌱 Running {script}...")
        step_start = time.time()
        
        try:
            module = __import__(script[:-3])
            seed_func = getattr(module, func_name, None)
            if not seed_func:
                results.append((script, "no function"))
                continue
            
            # Get function signature to handle different parameters
            params = inspect.signature(seed_func).parameters
            data = None
            
            # Call seed function - assume it can return data for file formats
            if len(params) >= 2:
                # Try to pass output_format and see if function supports it
                try:
                    data = seed_func(count, output_format)
                except TypeError:
                    data = seed_func(count)
            elif len(params) == 1:
                data = seed_func(count)
            else:
                data = seed_func()
            
            elapsed = time.time() - step_start
            
            # Handle output based on format
            if output_format == "db":
                print(f"✅ {script} completed in {elapsed:.2f}s (DB insert)")
                results.append((script, f"ok ({elapsed:.2f}s)"))
            else:
                # For file formats, save the returned data
                table_name = script.replace(".py", "").replace("_", " ").title()
                filename_base = f"{script.replace('.py', '')}.{output_format}"
                
                if isinstance(data, list) and data:
                    if output_format == "csv":
                        save_to_csv(data, filename_base, output_dir)
                    elif output_format == "json":
                        save_to_json(data, filename_base, output_dir)
                    elif output_format == "excel":
                        save_to_excel(data, filename_base.replace('.excel', '.xlsx'), output_dir)
                    results.append((script, f"ok ({elapsed:.2f}s, {len(data):,} records)"))
                else:
                    print(f"⚠️ No data returned from {script} for file output")
                    results.append((script, "no data"))
            
        except Exception as e:
            print(f"❌ Error in {script}")
            traceback.print_exc()
            results.append((script, "FAILED"))
    
    total_time = time.time() - start
    
    # === FINAL SUMMARY ===
    print("=" * 80)
    print("FINAL SUMMARY")
    print("=" * 80)
    for script, status in results:
        table_name = script.replace(".py", "")
        print(f" {table_name:<25} : {status}")
    print("=" * 80)
    
    if output_format != "db" and output_dir:
        print(f"📂 All files saved to: {output_dir}")
        print("💡 You can download the folder or individual files.")
    
    print(f"🎉 All seeding completed in {total_time:.2f}s!")
    print("=" * 80)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Dummy Data Seeder with multiple output formats")
    parser.add_argument('--count', type=int, help='Records per table (default: 10000)')
    parser.add_argument('--format', choices=['db', 'csv', 'json', 'excel'], default='db',
                        help='Output format: db (database), csv, json, or excel')
   
    args = parser.parse_args()
    run_all(count=args.count, output_format=args.format)