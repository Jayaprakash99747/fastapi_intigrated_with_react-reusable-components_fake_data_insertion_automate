# # ------------------------------------------------------------------------
#                 # ---------mixed all formates each run ---------------
# # -----------------------------------------------------------------------
import argparse
import inspect
import os
import sys
import time
import traceback
import pandas as pd
import json

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from faster_data_insert_utils import get_seed_count
from database import create_database_if_not_exists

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

def get_output_dir(output_format: str):
    """Persistent folder per format"""
    base_dir = "seeded_output"
    format_dir = os.path.join(base_dir, output_format)
    os.makedirs(format_dir, exist_ok=True)
    print(f"📁 Using persistent folder: {format_dir}/")
    return format_dir

def save_data(data, table_name, output_format, output_dir):
    if not data or not isinstance(data, list):
        return False
    
    ext = "xlsx" if output_format == "excel" else output_format
    filename = f"{table_name}.{ext}"
    filepath = os.path.join(output_dir, filename)
    
    try:
        if output_format == "csv":
            pd.DataFrame(data).to_csv(filepath, index=False)
        elif output_format == "json":
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str)
        elif output_format == "excel":
            pd.DataFrame(data).to_excel(filepath, index=False)
        
        print(f"   ✅ {len(data):,} records → {filename}")
        return True
    except Exception as e:
        print(f"   ❌ Failed saving {filename}: {e}")
        return False


def run_all(count=None, output_format="db"):

    count = count if count is not None else get_seed_count(default=10000)

    # Tell every seeder which output mode to use
    os.environ["SEED_OUTPUT"] = output_format

    print("=" * 80)
    print(f"OUTPUT MODE : {output_format.upper()}")
    print("=" * 80)

    # Create database only if DB mode
    if output_format == "db":
        print("Creating database and tables...")

        from database_tables import create_all_tables_if_not_exists

        create_database_if_not_exists()
        create_all_tables_if_not_exists()

        print("Database Ready\n")

    start = time.time()

    results = []

    for script, func_name in SCRIPTS:

        script_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            script,
        )

        if not os.path.exists(script_path):

            print(f"{script} not found")

            results.append((script, "Skipped"))

            continue

        print(f"Running {script}")

        try:

            module = __import__(script[:-3])

            seed_function = getattr(module, func_name)

            params = inspect.signature(seed_function).parameters

            if len(params) == 0:

                seed_function()

            elif len(params) == 1:

                seed_function(count)

            else:

                seed_function(count, output_format)

            results.append((script, "Completed"))

        except Exception:

            traceback.print_exc()

            results.append((script, "FAILED"))

    total = time.time() - start

    print("\n")
    print("=" * 80)
    print("SUMMARY")
    print("=" * 80)

    for script, status in results:

        print(f"{script:<30} {status}")

    print("=" * 80)
    print(f"Completed in {total:.2f} seconds")
    print("=" * 80)


if __name__ == "__main__":
    print("=" * 50)
    print("Dummy Data Generator")
    print("=" * 50)

    print("\nChoose Output Format")
    print("1. Database")
    print("2. CSV")
    print("3. JSON")
    print("4. Excel")

    while True:

        choice = input("\nEnter your choice (1-4): ").strip()

        mapping = {
            "1": "db",
            "2": "csv",
            "3": "json",
            "4": "excel",
        }

        if choice in mapping:
            output_format = mapping[choice]
            break

        print("Invalid choice. Please enter 1, 2, 3 or 4.")

    default_count = get_seed_count(default=10000)

    count_input = input(
        f"Enter number of records per table (default {default_count}): "
    ).strip()

    if count_input == "":
        count = default_count
    else:
        try:
            count = int(count_input)
        except ValueError:
            print("Invalid number. Using default.")
            count = default_count

    run_all(
        count=count,
        output_format=output_format,
    )




















# -----------------------------------------------------------------------------------------
                # --------- ever run create new folder --------------
# -----------------------------------------------------------------------------------------

# import argparse
# import inspect
# import os
# import sys
# import time
# import traceback
# import json
# from datetime import datetime
# import pandas as pd

# sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# # Fallback utilities
# try:
#     from faster_data_insert_utils import get_seed_count
# except ImportError:
#     def get_seed_count(default=10000): 
#         return default

# SCRIPTS = [
#     ("users.py", "seed_users"),
#     ("categories.py", "seed_categories"),
#     ("products.py", "seed_products"),
#     ("product_images.py", "seed_product_images"),
#     ("inventory.py", "seed_inventory"),
#     ("coupons.py", "seed_coupons"),
#     ("banners.py", "seed_banners"),
#     ("refresh_tokens.py", "seed_refresh_tokens"),
#     ("password_reset_codes.py", "seed_password_reset_codes"),
#     ("orders.py", "seed_orders"),
#     ("order_items.py", "seed_order_items"),
#     ("payments.py", "seed_payments"),
#     ("reviews.py", "seed_reviews"),
#     ("cart_items.py", "seed_cart_items"),
#     ("wishlist_items.py", "seed_wishlist_items"),
#     ("notifications.py", "seed_notifications"),
# ]

# def get_output_dir(output_format: str):
#     """Create clean separate folder for each run"""
#     timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
#     output_dir = f"seeded_data_{output_format}_{timestamp}"
#     os.makedirs(output_dir, exist_ok=True)
#     print(f"📁 Output Folder Created: {output_dir}/")
#     return output_dir

# def save_data(data, table_name, output_format, output_dir):
#     if not data or not isinstance(data, list):
#         return False
    
#     ext = "xlsx" if output_format == "excel" else output_format
#     filename = f"{table_name}.{ext}"
#     filepath = os.path.join(output_dir, filename)
    
#     try:
#         if output_format == "csv":
#             pd.DataFrame(data).to_csv(filepath, index=False)
#         elif output_format == "json":
#             with open(filepath, 'w', encoding='utf-8') as f:
#                 json.dump(data, f, indent=2, default=str, ensure_ascii=False)
#         elif output_format == "excel":
#             pd.DataFrame(data).to_excel(filepath, index=False, engine='openpyxl')
        
#         print(f"   ✅ {len(data):,} records → {filename}")
#         return True
#     except Exception as e:
#         print(f"   ❌ Failed to save {filename}: {e}")
#         return False

# def run_all(count: int = None, output_format: str = "db"):
#     count = count if count is not None else get_seed_count(default=10000)
   
#     print(f"🚀 Starting Dummy Data Seeding - Format: {output_format.upper()}\n")
    
#     output_dir = None
#     if output_format != "db":
#         output_dir = get_output_dir(output_format)
    
#     # DB Setup only for database format
#     if output_format == "db":
#         print("🔧 Setting up database...")
#         try:
#             from database import create_database_if_not_exists
#             from database_tables import create_all_tables_if_not_exists
#             create_database_if_not_exists()
#             create_all_tables_if_not_exists()
#             print("✅ Database ready!\n")
#         except Exception as e:
#             print(f"⚠️ DB setup warning: {e}\n")
    
#     start = time.time()
#     results = []
    
#     for script, func_name in SCRIPTS:
#         script_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), script)
#         if not os.path.exists(script_path):
#             print(f"⚠️ {script} not found — skipping")
#             results.append((script, "skipped"))
#             continue
        
#         print(f"🌱 Running {script}...")
#         step_start = time.time()
        
#         try:
#             module = __import__(script[:-3])
#             seed_func = getattr(module, func_name, None)
#             if not seed_func:
#                 results.append((script, "no function"))
#                 continue

#             # Call the seed function
#             params = inspect.signature(seed_func).parameters
#             if len(params) >= 2:
#                 data = seed_func(count, output_format)
#             elif len(params) == 1:
#                 data = seed_func(count)
#             else:
#                 data = seed_func()

#             elapsed = time.time() - step_start
#             table_name = script.replace(".py", "")

#             if output_format == "db":
#                 print(f"✅ {script} completed in {elapsed:.2f}s")
#                 results.append((script, f"ok ({elapsed:.2f}s)"))
#             else:
#                 if isinstance(data, list) and len(data) > 0:
#                     success = save_data(data, table_name, output_format, output_dir)
#                     results.append((script, f"ok ({elapsed:.2f}s, {len(data):,} records)"))
#                 else:
#                     results.append((script, "no data returned"))
                    
#         except Exception as e:
#             print(f"❌ Error in {script}")
#             traceback.print_exc()
#             results.append((script, "FAILED"))
    
#     total_time = time.time() - start
    
#     print("\n" + "="*90)
#     print("FINAL SUMMARY")
#     print("="*90)
#     for script, status in results:
#         print(f" {script.replace('.py',''):<28} : {status}")
#     print("="*90)
    
#     if output_dir:
#         print(f"📂 All files saved in folder: **{output_dir}**")
#         print("   You can now download this folder.")
    
#     print(f"🎉 Total Time: {total_time:.2f} seconds")
#     print("="*90)

# if __name__ == "__main__":
#     print("=" * 50)
#     print("Dummy Data Generator")
#     print("=" * 50)

#     print("\nChoose Output Format")
#     print("1. Database")
#     print("2. CSV")
#     print("3. JSON")
#     print("4. Excel")

#     while True:

#         choice = input("\nEnter your choice (1-4): ").strip()

#         mapping = {
#             "1": "db",
#             "2": "csv",
#             "3": "json",
#             "4": "excel",
#         }

#         if choice in mapping:
#             output_format = mapping[choice]
#             break

#         print("Invalid choice. Please enter 1, 2, 3 or 4.")

#     default_count = get_seed_count(default=10000)

#     count_input = input(
#         f"Enter number of records per table (default {default_count}): "
#     ).strip()

#     if count_input == "":
#         count = default_count
#     else:
#         try:
#             count = int(count_input)
#         except ValueError:
#             print("Invalid number. Using default.")
#             count = default_count

#     run_all(
#         count=count,
#         output_format=output_format,
#     )


