#!/bin/bash
set -e

# Install WP-CLI
if ! command -v wp &> /dev/null; then
  curl -sO https://raw.githubusercontent.com/wp-cli/builds/gh-pages/phar/wp-cli.phar
  chmod +x wp-cli.phar
  mv wp-cli.phar /usr/local/bin/wp
fi

# Wait for MySQL via PHP (mysql client not available in this image)
echo "Waiting for MySQL..."
until php -r "
\$conn = @new mysqli('wp-db', 'wordpress', 'wordpress', 'wordpress');
if (\$conn->connect_error) { exit(1); }
\$conn->close();
" 2>/dev/null; do
  sleep 2
done
echo "MySQL is ready."

# Install WordPress if not already installed
if ! wp core is-installed --allow-root 2>/dev/null; then
  echo "Installing WordPress..."
  wp core install \
    --url="http://localhost:8080" \
    --title="Hapale Store" \
    --admin_user=admin \
    --admin_password=admin123 \
    --admin_email=admin@hapale.ir \
    --allow-root
fi

# Install & activate WooCommerce (compatible version for WP 6.6)
if ! wp plugin is-installed woocommerce --allow-root 2>/dev/null; then
  echo "Installing WooCommerce..."
  wp plugin install woocommerce --version=8.9.3 --activate --allow-root
fi

# Activate our plugin
if [ -d /var/www/html/wp-content/plugins/hapale-bot-commerce ]; then
  echo "Activating hapale-bot-commerce plugin..."
  wp plugin activate hapale-bot-commerce --allow-root 2>/dev/null || true
fi

# Ensure uploads directory exists with correct permissions
mkdir -p /var/www/html/wp-content/uploads/2026/07
chown -R www-data:www-data /var/www/html/wp-content/uploads
chmod -R 755 /var/www/html/wp-content/uploads

echo "Setup complete. Starting Apache..."

# Start Apache in foreground
exec apache2-foreground
