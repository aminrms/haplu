<?php

defined('ABSPATH') || exit;

class Bot_Commerce_Dynamic_Gateway_Router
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

    public function route_payment(array $order_data): array
    {
        $license = $this->license_checker->get_cached(
            get_option('bot_commerce_license_key', ''),
            $this->merchant_domain
        );

        if (empty($license) || empty($license['valid'])) {
            return ['error' => 'Invalid license', 'code' => 'invalid_license'];
        }

        $plan = $license['plan'] ?? 'FREE';
        if ($plan === 'FREE') {
            return $this->route_via_bale($order_data);
        }

        $available_gateways = $this->fetch_available_gateways($plan);
        $selected = $this->select_best_gateway($available_gateways, $order_data);

        if ($selected === 'bale') {
            return $this->route_via_bale($order_data);
        }

        return $this->route_via_gateway($selected, $order_data);
    }

    private function fetch_available_gateways(string $plan): array
    {
        $result = $this->client->get('commerce/gateways', ['plan' => $plan]);
        if (is_wp_error($result)) {
            return ['bale'];
        }
        return $result['gateways'] ?? ['bale'];
    }

    private function select_best_gateway(array $gateways, array $order_data): string
    {
        $currency = $order_data['currency'] ?? 'USD';
        $amount = $order_data['amount'] ?? 0;

        foreach ($gateways as $gateway) {
            if ($gateway === 'bale' && $currency === 'IRR') {
                return 'bale';
            }
            if ($gateway === 'stripe' && in_array($currency, ['USD', 'EUR', 'GBP'])) {
                return 'stripe';
            }
        }

        return $gateways[0] ?? 'bale';
    }

    private function route_via_bale(array $order_data): array
    {
        return [
            'gateway' => 'bale',
            'method' => 'bot_commerce_bale',
            'redirect' => add_query_arg('order_id', $order_data['order_id'], wc_get_checkout_url()),
        ];
    }

    private function route_via_gateway(string $gateway, array $order_data): array
    {
        return [
            'gateway' => $gateway,
            'method' => 'bot_commerce_' . $gateway,
            'redirect' => add_query_arg('order_id', $order_data['order_id'], wc_get_checkout_url()),
        ];
    }
}
