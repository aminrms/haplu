<?php

defined('ABSPATH') || exit;

/**
 * Bale Payment Gateway — sends wallet invoices via sendInvoice.
 *
 * The merchant configures their Bale bot token and wallet provider token
 * (obtained from @botfather).  On checkout the gateway calls the Bale
 * sendInvoice endpoint so the user sees a native payment prompt inside
 * the Bale messenger.
 *
 * Provider token format:  WALLET-TEST-1111111111111111 (test)
 *                         or the real token from @botfather.
 */
class Bot_Commerce_Bale_Gateway extends WC_Payment_Gateway
{
    public function __construct()
    {
        $this->id                 = 'bot_commerce_bale';
        $this->icon               = '';
        $this->has_fields         = false;
        $this->method_title       = __('Bale Payment', 'bot-commerce');
        $this->method_description = __(
            'Accept payments via Bale wallet (کیف پول بازو). '
            . 'Sends a native sendInvoice prompt inside Bale messenger.',
            'bot-commerce'
        );

        $this->init_form_fields();
        $this->init_settings();

        $this->title           = $this->get_option('title');
        $this->description     = $this->get_option('description');
        $this->bot_token       = $this->get_option('bot_token');
        $this->provider_token  = $this->get_option('provider_token');

        add_action('woocommerce_update_options_payment_gateways_' . $this->id, [$this, 'process_admin_options']);
    }

    public function init_form_fields(): void
    {
        $this->form_fields = [
            'enabled' => [
                'title'   => __('Enable/Disable', 'bot-commerce'),
                'type'    => 'checkbox',
                'label'   => __('Enable Bale Payment Gateway', 'bot-commerce'),
                'default' => 'yes',
            ],
            'title' => [
                'title'       => __('Title', 'bot-commerce'),
                'type'        => 'text',
                'description' => __('Payment method title shown at checkout.', 'bot-commerce'),
                'default'     => __('Bale Wallet Payment', 'bot-commerce'),
            ],
            'description' => [
                'title'       => __('Description', 'bot-commerce'),
                'type'        => 'textarea',
                'description' => __('Payment method description shown at checkout.', 'bot-commerce'),
                'default'     => __('Pay via your Bale wallet (کیف پول بله). You will receive a payment prompt inside Bale.', 'bot-commerce'),
            ],
            'bot_token' => [
                'title'       => __('Bale Bot Token', 'bot-commerce'),
                'type'        => 'text',
                'description' => __('Bot token from @BotFather on Bale. Used to send the invoice message.', 'bot-commerce'),
                'default'     => '',
            ],
            'provider_token' => [
                'title'       => __('Wallet Provider Token', 'bot-commerce'),
                'type'        => 'text',
                'description' => sprintf(
                    __('Wallet payment token from @BotFather. Use %s for testing.', 'bot-commerce'),
                    '<code>WALLET-TEST-1111111111111111</code>'
                ),
                'default'     => 'WALLET-TEST-1111111111111111',
            ],
            'merchant_name' => [
                'title'       => __('Merchant Name', 'bot-commerce'),
                'type'        => 'text',
                'description' => __('Display name shown on Bale payment request.', 'bot-commerce'),
                'default'     => get_bloginfo('name'),
            ],
        ];
    }

    /**
     * Process the payment — sets order to on-hold and attempts to send
     * a Bale sendInvoice message to the customer's Bale chat.
     */
    public function process_payment($order_id)
    {
        $order = wc_get_order($order_id);
        if (!$order) {
            wc_add_notice(__('Order not found.', 'bot-commerce'), 'error');
            return ['result' => 'failure'];
        }

        $bot_token      = $this->bot_token;
        $provider_token = $this->provider_token;

        if (empty($bot_token) || empty($provider_token)) {
            wc_add_notice(
                __('Bale payment is not configured. Please set bot token and wallet provider token.', 'bot-commerce'),
                'error'
            );
            return ['result' => 'failure'];
        }

        $order->update_status('on-hold', __('Awaiting Bale wallet payment.', 'bot-commerce'));

        $this->send_bale_invoice($order);

        return [
            'result'   => 'success',
            'redirect' => $this->get_return_url($order),
        ];
    }

    /**
     * Build and send the Bale sendInvoice request.
     */
    private function send_bale_invoice(WC_Order $order): void
    {
        $bot_token      = $this->bot_token;
        $provider_token = $this->provider_token;
        $merchant_name  = $this->get_option('merchant_name', get_bloginfo('name'));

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

        $body = [
            'chat_id'        => $this->get_bale_chat_id($order),
            'title'          => mb_substr($title, 0, 32),
            'description'    => mb_substr($description, 0, 255),
            'payload'        => mb_substr($payload, 0, 128),
            'provider_token' => $provider_token,
            'prices'         => $prices,
        ];
        if ($photo_url) {
            $body['photo_url'] = $photo_url;
        }

        $url = 'https://tapi.bale.ai/bot' . $bot_token . '/sendInvoice';
        $response = wp_remote_post($url, [
            'timeout' => 30,
            'headers' => ['Content-Type' => 'application/json'],
            'body'    => wp_json_encode($body),
        ]);

        if (is_wp_error($response)) {
            error_log('Bot Commerce: Bale sendInvoice failed: ' . $response->get_error_message());
        } else {
            $code = wp_remote_retrieve_response_code($response);
            if ($code >= 400) {
                error_log('Bot Commerce: Bale sendInvoice HTTP ' . $code . ': ' . wp_remote_retrieve_body($response));
            }
        }
    }

    /**
     * Try to determine the Bale chat_id for the order customer.
     *
     * The customer's Bale user_id can be stored in order meta by the bot
     * handler when the user interacts with the store bot.  Falls back to
     * the billing phone or a generic placeholder.
     */
    private function get_bale_chat_id(WC_Order $order): string
    {
        $bale_id = $order->get_meta('_bc_bale_user_id');
        if ($bale_id) {
            return $bale_id;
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
