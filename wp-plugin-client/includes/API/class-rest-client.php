<?php

defined('ABSPATH') || exit;

class Bot_Commerce_REST_Client
{
    private string $base_url;
    private string $token;
    private string $secret;

    public function __construct(string $base_url, string $token = '', string $secret = '')
    {
        $this->base_url = rtrim($base_url, '/');
        $this->token = $token;
        $this->secret = $secret;
    }

    public function get(string $endpoint, array $params = []): array|WP_Error
    {
        $url = $this->base_url . '/api/v1/' . ltrim($endpoint, '/');
        if (!empty($params)) {
            $url .= '?' . http_build_query($params);
        }
        return $this->request('GET', $url);
    }

    public function post(string $endpoint, array $body = []): array|WP_Error
    {
        $url = $this->base_url . '/api/v1/' . ltrim($endpoint, '/');
        return $this->request('POST', $url, $body);
    }

    public function patch(string $endpoint, array $body = []): array|WP_Error
    {
        $url = $this->base_url . '/api/v1/' . ltrim($endpoint, '/');
        return $this->request('PATCH', $url, $body);
    }

    private function request(string $method, string $url, array $body = []): array|WP_Error
    {
        $headers = [
            'Content-Type' => 'application/json',
        ];
        if (!empty($this->token)) {
            $headers['Authorization'] = 'Bearer ' . $this->token;
        }
        if (!empty($this->secret)) {
            $headers['X-Plugin-Secret'] = $this->secret;
        }

        $args = [
            'method'  => $method,
            'headers' => $headers,
            'timeout' => 30,
        ];
        if (!empty($body)) {
            $args['body'] = wp_json_encode($body);
        }

        $response = wp_remote_request($url, $args);
        if (is_wp_error($response)) {
            return $response;
        }

        $code = wp_remote_retrieve_response_code($response);
        $data = json_decode(wp_remote_retrieve_body($response), true);

        if ($code >= 400) {
            return new WP_Error('api_error', $data['error'] ?? 'API request failed', ['status' => $code]);
        }

        return $data;
    }
}