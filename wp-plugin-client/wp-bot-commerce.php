<?php
/**
 * Plugin Name: Bot Commerce for WooCommerce
 * Description: Lightweight WooCommerce plugin connecting merchant stores to the Hapale bot commerce platform. Supports Bale payment gateway (free tier) and multi-platform integration (pro tier).
 * Version: 1.0.0
 * Requires at least: 6.0
 * Requires PHP: 8.1
 * Author: Hapale Team
 * License: Proprietary
 * Text Domain: bot-commerce
 * Domain Path: /languages
 *
 * @package BotCommerce
 */

defined('ABSPATH') || exit;

define('BOT_COMMERCE_VERSION', '1.0.0');
define('BOT_COMMERCE_PLUGIN_FILE', __FILE__);
define('BOT_COMMERCE_PLUGIN_DIR', plugin_dir_path(__FILE__));
define('BOT_COMMERCE_PLUGIN_URL', plugin_dir_url(__FILE__));

function bot_commerce_load_textdomain(): void
{
    load_plugin_textdomain('bot-commerce', false, dirname(plugin_basename(__FILE__)) . '/languages');
}
add_action('init', 'bot_commerce_load_textdomain');

function bot_commerce_check_dependencies(): bool
{
    if (!class_exists('WooCommerce')) {
        add_action('admin_notices', function () {
            echo '<div class="error"><p><strong>Bot Commerce</strong> requires WooCommerce to be installed and active.</p></div>';
        });
        return false;
    }
    return true;
}

function bot_commerce_get_mode(): string
{
    return get_option('bot_commerce_mode', 'free');
}

function bot_commerce_init(): void
{
    if (!bot_commerce_check_dependencies()) {
        return;
    }

    require_once BOT_COMMERCE_PLUGIN_DIR . 'includes/Gateways/class-bale-gateway.php';
    require_once BOT_COMMERCE_PLUGIN_DIR . 'includes/Gateways/class-telegram-gateway.php';
    require_once BOT_COMMERCE_PLUGIN_DIR . 'includes/Gateways/class-eitaa-gateway.php';
    require_once BOT_COMMERCE_PLUGIN_DIR . 'includes/Gateways/class-rubika-gateway.php';

    if (bot_commerce_get_mode() === 'pro') {
        require_once BOT_COMMERCE_PLUGIN_DIR . 'includes/API/class-rest-client.php';
        require_once BOT_COMMERCE_PLUGIN_DIR . 'includes/License/class-license-checker.php';
        require_once BOT_COMMERCE_PLUGIN_DIR . 'includes/Gateways/class-dynamic-gateway-router.php';
        require_once BOT_COMMERCE_PLUGIN_DIR . 'includes/API/class-sync-manager.php';
        bot_commerce_init_pro_mode();
    }

    require_once BOT_COMMERCE_PLUGIN_DIR . 'includes/Admin/class-settings-page.php';
    Bot_Commerce_Settings_Page::init();
}
add_action('plugins_loaded', 'bot_commerce_init');

function bot_commerce_init_pro_mode(): void
{
    $api_url = get_option('bot_commerce_api_url', 'http://localhost:8000');
    $token = get_option('bot_commerce_api_key', '');
    $secret = defined('BOT_COMMERCE_INTERNAL_SECRET') ? BOT_COMMERCE_INTERNAL_SECRET : '';

    $client = new Bot_Commerce_REST_Client($api_url, $token, $secret);
    $checker = new Bot_Commerce_License_Checker($client);
    $merchant_domain = get_home_url();

    add_filter('woocommerce_payment_gateways', function (array $gateways) {
        $platforms = ['Bot_Commerce_Telegram_Gateway', 'Bot_Commerce_Bale_Gateway', 'Bot_Commerce_Eitaa_Gateway', 'Bot_Commerce_Rubika_Gateway'];
        foreach ($platforms as $class) {
            if (!in_array($class, $gateways, true)) {
                $gateways[] = $class;
            }
        }
        return $gateways;
    });

    add_action('bot_commerce_sync_products', function () use ($client, $checker, $merchant_domain) {
        $sync = new Bot_Commerce_Sync_Manager($client, $checker, $merchant_domain);
        return $sync->sync_products();
    });

    add_action('bot_commerce_sync_orders', function () use ($client, $checker, $merchant_domain) {
        $sync = new Bot_Commerce_Sync_Manager($client, $checker, $merchant_domain);
        return $sync->sync_orders();
    });

    add_action('bot_commerce_notify', function ($channel, $message, $recipients) use ($client, $checker, $merchant_domain) {
        $router = new Bot_Commerce_Dynamic_Gateway_Router($client, $checker, $merchant_domain);
        $router->route_payment(['order_id' => 0, 'currency' => 'USD', 'amount' => 0]);
    }, 10, 3);
}

function bot_commerce_register_gateways(array $gateways): array
{
    $gateways[] = 'Bot_Commerce_Bale_Gateway';
    $gateways[] = 'Bot_Commerce_Telegram_Gateway';
    $gateways[] = 'Bot_Commerce_Eitaa_Gateway';
    $gateways[] = 'Bot_Commerce_Rubika_Gateway';
    return $gateways;
}
add_filter('woocommerce_payment_gateways', 'bot_commerce_register_gateways');

function bot_commerce_activate(): void
{
    if (!class_exists('WooCommerce')) {
        deactivate_plugins(plugin_basename(__FILE__));
        wp_die(__('Bot Commerce requires WooCommerce.', 'bot-commerce'));
    }
    flush_rewrite_rules();
}
register_activation_hook(__FILE__, 'bot_commerce_activate');

function bot_commerce_deactivate(): void
{
    flush_rewrite_rules();
}
register_deactivation_hook(__FILE__, 'bot_commerce_deactivate');
