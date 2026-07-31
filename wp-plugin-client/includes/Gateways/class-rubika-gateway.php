<?php

defined('ABSPATH') || exit;

class Bot_Commerce_Rubika_Gateway extends WC_Payment_Gateway
{
    public function __construct()
    {
        $this->id                 = 'bot_commerce_rubika';
        $this->icon               = '';
        $this->has_fields         = false;
        $this->method_title       = __('Rubika Payment', 'bot-commerce');
        $this->method_description = __('Accept payments via Rubika bot. Pro tier only.', 'bot-commerce');

        $this->init_form_fields();
        $this->init_settings();

        $this->title       = $this->get_option('title');
        $this->description = $this->get_option('description');
        $this->bot_token  = $this->get_option('bot_token');

        add_action('woocommerce_update_options_payment_gateways_' . $this->id, [$this, 'process_admin_options']);
    }

    public function init_form_fields(): void
    {
        $this->form_fields = [
            'enabled' => [
                'title'   => __('Enable/Disable', 'bot-commerce'),
                'type'    => 'checkbox',
                'label'   => __('Enable Rubika Payment Gateway', 'bot-commerce'),
                'default' => 'no',
            ],
            'title' => [
                'title'       => __('Title', 'bot-commerce'),
                'type'        => 'text',
                'description' => __('Payment method title shown at checkout.', 'bot-commerce'),
                'default'     => __('Rubika Payment', 'bot-commerce'),
            ],
            'description' => [
                'title'       => __('Description', 'bot-commerce'),
                'type'        => 'textarea',
                'description' => __('Payment method description shown at checkout.', 'bot-commerce'),
                'default'     => __('Pay securely via Rubika bot.', 'bot-commerce'),
            ],
            'bot_token' => [
                'title'       => __('Rubika Bot Token', 'bot-commerce'),
                'type'        => 'text',
                'description' => __('Your Rubika bot token for receiving payment confirmations.', 'bot-commerce'),
                'default'     => '',
            ],
            'merchant_name' => [
                'title'       => __('Merchant Name', 'bot-commerce'),
                'type'        => 'text',
                'description' => __('Display name shown on payment request.', 'bot-commerce'),
                'default'     => get_bloginfo('name'),
            ],
        ];
    }

    public function process_payment($order_id)
    {
        $order = wc_get_order($order_id);
        $order->update_status('on-hold', __('Awaiting Rubika payment confirmation.', 'bot-commerce'));

        return [
            'result'   => 'success',
            'redirect' => $order->get_checkout_order_received_url(),
        ];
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