"""
Centralized Faker instance for all seeders.
This ensures consistent and reproducible fake data across all files.
"""

from faker import Faker

# Create faker instance
fake = Faker()

# Set seed for reproducible results (same data every time you run)
Faker.seed(42)

# Optional: You can add custom providers here if needed in future