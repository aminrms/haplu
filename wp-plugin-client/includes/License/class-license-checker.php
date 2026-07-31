<?php

defined('ABSPATH') || exit;

class Bot_Commerce_License_Checker
{
    private Bot_Commerce_REST_Client $client;
    private string $transient_prefix = 'bot_commerce_license_';

    public function __construct(Bot_Commerce_REST_Client $client)
    {
        $this->client = $client;
    }

    public function validate(string $license_key, string $domain, string $fingerprint): array
    {
        $transient_key = $this->transient_prefix . md5($license_key . $domain);
        $cached = get_transient($transient_key);

        if ($cached !== false && is_array($cached)) {
            return $cached;
        }

        $result = $this->client->post('licensing/keys/' . $license_key . '/validate', [
            'domain' => $domain,
            'fingerprint' => $fingerprint,
        ]);

        if (is_wp_error($result)) {
            return ['valid' => false, 'error' => $result->get_error_message()];
        }

        set_transient($transient_key, $result, HOUR_IN_SECONDS);
        return $result;
    }

    public function get_cached(string $license_key, string $domain): ?array
    {
        $transient_key = $this->transient_prefix . md5($license_key . $domain);
        $cached = get_transient($transient_key);
        if ($cached !== false && is_array($cached)) {
            return $cached;
        }
        return null;
    }

    public function sync_license(string $license_key, string $domain, string $fingerprint): bool
    {
        $result = $this->validate($license_key, $domain, $fingerprint);
        return !empty($result['valid']);
    }
}