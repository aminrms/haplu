<?php

defined('ABSPATH') || exit;

/**
 * Telegram Payment Gateway — card-to-card + Bale wallet via sendInvoice.
 *
 * This gateway offers the customer two payment methods inside Telegram:
 *   1. Card-to-card (کارت به کارت) — Telegram's native payment form with
 *      a blank provider_token so Telegram shows the card input UI.
 *   2. Bale wallet (کیف پول بله) — uses the Bale wallet provider_token
 *      so the payment prompt is handled by the Bale payment backend.
 *
 * The customer picks which method they want on the order-received page
 * via inline keyboard buttons.  Both options send a sendInvoice through
 * the Telegram Bot API.
 */
class Bot_Commerce_Telegram_Gateway extends WC_Payment_Gateway
{
    public function __construct()
    {
        $this->id                 = 'bot_commerce_telegram';
        $this->icon               = '';
        $this->has_fields         = false;
        $this->method_title       = __('Telegram Payment', 'bot-commerce');
        $this->method_description = __(
            'Accept payments via Telegram — card-to-card or Bale wallet. '
            . 'Sends a native sendInvoice prompt inside Telegram.',
            'bot-commerce'
        );

        $this->init_form_fields();
        $this->init_settings();

        $this->title           = $this->get_option('title');
        $this->description     = $this->get_option('description');
        $this->bot_token       = $this->get_option('bot_token');
        $this->bale_wallet_token = $this->get_option('bale_wallet_token');

        add_action('woocommerce_update_options_payment_gateways_' . $this->id, [$this, 'process_admin_options']);
    }

    public function init_form_fields(): void
    {
        $this->form_fields = [
            'enabled' => [
                'title'   => __('Enable/Disable', 'bot-commerce'),
                'type'    => 'checkbox',
                'label'   => __('Enable Telegram Payment Gateway', 'bot-commerce'),
                'default' => 'no',
            ],
            'title' => [
                'title'       => __('Title', 'bot-commerce'),
                'type'        => 'text',
                'description' => __('Payment method title shown at checkout.', 'bot-commerce'),
                'default'     => __('Telegram Payment', 'bot-commerce'),
            ],
            'description' => [
                'title'       => __('Description', 'bot-commerce'),
                'type'        => 'textarea',
                'description' => __('Payment method description shown at checkout.', 'bot-commerce'),
                'default'     => __('Pay via Telegram — choose card-to-card or Bale wallet.', 'bot-commerce'),
            ],
            'bot_token' => [
                'title'       => __('Telegram Bot Token', 'bot-commerce'),
                'type'        => 'text',
                'description' => __('Bot token from @BotFather on Telegram.', 'bot-commerce'),
                'default'     => '',
            ],
            'bale_wallet_token' => [
                'title'       => __('Bale Wallet Provider Token', 'bot-commerce'),
                'type'        => 'text',
                'description' => sprintf(
                    __('Wallet token from Bale @BotFather for wallet payments. Use %s for testing. Leave empty to disable wallet option.', 'bot-commerce'),
                    '<code>WALLET-TEST-1111111111111111</code>'
                ),
                'default'     => 'WALLET-TEST-1111111111111111',
            ],
            'merchant_name' => [
                'title'       => __('Merchant Name', 'bot-commerce'),
                'type'        => 'text',
                'description' => __('Display name shown on payment request.', 'bot-commerce'),
                'default'     => get_bloginfo('name'),
            ],
        ];
    }

    /**
     * Process the payment — marks order on-hold and sends a Telegram
     * sendInvoice with the card-to-card provider token (blank string).
     *
     * The customer will see Telegram's native card payment form.
     * If a Bale wallet token is configured, an alternative "Pay with
     * Bale Wallet" button is also included.
     */
    public function process_payment($order_id)
    {
        $order = wc_get_order($order_id);
        if (!$order) {
            wc_add_notice(__('Order not found.', 'bot-commerce'), 'error');
            return ['result' => 'failure'];
        }

        $bot_token = $this->bot_token;
        if (empty($bot_token)) {
            wc_add_notice(
                __('Telegram payment is not configured. Please set the bot token.', 'bot-commerce'),
                'error'
            );
            return ['result' => 'failure'];
        }

        $order->update_status('on-hold', __('Awaiting Telegram payment.', 'bot-commerce'));

        $this->send_telegram_invoice($order);

        return [
            'result'   => 'success',
            'redirect' => $this->get_return_url($order),
        ];
    }

    /**
     * Build and send the Telegram sendInvoice request.
     *
     * Card-to-card: provider_token = "" (empty string)
     * Bale wallet:  provider_token = bale_wallet_token
     */
    private function send_telegram_invoice(WC_Order $order): void
    {
        $bot_token = $this->bot_token;
        $merchant_name = $this->get_option('merchant_name', get_bloginfo('name'));

        $title       = sprintf(__('Order #%s', 'bot-commerce'), $order->get_id());
        $description = sprintf(
            __('Payment for order #%1$s from %2$s', 'bot-commerce'),
            $order->get_id(),
            $merchant_name
        );
        $payload    = 'wc_order_' . $order->get_id();
        $total_rial = intval(round($order->get_total() * 10));

        $prices = [
            ['label' => __('Total', 'bot-commerce'), 'amount' => $total_rial],
        ];

        $photo_url = '';
        $items = $order->get_items();
        if (!empty($items)) {
            $first_item = reset($items);
            $product = $first_item->get_product();
            if ($product && $product->get_image_id()) {
                $photo_url = wp_get_attachment_url($product->get_image_id());
            }
        }

        // ── Option 1: Card-to-card (empty provider_token) ──
        $this->send_invoice_request(
            $bot_token,
            $this->get_telegram_chat_id($order),
            $title,
            $description,
            $payload,
            '',  // empty = card-to-card
            $prices,
            'IRR',
            $photo_url
        );

        // ── Option 2: Bale wallet (if configured) ──
        $bale_wallet_token = $this->bale_wallet_token;
        if (!empty($bale_wallet_token)) {
            $this->send_invoice_request(
                $bot_token,
                $this->get_telegram_chat_id($order),
                sprintf(__('Pay with Bale Wallet - Order #%s', 'bot-commerce'), $order->get_id()),
                $description,
                $payload . '_bale',
                $bale_wallet_token,
                $prices,
                'IRR',
                $photo_url
            );
        }
    }

    /**
     * Low-level sendInvoice POST to Telegram API.
     */
    private function send_invoice_request(
        string $bot_token,
        string $chat_id,
        string $title,
        string $description,
        string $payload,
        string $provider_token,
        array $prices,
        string $currency,
        string $photo_url = ''
    ): void {
        $body = [
            'chat_id'        => $chat_id,
            'title'          => mb_substr($title, 0, 32),
            'description'    => mb_substr($description, 0, 255),
            'payload'        => mb_substr($payload, 0, 128),
            'provider_token' => $provider_token,
            'currency'       => $currency,
            'prices'         => $prices,
        ];
        if ($photo_url) {
            $body['photo_url'] = $photo_url;
        }

        $url = 'https://api.telegram.org/bot' . $bot_token . '/sendInvoice';

        $proxy = get_option('bc_telegram_proxy', '');
        $args  = [
            'timeout' => 15,
            'headers' => ['Content-Type' => 'application/json'],
            'body'    => wp_json_encode($body),
        ];
        if (!empty($proxy)) {
            $args['redirection'] = 1;
            $args['stream']      = true;
        }

        $response = wp_remote_post($url, $args);

        if (is_wp_error($response)) {
            error_log('Bot Commerce: Telegram sendInvoice failed: ' . $response->get_error_message());
        } else {
            $code = wp_remote_retrieve_response_code($response);
            if ($code >= 400) {
                error_log('Bot Commerce: Telegram sendInvoice HTTP ' . $code . ': ' . wp_remote_retrieve_body($response));
            }
        }
    }

    /**
     * Get the Telegram chat_id for the order customer.
     */
    private function get_telegram_chat_id(WC_Order $order): string
    {
        $tg_id = $order->get_meta('_bc_telegram_user_id');
        if ($tg_id) {
            return $tg_id;
        }

        $billing_phone = $order->get_billing_phone();
        if ($billing_phone) {
            return $billing_phone;
        }

        return '';
    }

    public function process_refund($order_id, $amount = null, $reason = '')
    {
        $order = wc_get_order($order_id);
        if (!$order) {
            return new WP_Error('invalid_order', __('Order not found.', 'bot-commerce'));
        }

        $order->update_status('refunded', sprintf(__('Refunded: %s', 'bot-commerce'), $reason));
        return true;
    }
}
