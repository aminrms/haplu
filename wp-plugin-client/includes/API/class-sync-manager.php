<?php

defined('ABSPATH') || exit;

class Bot_Commerce_Sync_Manager
{
    private Bot_Commerce_REST_Client $client;
    private Bot_Commerce_License_Checker $license_checker;
    private string $merchant_domain;

    public function __construct(Bot_Commerce_REST_Client $client, Bot_Commerce_License_Checker $license_checker, string $merchant_domain)
    {
        $this->client = $client;
        $this->license_checker = $license_checker;
        $this->merchant_domain = $merchant_domain;
    }

    public function sync_products(): array
    {
        $license = get_option('bot_commerce_license_key', '');
        $fingerprint = $this->get_fingerprint();

        $validation = $this->license_checker->validate($license, $this->merchant_domain, $fingerprint);
        if (empty($validation['valid'])) {
            return ['error' => 'License validation failed'];
        }

        $products = wc_get_products(['limit' => 100, 'return' => 'objects']);
        $payload = array_map(function ($product) {
            return [
                'id' => $product->get_id(),
                'name' => $product->get_name(),
                'price' => $product->get_price(),
                'currency' => get_woocommerce_currency(),
                'stock' => $product->get_stock_quantity(),
                'image' => $product->get_image_id() ? wp_get_attachment_url($product->get_image_id()) : '',
            ];
        }, $products);

        $result = $this->client->post('internal/plugin/sync', [
            'domain' => $this->merchant_domain,
            'products' => $payload,
        ]);

        return is_wp_error($result) ? ['error' => $result->get_error_message()] : ['synced' => count($payload)];
    }

    public function sync_orders(): array
    {
        $license = get_option('bot_commerce_license_key', '');
        $fingerprint = $this->get_fingerprint();

        $validation = $this->license_checker->validate($license, $this->merchant_domain, $fingerprint);
        if (empty($validation['valid'])) {
            return ['error' => 'License validation failed'];
        }

        $orders = wc_get_orders(['limit' => 50, 'return' => 'objects']);
        $payload = array_map(function ($order) {
            return [
                'order_id' => $order->get_id(),
                'status' => $order->get_status(),
                'total' => $order->get_total(),
                'currency' => $order->get_currency(),
                'created_at' => $order->get_date_created()->format('c'),
            ];
        }, $orders);

        $result = $this->client->post('internal/plugin/sync', [
            'domain' => $this->merchant_domain,
            'orders' => $payload,
        ]);

        return is_wp_error($result) ? ['error' => $result->get_error_message()] : ['synced' => count($payload)];
    }

    private function get_fingerprint(): string
    {
        return md5($this->merchant_domain . AUTH_KEY . SECURE_AUTH_KEY);
    }
}