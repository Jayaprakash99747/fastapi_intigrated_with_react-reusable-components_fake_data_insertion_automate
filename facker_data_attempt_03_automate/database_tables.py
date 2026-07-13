from database import engine
from sqlalchemy import text

def create_all_tables_if_not_exists():
    print("🛠️  Creating ALL tables with exact schema...")

    with engine.begin() as conn:
        # 1. users
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                username VARCHAR(100) NOT NULL,
                email VARCHAR(255) NOT NULL,
                password VARCHAR(255) NOT NULL,
                role VARCHAR(8) NOT NULL,
                phone VARCHAR(20),
                address TEXT,
                city VARCHAR(100),
                state VARCHAR(100),
                pincode VARCHAR(20),
                profile_image VARCHAR(500),
                google_id VARCHAR(255),
                provider VARCHAR(20),
                is_active BOOLEAN NOT NULL DEFAULT true,
                is_email_verified BOOLEAN NOT NULL DEFAULT false,
                last_login TIMESTAMP,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """))

        # 2. banners
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS banners (
                id SERIAL PRIMARY KEY,
                title VARCHAR(500) NOT NULL,
                description TEXT NOT NULL,
                primary_button_text VARCHAR(100),
                primary_button_url VARCHAR(1000),
                secondary_button_text VARCHAR(100),
                secondary_button_url VARCHAR(1000),
                card_title VARCHAR(255),
                card_description TEXT,
                background_image VARCHAR(1000),
                hero_image VARCHAR(1000),
                is_active BOOLEAN NOT NULL DEFAULT true,
                display_order INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                is_deleted BOOLEAN NOT NULL DEFAULT false,
                deleted_at TIMESTAMP
            );
        """))

        # 3. coupons
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS coupons (
                id SERIAL PRIMARY KEY,
                code VARCHAR(50) NOT NULL UNIQUE,
                discount_percent DOUBLE PRECISION NOT NULL,
                max_uses INTEGER NOT NULL DEFAULT 100,
                current_uses INTEGER NOT NULL DEFAULT 0,
                min_order_amount DOUBLE PRECISION NOT NULL DEFAULT 0,
                is_active BOOLEAN NOT NULL DEFAULT true,
                expiry_date TIMESTAMP NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """))

        # 4. refresh_tokens
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS refresh_tokens (
                id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                token VARCHAR(1000) NOT NULL,
                expires_at TIMESTAMP NOT NULL,
                is_revoked BOOLEAN NOT NULL DEFAULT false,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """))

        # 5. password_reset_codes
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS password_reset_codes (
                id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                reset_code VARCHAR(20) NOT NULL,
                expires_at TIMESTAMP NOT NULL,
                is_used BOOLEAN NOT NULL DEFAULT false,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """))

        # 6. categories
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS categories (
                id SERIAL PRIMARY KEY,
                name VARCHAR(100) NOT NULL UNIQUE,
                description TEXT,
                image_url VARCHAR(500),
                is_deleted BOOLEAN NOT NULL DEFAULT false,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """))

        # 7. products
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS products (
                id SERIAL PRIMARY KEY,
                category_id INTEGER NOT NULL REFERENCES categories(id),
                name VARCHAR(200) NOT NULL,
                description TEXT,
                brand VARCHAR(100),
                sku VARCHAR(100),
                price DOUBLE PRECISION NOT NULL,
                discount_percent DOUBLE PRECISION NOT NULL DEFAULT 0,
                gst_percent DOUBLE PRECISION NOT NULL DEFAULT 18,
                rating DOUBLE PRECISION NOT NULL DEFAULT 0,
                stock_quantity INTEGER NOT NULL DEFAULT 0,
                is_available BOOLEAN NOT NULL DEFAULT true,
                is_featured BOOLEAN NOT NULL DEFAULT false,
                is_deleted BOOLEAN NOT NULL DEFAULT false,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """))

        # 8. orders
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS orders (
                id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                order_number VARCHAR(50) NOT NULL UNIQUE,
                status VARCHAR(10) NOT NULL DEFAULT 'pending',
                total_amount DOUBLE PRECISION NOT NULL,
                tax_amount DOUBLE PRECISION NOT NULL DEFAULT 0,
                discount_amount DOUBLE PRECISION NOT NULL DEFAULT 0,
                shipping_address TEXT NOT NULL,
                tracking_number VARCHAR(100),
                notes TEXT,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """))

        # 9. notifications
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS notifications (
                id SERIAL PRIMARY KEY,
                recipient_id INTEGER REFERENCES users(id),
                actor_id INTEGER REFERENCES users(id),
                type VARCHAR(15) NOT NULL,
                title VARCHAR(255) NOT NULL,
                message TEXT,
                meta JSON,
                is_read BOOLEAN NOT NULL DEFAULT false,
                is_broadcast BOOLEAN NOT NULL DEFAULT false,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                read_at TIMESTAMP
            );
        """))

        # 10. product_images
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS product_images (
                id SERIAL PRIMARY KEY,
                product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
                image_url VARCHAR(500) NOT NULL,
                is_primary BOOLEAN NOT NULL DEFAULT false,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """))

        # 11. order_items
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS order_items (
                id SERIAL PRIMARY KEY,
                order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
                product_id INTEGER NOT NULL REFERENCES products(id),
                quantity INTEGER NOT NULL,
                unit_price DOUBLE PRECISION NOT NULL,
                discount_amount DOUBLE PRECISION NOT NULL DEFAULT 0,
                tax_amount DOUBLE PRECISION NOT NULL DEFAULT 0,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """))

        # 12. payments
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS payments (
                id SERIAL PRIMARY KEY,
                order_id INTEGER NOT NULL REFERENCES orders(id),
                provider VARCHAR(8) NOT NULL,
                amount DOUBLE PRECISION NOT NULL,
                currency VARCHAR(10) NOT NULL DEFAULT 'INR',
                status VARCHAR(8) NOT NULL DEFAULT 'pending',
                provider_order_id VARCHAR(255),
                provider_payment_id VARCHAR(255),
                provider_signature VARCHAR(1000),
                stripe_payment_intent_id VARCHAR(255),
                stripe_customer_id VARCHAR(255),
                stripe_charge_id VARCHAR(255),
                refund_id VARCHAR(255),
                refunded_amount DOUBLE PRECISION NOT NULL DEFAULT 0,
                refund_reason TEXT,
                refunded_at TIMESTAMP,
                failure_reason TEXT,
                webhook_received BOOLEAN NOT NULL DEFAULT false,
                webhook_payload TEXT,
                paid_at TIMESTAMP,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """))

        # 13. reviews
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS reviews (
                id SERIAL PRIMARY KEY,
                product_id INTEGER NOT NULL REFERENCES products(id),
                user_id INTEGER NOT NULL REFERENCES users(id),
                rating INTEGER NOT NULL,
                comment TEXT,
                is_verified_purchase BOOLEAN NOT NULL DEFAULT false,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """))

        # 14. inventory
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS inventory (
                id SERIAL PRIMARY KEY,
                product_id INTEGER NOT NULL REFERENCES products(id),
                stock_in INTEGER NOT NULL DEFAULT 0,
                stock_out INTEGER NOT NULL DEFAULT 0,
                available_stock INTEGER NOT NULL DEFAULT 0,
                reorder_level INTEGER NOT NULL DEFAULT 10,
                last_updated TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """))

        # 15. cart_items
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS cart_items (
                id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                product_id INTEGER NOT NULL REFERENCES products(id),
                quantity INTEGER NOT NULL DEFAULT 1
            );
        """))

        # 16. wishlist_items
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS wishlist_items (
                id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id),
                product_id INTEGER NOT NULL REFERENCES products(id)
            );
        """))

        print("✅ ALL 16 tables created successfully!")

if __name__=="__main__":
    create_all_tables_if_not_exists()