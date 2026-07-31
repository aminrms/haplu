<?php

defined('ABSPATH') || exit;

class Bot_Commerce_Settings_Page
{
    public static function init(): void
    {
        add_action('admin_menu', [self::class, 'add_menu']);
        add_action('admin_init', [self::class, 'register_settings']);
        add_action('admin_init', [self::class, 'register_bot_settings']);
        add_action('wp_ajax_bot_commerce_activate_license', [self::class, 'ajax_activate_license']);
        add_action('wp_ajax_bot_commerce_deactivate_license', [self::class, 'ajax_deactivate_license']);
        add_action('wp_ajax_bot_commerce_save_bot_settings', [self::class, 'ajax_save_bot_settings']);
        add_action('wp_ajax_bot_commerce_test_webhook', [self::class, 'ajax_test_webhook']);
        add_action('wp_ajax_bot_commerce_save_kb', [self::class, 'ajax_save_kb_entry']);
        add_action('wp_ajax_bot_commerce_delete_kb', [self::class, 'ajax_delete_kb_entry']);
        add_action('wp_ajax_bot_commerce_sync_kb', [self::class, 'ajax_sync_kb']);
        add_action('wp_ajax_bot_commerce_ocr', [self::class, 'ajax_ocr_file']);
    }

    public static function add_menu(): void
    {
        add_menu_page(
            __('Bot Commerce', 'bot-commerce'),
            __('Bot Commerce', 'bot-commerce'),
            'manage_options',
            'bot-commerce',
            [self::class, 'render_settings_page'],
            'dashicons-money-alt',
            56
        );

        add_submenu_page(
            'bot-commerce',
            __('Bot Settings', 'bot-commerce'),
            __('Bot Settings', 'bot-commerce'),
            'manage_options',
            'bot-commerce-settings',
            [self::class, 'render_bot_settings_page']
        );

        add_submenu_page(
            'bot-commerce',
            __('Knowledge Base', 'bot-commerce'),
            __('Knowledge Base', 'bot-commerce'),
            'manage_options',
            'bot-commerce-knowledge-base',
            [self::class, 'render_knowledge_base_page']
        );
    }

    public static function register_settings(): void
    {
        register_setting('bot_commerce_settings', 'bot_commerce_mode');
        register_setting('bot_commerce_settings', 'bot_commerce_api_url');
        register_setting('bot_commerce_settings', 'bot_commerce_api_key');
        register_setting('bot_commerce_settings', 'bot_commerce_license_key');
        register_setting('bot_commerce_settings', 'bot_commerce_license_status');
        register_setting('bot_commerce_settings', 'bot_commerce_license_plan');
        register_setting('bot_commerce_settings', 'bot_commerce_license_expires');
        register_setting('bot_commerce_settings', 'bot_commerce_sync_interval');
        register_setting('bot_commerce_settings', 'bot_commerce_notify_channels');
    }

    public static function register_bot_settings(): void
    {
        register_setting('bot_commerce_bot_settings', 'bc_telegram_enabled');
        register_setting('bot_commerce_bot_settings', 'bc_telegram_bot_token');
        register_setting('bot_commerce_bot_settings', 'bc_telegram_webhook_secret');
        register_setting('bot_commerce_bot_settings', 'bc_telegram_wallet_token');
        register_setting('bot_commerce_bot_settings', 'bc_telegram_proxy');
        register_setting('bot_commerce_bot_settings', 'bc_bale_enabled');
        register_setting('bot_commerce_bot_settings', 'bc_bale_bot_token');
        register_setting('bot_commerce_bot_settings', 'bc_bale_webhook_secret');
        register_setting('bot_commerce_bot_settings', 'bc_bale_wallet_token');
        register_setting('bot_commerce_bot_settings', 'bc_eitaa_enabled');
        register_setting('bot_commerce_bot_settings', 'bc_eitaa_bot_token');
        register_setting('bot_commerce_bot_settings', 'bc_eitaa_webhook_secret');
        register_setting('bot_commerce_bot_settings', 'bc_rubika_enabled');
        register_setting('bot_commerce_bot_settings', 'bc_rubika_bot_token');
        register_setting('bot_commerce_bot_settings', 'bc_rubika_webhook_secret');
        register_setting('bot_commerce_bot_settings', 'bc_store_name');
        register_setting('bot_commerce_bot_settings', 'bc_store_currency');
        register_setting('bot_commerce_bot_settings', 'bc_ai_enabled');
        register_setting('bot_commerce_bot_settings', 'bc_ai_model');
        register_setting('bot_commerce_bot_settings', 'bc_ai_system_prompt');
        register_setting('bot_commerce_bot_settings', 'bc_welcome_message');
        register_setting('bot_commerce_bot_settings', 'bc_auto_reply_enabled');
    }

    /* ── License Activation AJAX ── */

    public static function ajax_activate_license(): void
    {
        check_ajax_referer('bot_commerce_nonce', 'nonce');

        if (!current_user_can('manage_options')) {
            wp_send_json_error(['message' => 'Permission denied']);
        }

        $license_key = sanitize_text_field(wp_unslash($_POST['license_key'] ?? ''));
        $api_url     = get_option('bot_commerce_api_url', 'http://localhost:8000');

        if (empty($license_key)) {
            wp_send_json_error(['message' => 'Please enter a license key.']);
        }

        $domain      = parse_url(home_url(), PHP_URL_HOST);
        $fingerprint = md5($domain . AUTH_KEY . SECURE_AUTH_KEY);

        $response = wp_remote_post(rtrim($api_url, '/') . '/api/v1/licensing/keys/' . $license_key . '/validate/', [
            'timeout' => 15,
            'headers' => ['Content-Type' => 'application/json'],
            'body'    => wp_json_encode([
                'domain'      => $domain,
                'fingerprint' => $fingerprint,
            ]),
        ]);

        if (is_wp_error($response)) {
            wp_send_json_error(['message' => 'Connection failed: ' . $response->get_error_message()]);
        }

        $code = wp_remote_retrieve_response_code($response);
        $body = json_decode(wp_remote_retrieve_body($response), true);

        if ($code >= 400 || empty($body['valid'])) {
            $reason = $body['reason'] ?? 'Invalid license key';
            update_option('bot_commerce_license_status', 'invalid');
            wp_send_json_error(['message' => 'Activation failed: ' . $reason]);
        }

        update_option('bot_commerce_license_key', $license_key);
        update_option('bot_commerce_license_status', 'active');
        update_option('bot_commerce_license_plan', $body['plan'] ?? 'PRO');
        update_option('bot_commerce_license_expires', $body['expires_at'] ?? '');
        update_option('bot_commerce_mode', 'pro');

        wp_send_json_success([
            'message' => 'License activated successfully!',
            'plan'    => $body['plan'] ?? 'PRO',
            'expires' => $body['expires_at'] ?? '',
        ]);
    }

    public static function ajax_deactivate_license(): void
    {
        check_ajax_referer('bot_commerce_nonce', 'nonce');

        if (!current_user_can('manage_options')) {
            wp_send_json_error(['message' => 'Permission denied']);
        }

        update_option('bot_commerce_license_status', 'inactive');
        update_option('bot_commerce_license_key', '');
        update_option('bot_commerce_license_plan', '');
        update_option('bot_commerce_license_expires', '');
        update_option('bot_commerce_mode', 'free');

        wp_send_json_success(['message' => 'License deactivated. Plugin switched to Free mode.']);
    }

    /* ── Bot Settings AJAX ── */

    public static function ajax_save_bot_settings(): void
    {
        check_ajax_referer('bot_commerce_nonce', 'nonce');

        if (!current_user_can('manage_options')) {
            wp_send_json_error(['message' => 'Permission denied']);
        }

        $fields = [
            'bc_telegram_enabled', 'bc_telegram_bot_token', 'bc_telegram_webhook_secret',
            'bc_telegram_wallet_token', 'bc_telegram_proxy',
            'bc_bale_enabled', 'bc_bale_bot_token', 'bc_bale_webhook_secret',
            'bc_bale_wallet_token',
            'bc_eitaa_enabled', 'bc_eitaa_bot_token', 'bc_eitaa_webhook_secret',
            'bc_rubika_enabled', 'bc_rubika_bot_token', 'bc_rubika_webhook_secret',
            'bc_store_name', 'bc_store_currency',
            'bc_ai_enabled', 'bc_ai_model', 'bc_ai_system_prompt',
            'bc_welcome_message', 'bc_auto_reply_enabled',
        ];

        foreach ($fields as $field) {
            if (isset($_POST[$field])) {
                $value = sanitize_text_field(wp_unslash($_POST[$field]));
                update_option($field, $value);
            }
        }

        wp_send_json_success(['message' => 'Bot settings saved successfully!']);
    }

    public static function ajax_test_webhook(): void
    {
        check_ajax_referer('bot_commerce_nonce', 'nonce');

        if (!current_user_can('manage_options')) {
            wp_send_json_error(['message' => 'Permission denied']);
        }

        $platform = sanitize_text_field(wp_unslash($_POST['platform'] ?? ''));
        $token    = get_option('bc_' . $platform . '_bot_token', '');

        if (empty($token)) {
            wp_send_json_error(['message' => 'No bot token configured for ' . $platform]);
        }

        $api_url = get_option('bot_commerce_api_url', 'http://localhost:8000');
        $response = wp_remote_post(rtrim($api_url, '/') . '/api/v1/bot-engine/' . $platform . '/test/', [
            'timeout' => 15,
            'headers' => ['Content-Type' => 'application/json'],
            'body'    => wp_json_encode(['token' => $token]),
        ]);

        if (is_wp_error($response)) {
            wp_send_json_error(['message' => 'Connection failed: ' . $response->get_error_message()]);
        }

        $code = wp_remote_retrieve_response_code($response);
        if ($code >= 400) {
            wp_send_json_error(['message' => 'Test failed with status: ' . $code]);
        }

        wp_send_json_success(['message' => $platform . ' webhook test successful!']);
    }

    /* ── Main Settings Page ── */

    public static function render_settings_page(): void
    {
        $status  = get_option('bot_commerce_license_status', 'inactive');
        $plan    = get_option('bot_commerce_license_plan', '');
        $expires = get_option('bot_commerce_license_expires', '');
        $key     = get_option('bot_commerce_license_key', '');
        $mode    = get_option('bot_commerce_mode', 'free');
        $api_url = get_option('bot_commerce_api_url', 'http://backend:8000');
        ?>
        <div class="wrap">
            <h1><?php esc_html_e('Bot Commerce Settings', 'bot-commerce'); ?></h1>

            <!-- License Activation Card -->
            <div style="max-width:600px;background:#fff;border:1px solid #ccd0d4;border-radius:4px;padding:20px;margin:20px 0;">
                <h2 style="margin-top:0;"><?php esc_html_e('License Activation', 'bot-commerce'); ?></h2>

                <div id="bot-commerce-license-status" style="margin-bottom:15px;padding:10px;border-radius:4px;display:<?php echo $status === 'active' ? 'block' : 'none'; ?>;background:#d4edda;color:#155724;">
                    <strong><?php esc_html_e('Active', 'bot-commerce'); ?>:</strong>
                    <span id="bc-status-plan"></span>
                    <span id="bc-status-expires"></span>
                </div>

                <div id="bot-commerce-license-inactive" style="margin-bottom:15px;padding:10px;border-radius:4px;display:<?php echo $status !== 'active' ? 'block' : 'none'; ?>;background:#fff3cd;color:#856404;">
                    <?php esc_html_e('No active license. Using Free mode (Bale Gateway only).', 'bot-commerce'); ?>
                </div>

                <table class="form-table">
                    <tr>
                        <th><label for="bc-license-key"><?php esc_html_e('License Key', 'bot-commerce'); ?></label></th>
                        <td>
                            <input type="text" id="bc-license-key" name="bot_commerce_license_key"
                                   value="<?php echo esc_attr($key); ?>" class="regular-text"
                                   placeholder="Enter your license key" />
                        </td>
                    </tr>
                </table>

                <p class="submit">
                    <button type="button" id="bc-activate-btn" class="button button-primary"
                        <?php echo $status === 'active' ? 'style="display:none;"' : ''; ?>>
                        <?php esc_html_e('Activate License', 'bot-commerce'); ?>
                    </button>
                    <button type="button" id="bc-deactivate-btn" class="button button-secondary"
                        <?php echo $status !== 'active' ? 'style="display:none;"' : ''; ?>>
                        <?php esc_html_e('Deactivate', 'bot-commerce'); ?>
                    </button>
                    <span id="bc-license-spinner" class="spinner" style="float:none;vertical-align:middle;"></span>
                </p>

                <p id="bc-license-message" style="display:none;margin-top:10px;"></p>
            </div>

            <!-- Plugin Mode -->
            <div style="max-width:600px;background:#fff;border:1px solid #ccd0d4;border-radius:4px;padding:20px;margin:20px 0;">
                <h2 style="margin-top:0;"><?php esc_html_e('Plugin Mode', 'bot-commerce'); ?></h2>
                <p><?php esc_html_e('Current mode is automatically set when you activate/deactivate a license.', 'bot-commerce'); ?></p>
                <p><strong><?php esc_html_e('Current mode:', 'bot-commerce'); ?></strong>
                   <span id="bc-mode-display" class="badge" style="padding:3px 8px;border-radius:3px;background:<?php echo $mode === 'pro' ? '#28a745' : '#6c757d'; ?>;color:#fff;">
                       <?php echo $mode === 'pro' ? 'Pro (Connected)' : 'Free (Standalone)'; ?>
                   </span>
                </p>
                <p><a href="<?php echo admin_url('admin.php?page=bot-commerce-settings'); ?>" class="button">
                    <?php esc_html_e('Configure Bot Settings', 'bot-commerce'); ?>
                </a></p>
            </div>

            <!-- Advanced Settings (Pro only) -->
            <?php if ($mode === 'pro') : ?>
            <div style="max-width:600px;background:#fff;border:1px solid #ccd0d4;border-radius:4px;padding:20px;margin:20px 0;">
                <h2 style="margin-top:0;"><?php esc_html_e('Pro Settings', 'bot-commerce'); ?></h2>
                <form method="post" action="options.php">
                    <?php settings_fields('bot_commerce_settings'); ?>
                    <table class="form-table">
                        <tr>
                            <th><?php esc_html_e('Sync Interval', 'bot-commerce'); ?></th>
                            <td>
                                <?php $interval = get_option('bot_commerce_sync_interval', '15'); ?>
                                <input type="number" name="bot_commerce_sync_interval" value="<?php echo esc_attr($interval); ?>" class="small-text" /> minutes
                            </td>
                        </tr>
                        <tr>
                            <th><?php esc_html_e('Notification Channels', 'bot-commerce'); ?></th>
                            <td>
                                <?php
                                $channels = get_option('bot_commerce_notify_channels', ['telegram', 'email']);
                                if (!is_array($channels)) $channels = ['telegram', 'email'];
                                foreach (['telegram', 'bale', 'eitaa', 'rubika', 'email'] as $ch) :
                                ?>
                                <label style="margin-right:12px;">
                                    <input type="checkbox" name="bot_commerce_notify_channels[]" value="<?php echo esc_attr($ch); ?>"
                                        <?php checked(in_array($ch, $channels)); ?> />
                                    <?php echo esc_html(ucfirst($ch)); ?>
                                </label>
                                <?php endforeach; ?>
                            </td>
                        </tr>
                    </table>
                    <?php submit_button(__('Save Settings', 'bot-commerce')); ?>
                </form>
            </div>
            <?php endif; ?>
        </div>

        <script>
        jQuery(document).ready(function($) {
            var nonce = '<?php echo esc_js(wp_create_nonce('bot_commerce_nonce')); ?>';

            $('#bc-activate-btn').on('click', function() {
                var key = $('#bc-license-key').val().trim();
                if (!key) { alert('Please enter a license key.'); return; }

                var $btn = $(this), $spinner = $('#bc-license-spinner'), $msg = $('#bc-license-message');
                $btn.prop('disabled', true); $spinner.css('visibility', 'visible'); $msg.hide();

                $.post(ajaxurl, {
                    action: 'bot_commerce_activate_license',
                    nonce: nonce,
                    license_key: key
                }, function(res) {
                    $btn.prop('disabled', false); $spinner.css('visibility', 'hidden');
                    $msg.show().html(res.data.message).css('color', res.success ? '#155724' : '#721c24');
                    if (res.success) {
                        $('#bot-commerce-license-status').show();
                        $('#bot-commerce-license-inactive').hide();
                        $('#bc-activate-btn').hide();
                        $('#bc-deactivate-btn').show();
                        $('#bc-status-plan').text('Plan: ' + res.data.plan);
                        $('#bc-status-expires').text(res.data.expires ? ' | Expires: ' + res.data.expires : '');
                        $('#bc-mode-display').text('Pro (Connected)').css('background', '#28a745');
                    }
                });
            });

            $('#bc-deactivate-btn').on('click', function() {
                if (!confirm('Deactivate license? Plugin will switch to Free mode.')) return;

                var $btn = $(this), $spinner = $('#bc-license-spinner'), $msg = $('#bc-license-message');
                $btn.prop('disabled', true); $spinner.css('visibility', 'visible'); $msg.hide();

                $.post(ajaxurl, {
                    action: 'bot_commerce_deactivate_license',
                    nonce: nonce
                }, function(res) {
                    $btn.prop('disabled', false); $spinner.css('visibility', 'hidden');
                    $msg.show().html(res.data.message).css('color', '#856404');
                    $('#bot-commerce-license-status').hide();
                    $('#bot-commerce-license-inactive').show();
                    $('#bc-activate-btn').show();
                    $('#bc-deactivate-btn').hide();
                    $('#bc-license-key').val('');
                    $('#bc-mode-display').text('Free (Standalone)').css('background', '#6c757d');
                });
            });
        });
        </script>
        <?php
    }

    /* ── Bot Settings Page ── */

    public static function render_bot_settings_page(): void
    {
        $mode = get_option('bot_commerce_mode', 'free');
        ?>
        <div class="wrap">
            <h1><?php esc_html_e('Bot Settings', 'bot-commerce'); ?></h1>

            <form id="bc-bot-settings-form">
                <?php wp_nonce_field('bot_commerce_nonce', 'bc_nonce'); ?>

                <!-- Store Settings -->
                <div style="max-width:700px;background:#fff;border:1px solid #ccd0d4;border-radius:4px;padding:20px;margin:20px 0;">
                    <h2 style="margin-top:0;"><?php esc_html_e('Store Settings', 'bot-commerce'); ?></h2>
                    <table class="form-table">
                        <tr>
                            <th><?php esc_html_e('Store Name', 'bot-commerce'); ?></th>
                            <td>
                                <?php $store_name = get_option('bc_store_name', get_bloginfo('name')); ?>
                                <input type="text" name="bc_store_name" value="<?php echo esc_attr($store_name); ?>" class="regular-text" />
                            </td>
                        </tr>
                        <tr>
                            <th><?php esc_html_e('Currency', 'bot-commerce'); ?></th>
                            <td>
                                <?php $currency = get_option('bc_store_currency', 'IRR'); ?>
                                <select name="bc_store_currency">
                                    <?php foreach (['IRR' => 'IRR (Rial)', 'IRT' => 'IRT (Toman)', 'USD' => 'USD (Dollar)'] as $val => $label) : ?>
                                    <option value="<?php echo esc_attr($val); ?>" <?php selected($currency, $val); ?>><?php echo esc_html($label); ?></option>
                                    <?php endforeach; ?>
                                </select>
                            </td>
                        </tr>
                    </table>
                </div>

                <!-- Telegram Bot -->
                <div style="max-width:700px;background:#fff;border:1px solid #ccd0d4;border-radius:4px;padding:20px;margin:20px 0;">
                    <h2 style="margin-top:0;">
                        <?php esc_html_e('Telegram Bot', 'bot-commerce'); ?>
                        <span style="font-size:12px;color:#666;">(<?php esc_html_e('Free + Pro', 'bot-commerce'); ?>)</span>
                    </h2>
                    <table class="form-table">
                        <tr>
                            <th><?php esc_html_e('Enable', 'bot-commerce'); ?></th>
                            <td>
                                <?php $enabled = get_option('bc_telegram_enabled', '0'); ?>
                                <label>
                                    <input type="checkbox" name="bc_telegram_enabled" value="1" <?php checked($enabled, '1'); ?> />
                                    <?php esc_html_e('Enable Telegram bot', 'bot-commerce'); ?>
                                </label>
                            </td>
                        </tr>
                        <tr>
                            <th><label for="bc-telegram-token"><?php esc_html_e('Bot Token', 'bot-commerce'); ?></label></th>
                            <td>
                                <?php $token = get_option('bc_telegram_bot_token', ''); ?>
                                <input type="text" id="bc-telegram-token" name="bc_telegram_bot_token"
                                       value="<?php echo esc_attr($token); ?>" class="regular-text"
                                       placeholder="123456789:ABCdefGHIjklMNOpqrsTUVwxyz" />
                                <p class="description"><?php esc_html_e('Get from @BotFather on Telegram', 'bot-commerce'); ?></p>
                            </td>
                        </tr>
                        <tr>
                            <th><label for="bc-telegram-secret"><?php esc_html_e('Webhook Secret', 'bot-commerce'); ?></label></th>
                            <td>
                                <?php $secret = get_option('bc_telegram_webhook_secret', ''); ?>
                                <input type="text" id="bc-telegram-secret" name="bc_telegram_webhook_secret"
                                       value="<?php echo esc_attr($secret); ?>" class="regular-text"
                                       placeholder="Your secret token" />
                                <p class="description"><?php esc_html_e('Secret token for webhook verification', 'bot-commerce'); ?></p>
                            </td>
                        </tr>
                        <tr>
                            <th><?php esc_html_e('Webhook URL', 'bot-commerce'); ?></th>
                            <td>
                                <code><?php echo esc_html(home_url('/wp-json/bot-commerce/v1/webhook/telegram')); ?></code>
                                <button type="button" class="button bc-test-webhook" data-platform="telegram">
                                    <?php esc_html_e('Test', 'bot-commerce'); ?>
                                </button>
                            </td>
                        </tr>
                        <tr>
                            <th><label for="bc-telegram-wallet-token"><?php esc_html_e('Bale Wallet Token', 'bot-commerce'); ?></label></th>
                            <td>
                                <?php $wallet_token = get_option('bc_telegram_wallet_token', 'WALLET-TEST-1111111111111111'); ?>
                                <input type="text" id="bc-telegram-wallet-token" name="bc_telegram_wallet_token"
                                       value="<?php echo esc_attr($wallet_token); ?>" class="regular-text"
                                       placeholder="WALLET-TEST-1111111111111111" />
                                <p class="description">
                                    <?php esc_html_e('Bale wallet provider token from @BotFather. Used for "Pay with Bale Wallet" option in Telegram.', 'bot-commerce'); ?>
                                    <?php esc_html_e('Use WALLET-TEST-1111111111111111 for testing.', 'bot-commerce'); ?>
                                </p>
                            </td>
                        </tr>
                        <tr>
                            <th><label for="bc-telegram-proxy"><?php esc_html_e('SOCKS5 Proxy', 'bot-commerce'); ?></label></th>
                            <td>
                                <?php $proxy = get_option('bc_telegram_proxy', ''); ?>
                                <input type="text" id="bc-telegram-proxy" name="bc_telegram_proxy"
                                       value="<?php echo esc_attr($proxy); ?>" class="regular-text"
                                       placeholder="socks5h://127.0.0.1:10808" />
                                <p class="description"><?php esc_html_e('Optional SOCKS5 proxy for Telegram API requests.', 'bot-commerce'); ?></p>
                            </td>
                        </tr>
                    </table>
                </div>

                <!-- Bale Bot -->
                <div style="max-width:700px;background:#fff;border:1px solid #ccd0d4;border-radius:4px;padding:20px;margin:20px 0;">
                    <h2 style="margin-top:0;">
                        <?php esc_html_e('Bale Bot', 'bot-commerce'); ?>
                        <span style="font-size:12px;color:#666;">(<?php esc_html_e('Free + Pro', 'bot-commerce'); ?>)</span>
                    </h2>
                    <table class="form-table">
                        <tr>
                            <th><?php esc_html_e('Enable', 'bot-commerce'); ?></th>
                            <td>
                                <?php $enabled = get_option('bc_bale_enabled', '1'); ?>
                                <label>
                                    <input type="checkbox" name="bc_bale_enabled" value="1" <?php checked($enabled, '1'); ?> />
                                    <?php esc_html_e('Enable Bale bot', 'bot-commerce'); ?>
                                </label>
                            </td>
                        </tr>
                        <tr>
                            <th><label for="bc-bale-token"><?php esc_html_e('Bot Token', 'bot-commerce'); ?></label></th>
                            <td>
                                <?php $token = get_option('bc_bale_bot_token', ''); ?>
                                <input type="text" id="bc-bale-token" name="bc_bale_bot_token"
                                       value="<?php echo esc_attr($token); ?>" class="regular-text"
                                       placeholder="your-bale-bot-token" />
                                <p class="description"><?php esc_html_e('Get from @BotFather on Bale', 'bot-commerce'); ?></p>
                            </td>
                        </tr>
                        <tr>
                            <th><label for="bc-bale-secret"><?php esc_html_e('Webhook Secret', 'bot-commerce'); ?></label></th>
                            <td>
                                <?php $secret = get_option('bc_bale_webhook_secret', ''); ?>
                                <input type="text" id="bc-bale-secret" name="bc_bale_webhook_secret"
                                       value="<?php echo esc_attr($secret); ?>" class="regular-text"
                                       placeholder="Your secret token" />
                            </td>
                        </tr>
                        <tr>
                            <th><?php esc_html_e('Webhook URL', 'bot-commerce'); ?></th>
                            <td>
                                <code><?php echo esc_html(home_url('/wp-json/bot-commerce/v1/webhook/bale')); ?></code>
                                <button type="button" class="button bc-test-webhook" data-platform="bale">
                                    <?php esc_html_e('Test', 'bot-commerce'); ?>
                                </button>
                            </td>
                        </tr>
                        <tr>
                            <th><label for="bc-bale-wallet-token"><?php esc_html_e('Wallet Provider Token', 'bot-commerce'); ?></label></th>
                            <td>
                                <?php $wallet_token = get_option('bc_bale_wallet_token', 'WALLET-TEST-1111111111111111'); ?>
                                <input type="text" id="bc-bale-wallet-token" name="bc_bale_wallet_token"
                                       value="<?php echo esc_attr($wallet_token); ?>" class="regular-text"
                                       placeholder="WALLET-TEST-1111111111111111" />
                                <p class="description">
                                    <?php esc_html_e('Wallet payment token from @BotFather on Bale. Used for sendInvoice.', 'bot-commerce'); ?>
                                    <?php esc_html_e('Use WALLET-TEST-1111111111111111 for testing.', 'bot-commerce'); ?>
                                </p>
                            </td>
                        </tr>
                    </table>
                </div>

                <!-- Eitaa Bot -->
                <div style="max-width:700px;background:#fff;border:1px solid #ccd0d4;border-radius:4px;padding:20px;margin:20px 0;">
                    <h2 style="margin-top:0;">
                        <?php esc_html_e('Eitaa Bot', 'bot-commerce'); ?>
                        <span style="font-size:12px;color:#666;">(<?php esc_html_e('Pro only', 'bot-commerce'); ?>)</span>
                    </h2>
                    <table class="form-table">
                        <tr>
                            <th><?php esc_html_e('Enable', 'bot-commerce'); ?></th>
                            <td>
                                <?php $enabled = get_option('bc_eitaa_enabled', '0'); ?>
                                <label>
                                    <input type="checkbox" name="bc_eitaa_enabled" value="1" <?php checked($enabled, '1'); ?>
                                        <?php echo $mode !== 'pro' ? 'disabled' : ''; ?> />
                                    <?php esc_html_e('Enable Eitaa bot', 'bot-commerce'); ?>
                                    <?php if ($mode !== 'pro') echo '<span style="color:#999;">(' . esc_html__('Requires Pro license', 'bot-commerce') . ')</span>'; ?>
                                </label>
                            </td>
                        </tr>
                        <tr>
                            <th><label for="bc-eitaa-token"><?php esc_html_e('Bot Token', 'bot-commerce'); ?></label></th>
                            <td>
                                <?php $token = get_option('bc_eitaa_bot_token', ''); ?>
                                <input type="text" id="bc-eitaa-token" name="bc_eitaa_bot_token"
                                       value="<?php echo esc_attr($token); ?>" class="regular-text"
                                       placeholder="your-eitaa-bot-token"
                                       <?php echo $mode !== 'pro' ? 'disabled' : ''; ?> />
                            </td>
                        </tr>
                        <tr>
                            <th><label for="bc-eitaa-secret"><?php esc_html_e('Webhook Secret', 'bot-commerce'); ?></label></th>
                            <td>
                                <?php $secret = get_option('bc_eitaa_webhook_secret', ''); ?>
                                <input type="text" id="bc-eitaa-secret" name="bc_eitaa_webhook_secret"
                                       value="<?php echo esc_attr($secret); ?>" class="regular-text"
                                       placeholder="Your secret token"
                                       <?php echo $mode !== 'pro' ? 'disabled' : ''; ?> />
                            </td>
                        </tr>
                        <tr>
                            <th><?php esc_html_e('Webhook URL', 'bot-commerce'); ?></th>
                            <td>
                                <code><?php echo esc_html(home_url('/wp-json/bot-commerce/v1/webhook/eitaa')); ?></code>
                                <button type="button" class="button bc-test-webhook" data-platform="eitaa"
                                    <?php echo $mode !== 'pro' ? 'disabled' : ''; ?>>
                                    <?php esc_html_e('Test', 'bot-commerce'); ?>
                                </button>
                            </td>
                        </tr>
                    </table>
                </div>

                <!-- Rubika Bot -->
                <div style="max-width:700px;background:#fff;border:1px solid #ccd0d4;border-radius:4px;padding:20px;margin:20px 0;">
                    <h2 style="margin-top:0;">
                        <?php esc_html_e('Rubika Bot', 'bot-commerce'); ?>
                        <span style="font-size:12px;color:#666;">(<?php esc_html_e('Pro only', 'bot-commerce'); ?>)</span>
                    </h2>
                    <table class="form-table">
                        <tr>
                            <th><?php esc_html_e('Enable', 'bot-commerce'); ?></th>
                            <td>
                                <?php $enabled = get_option('bc_rubika_enabled', '0'); ?>
                                <label>
                                    <input type="checkbox" name="bc_rubika_enabled" value="1" <?php checked($enabled, '1'); ?>
                                        <?php echo $mode !== 'pro' ? 'disabled' : ''; ?> />
                                    <?php esc_html_e('Enable Rubika bot', 'bot-commerce'); ?>
                                    <?php if ($mode !== 'pro') echo '<span style="color:#999;">(' . esc_html__('Requires Pro license', 'bot-commerce') . ')</span>'; ?>
                                </label>
                            </td>
                        </tr>
                        <tr>
                            <th><label for="bc-rubika-token"><?php esc_html_e('Bot Token', 'bot-commerce'); ?></label></th>
                            <td>
                                <?php $token = get_option('bc_rubika_bot_token', ''); ?>
                                <input type="text" id="bc-rubika-token" name="bc_rubika_bot_token"
                                       value="<?php echo esc_attr($token); ?>" class="regular-text"
                                       placeholder="your-rubika-bot-token"
                                       <?php echo $mode !== 'pro' ? 'disabled' : ''; ?> />
                            </td>
                        </tr>
                        <tr>
                            <th><label for="bc-rubika-secret"><?php esc_html_e('Webhook Secret', 'bot-commerce'); ?></label></th>
                            <td>
                                <?php $secret = get_option('bc_rubika_webhook_secret', ''); ?>
                                <input type="text" id="bc-rubika-secret" name="bc_rubika_webhook_secret"
                                       value="<?php echo esc_attr($secret); ?>" class="regular-text"
                                       placeholder="Your secret token"
                                       <?php echo $mode !== 'pro' ? 'disabled' : ''; ?> />
                            </td>
                        </tr>
                        <tr>
                            <th><?php esc_html_e('Webhook URL', 'bot-commerce'); ?></th>
                            <td>
                                <code><?php echo esc_html(home_url('/wp-json/bot-commerce/v1/webhook/rubika')); ?></code>
                                <button type="button" class="button bc-test-webhook" data-platform="rubika"
                                    <?php echo $mode !== 'pro' ? 'disabled' : ''; ?>>
                                    <?php esc_html_e('Test', 'bot-commerce'); ?>
                                </button>
                            </td>
                        </tr>
                    </table>
                </div>

                <!-- AI Settings -->
                <div style="max-width:700px;background:#fff;border:1px solid #ccd0d4;border-radius:4px;padding:20px;margin:20px 0;">
                    <h2 style="margin-top:0;">
                        <?php esc_html_e('AI Support', 'bot-commerce'); ?>
                        <span style="font-size:12px;color:#666;">(<?php esc_html_e('Pro only', 'bot-commerce'); ?>)</span>
                    </h2>
                    <table class="form-table">
                        <tr>
                            <th><?php esc_html_e('Enable AI', 'bot-commerce'); ?></th>
                            <td>
                                <?php $ai_enabled = get_option('bc_ai_enabled', '0'); ?>
                                <label>
                                    <input type="checkbox" name="bc_ai_enabled" value="1" <?php checked($ai_enabled, '1'); ?>
                                        <?php echo $mode !== 'pro' ? 'disabled' : ''; ?> />
                                    <?php esc_html_e('Enable AI auto-replies', 'bot-commerce'); ?>
                                    <?php if ($mode !== 'pro') echo '<span style="color:#999;">(' . esc_html__('Requires Pro license', 'bot-commerce') . ')</span>'; ?>
                                </label>
                            </td>
                        </tr>
                        <tr>
                            <th><?php esc_html_e('AI Model', 'bot-commerce'); ?></th>
                            <td>
                                <?php $model = get_option('bc_ai_model', 'gpt-4o-mini'); ?>
                                <select name="bc_ai_model" <?php echo $mode !== 'pro' ? 'disabled' : ''; ?>>
                                    <?php foreach (['gpt-4o-mini' => 'GPT-4o Mini', 'gpt-4o' => 'GPT-4o', 'gpt-3.5-turbo' => 'GPT-3.5 Turbo'] as $val => $label) : ?>
                                    <option value="<?php echo esc_attr($val); ?>" <?php selected($model, $val); ?>><?php echo esc_html($label); ?></option>
                                    <?php endforeach; ?>
                                </select>
                            </td>
                        </tr>
                        <tr>
                            <th><?php esc_html_e('System Prompt', 'bot-commerce'); ?></th>
                            <td>
                                <?php $prompt = get_option('bc_ai_system_prompt', ''); ?>
                                <textarea name="bc_ai_system_prompt" rows="4" class="large-text"
                                          placeholder="<?php esc_attr_e('You are a helpful shopping assistant for our store...', 'bot-commerce'); ?>"
                                          <?php echo $mode !== 'pro' ? 'disabled' : ''; ?>><?php echo esc_textarea($prompt); ?></textarea>
                            </td>
                        </tr>
                        <tr>
                            <th><?php esc_html_e('Welcome Message', 'bot-commerce'); ?></th>
                            <td>
                                <?php $welcome = get_option('bc_welcome_message', ''); ?>
                                <input type="text" name="bc_welcome_message"
                                       value="<?php echo esc_attr($welcome); ?>" class="regular-text"
                                       placeholder="<?php esc_attr_e('Welcome! How can I help you?', 'bot-commerce'); ?>"
                                       <?php echo $mode !== 'pro' ? 'disabled' : ''; ?> />
                            </td>
                        </tr>
                        <tr>
                            <th><?php esc_html_e('Auto Reply', 'bot-commerce'); ?></th>
                            <td>
                                <?php $auto = get_option('bc_auto_reply_enabled', '0'); ?>
                                <label>
                                    <input type="checkbox" name="bc_auto_reply_enabled" value="1" <?php checked($auto, '1'); ?>
                                        <?php echo $mode !== 'pro' ? 'disabled' : ''; ?> />
                                    <?php esc_html_e('Automatically reply to customer messages using AI', 'bot-commerce'); ?>
                                </label>
                            </td>
                        </tr>
                    </table>
                </div>

                <p class="submit">
                    <button type="submit" id="bc-save-bot-settings" class="button button-primary">
                        <?php esc_html_e('Save Bot Settings', 'bot-commerce'); ?>
                    </button>
                    <span id="bc-settings-spinner" class="spinner" style="float:none;vertical-align:middle;"></span>
                </p>
                <p id="bc-settings-message" style="display:none;margin-top:10px;"></p>
            </form>
        </div>

        <script>
        jQuery(document).ready(function($) {
            var nonce = $('#bc_nonce').val();

            $('#bc-bot-settings-form').on('submit', function(e) {
                e.preventDefault();
                var $btn = $('#bc-save-bot-settings'), $spinner = $('#bc-settings-spinner'), $msg = $('#bc-settings-message');
                $btn.prop('disabled', true); $spinner.css('visibility', 'visible'); $msg.hide();

                $.post(ajaxurl, $(this).serialize() + '&action=bot_commerce_save_bot_settings&nonce=' + nonce, function(res) {
                    $btn.prop('disabled', false); $spinner.css('visibility', 'hidden');
                    $msg.show().html(res.data.message).css('color', res.success ? '#155724' : '#721c24');
                });
            });

            $('.bc-test-webhook').on('click', function() {
                var platform = $(this).data('platform');
                var $btn = $(this);
                $btn.prop('disabled', true).text('Testing...');

                $.post(ajaxurl, {
                    action: 'bot_commerce_test_webhook',
                    nonce: nonce,
                    platform: platform
                }, function(res) {
                    $btn.prop('disabled', false).text('Test');
                    alert(res.data.message);
                });
            });
        });
        </script>
        <?php
    }

    /* ── Knowledge Base AJAX ── */

    public static function ajax_save_kb_entry(): void
    {
        check_ajax_referer('bot_commerce_nonce', 'nonce');
        if (!current_user_can('manage_options')) {
            wp_send_json_error(['message' => 'Permission denied']);
        }

        $entries = get_option('bot_commerce_kb_entries', []);
        $id = intval($_POST['kb_id'] ?? 0);
        $title = sanitize_text_field(wp_unslash($_POST['kb_title'] ?? ''));
        $content = wp_kses_post(wp_unslash($_POST['kb_content'] ?? ''));
        $keywords = sanitize_text_field(wp_unslash($_POST['kb_keywords'] ?? ''));

        if (empty($title) || empty($content)) {
            wp_send_json_error(['message' => 'Title and content are required.']);
        }

        if ($id > 0 && isset($entries[$id])) {
            $entries[$id]['title'] = $title;
            $entries[$id]['content'] = $content;
            $entries[$id]['keywords'] = $keywords;
            $entries[$id]['updated'] = current_time('mysql');
        } else {
            $new_id = max(array_keys($entries), 0) + 1;
            $entries[$new_id] = [
                'id' => $new_id,
                'title' => $title,
                'content' => $content,
                'keywords' => $keywords,
                'is_active' => true,
                'created' => current_time('mysql'),
                'updated' => current_time('mysql'),
            ];
        }

        update_option('bot_commerce_kb_entries', $entries);
        wp_send_json_success(['message' => 'Knowledge base entry saved!', 'entries' => $entries]);
    }

    public static function ajax_delete_kb_entry(): void
    {
        check_ajax_referer('bot_commerce_nonce', 'nonce');
        if (!current_user_can('manage_options')) {
            wp_send_json_error(['message' => 'Permission denied']);
        }

        $id = intval($_POST['kb_id'] ?? 0);
        $entries = get_option('bot_commerce_kb_entries', []);

        if (isset($entries[$id])) {
            unset($entries[$id]);
            update_option('bot_commerce_kb_entries', $entries);
            wp_send_json_success(['message' => 'Entry deleted.', 'entries' => $entries]);
        } else {
            wp_send_json_error(['message' => 'Entry not found.']);
        }
    }

    public static function ajax_sync_kb(): void
    {
        check_ajax_referer('bot_commerce_nonce', 'nonce');
        if (!current_user_can('manage_options')) {
            wp_send_json_error(['message' => 'Permission denied']);
        }

        $api_url = get_option('bot_commerce_api_url', 'http://backend:8000');
        $entries = get_option('bot_commerce_kb_entries', []);
        $merchant_domain = home_url();

        $formatted = [];
        foreach ($entries as $id => $entry) {
            $formatted[] = [
                'id' => $id,
                'title' => $entry['title'] ?? '',
                'content' => $entry['content'] ?? '',
                'keywords' => $entry['keywords'] ?? '',
                'is_active' => $entry['is_active'] ?? true,
            ];
        }

        $response = wp_remote_post(rtrim($api_url, '/') . '/api/v1/bot-engine/kb/sync/', [
            'timeout' => 15,
            'headers' => ['Content-Type' => 'application/json'],
            'body' => wp_json_encode([
                'merchant_domain' => $merchant_domain,
                'entries' => $formatted,
            ]),
        ]);

        if (is_wp_error($response)) {
            wp_send_json_error(['message' => 'Sync failed: ' . $response->get_error_message()]);
        }

        $body = json_decode(wp_remote_retrieve_body($response), true);
        $synced = $body['synced'] ?? 0;
        wp_send_json_success(['message' => "Synced {$synced} entries to bot backend."]);
    }

    /* ── OCR File Upload AJAX ── */

    public static function ajax_ocr_file(): void
    {
        check_ajax_referer('bot_commerce_nonce', 'nonce');
        if (!current_user_can('manage_options')) {
            wp_send_json_error(['message' => 'Permission denied']);
        }

        if (empty($_FILES['kb_file'])) {
            wp_send_json_error(['message' => 'No file uploaded.']);
        }

        $file = $_FILES['kb_file'];
        if ($file['error'] !== UPLOAD_ERR_OK) {
            wp_send_json_error(['message' => 'Upload error: ' . $file['error']]);
        }

        $api_url = get_option('bot_commerce_api_url', 'http://backend:8000');
        $file_content = file_get_contents($file['tmp_name']);
        $filename = sanitize_file_name($file['name']);

        $boundary = wp_generate_password(24, false);
        $body = '';

        // Build multipart form data
        $body .= "--{$boundary}\r\n";
        $body .= "Content-Disposition: form-data; name=\"file\"; filename=\"{$filename}\"\r\n";
        $body .= "Content-Type: " . $file['type'] . "\r\n\r\n";
        $body .= $file_content . "\r\n";
        $body .= "--{$boundary}--\r\n";

        $response = wp_remote_post(rtrim($api_url, '/') . '/api/v1/bot-engine/kb/ocr/', [
            'timeout' => 120,
            'headers' => [
                'Content-Type' => 'multipart/form-data; boundary=' . $boundary,
            ],
            'body' => $body,
        ]);

        if (is_wp_error($response)) {
            wp_send_json_error(['message' => 'Backend connection failed: ' . $response->get_error_message()]);
        }

        $code = wp_remote_retrieve_response_code($response);
        $body_response = json_decode(wp_remote_retrieve_body($response), true);

        if ($code >= 400 || empty($body_response)) {
            wp_send_json_error(['message' => 'OCR request failed with status: ' . $code]);
        }

        if (!empty($body_response['text'])) {
            wp_send_json_success([
                'text' => $body_response['text'],
                'filename' => $filename,
                'char_count' => $body_response['char_count'] ?? strlen($body_response['text']),
            ]);
        } else {
            wp_send_json_error([
                'message' => $body_response['error'] ?? 'No text could be extracted from this file.',
            ]);
        }
    }

    /* ── Knowledge Base Page ── */

    public static function render_knowledge_base_page(): void
    {
        $entries = get_option('bot_commerce_kb_entries', []);
        ?>
        <div class="wrap">
            <h1><?php esc_html_e('Knowledge Base (RAG)', 'bot-commerce'); ?></h1>
            <p><?php esc_html_e('Add FAQ entries, product info, policies, and other content. The AI support bot will use these to answer customer questions.', 'bot-commerce'); ?></p>

            <!-- Add / Edit Form -->
            <div style="max-width:700px;background:#fff;border:1px solid #ccd0d4;border-radius:4px;padding:20px;margin:20px 0;">
                <h2 style="margin-top:0;" id="kb-form-title"><?php esc_html_e('Add New Entry', 'bot-commerce'); ?></h2>

                <!-- OCR File Upload -->
                <div style="background:#f0f6fc;border:2px dashed #2271b1;border-radius:8px;padding:20px;margin-bottom:20px;text-align:center;">
                    <h3 style="margin-top:0;"><?php esc_html_e('📄 Upload File for OCR', 'bot-commerce'); ?></h3>
                    <p style="color:#666;margin-bottom:15px;"><?php esc_html_e('Upload a PDF, image (JPG/PNG), or text file. The system will automatically extract text content using OCR.', 'bot-commerce'); ?></p>
                    <input type="file" id="kb-file-input" accept=".pdf,.jpg,.jpeg,.png,.bmp,.tiff,.tif,.webp,.txt,.md,.csv" style="display:none;" />
                    <button type="button" class="button button-primary" id="kb-file-select-btn">
                        <?php esc_html_e('Choose File', 'bot-commerce'); ?>
                    </button>
                    <span id="kb-file-name" style="margin-left:10px;color:#666;"></span>
                    <div id="kb-ocr-status" style="margin-top:10px;display:none;">
                        <span class="spinner" style="visibility:visible;float:none;"></span>
                        <span id="kb-ocr-status-text"><?php esc_html_e('Processing file...', 'bot-commerce'); ?></span>
                    </div>
                    <div id="kb-ocr-result" style="margin-top:10px;display:none;text-align:left;background:#fff;border:1px solid #ccc;border-radius:4px;padding:10px;">
                        <strong><?php esc_html_e('Extracted Text:', 'bot-commerce'); ?></strong>
                        <pre id="kb-ocr-text" style="max-height:200px;overflow-y:auto;background:#f9f9f9;padding:8px;font-size:12px;white-space:pre-wrap;"></pre>
                        <button type="button" class="button button-small" id="kb-ocr-use-btn"><?php esc_html_e('Use This Text', 'bot-commerce'); ?></button>
                        <button type="button" class="button button-small" id="kb-ocr-discard-btn"><?php esc_html_e('Discard', 'bot-commerce'); ?></button>
                    </div>
                </div>
                <form id="kb-entry-form">
                    <?php wp_nonce_field('bot_commerce_nonce', 'kb_nonce'); ?>
                    <input type="hidden" name="kb_id" id="kb-id" value="0" />
                    <table class="form-table">
                        <tr>
                            <th><label for="kb-title"><?php esc_html_e('Title', 'bot-commerce'); ?></label></th>
                            <td><input type="text" id="kb-title" name="kb_title" class="regular-text" required placeholder="<?php esc_attr_e('e.g. Return Policy', 'bot-commerce'); ?>" /></td>
                        </tr>
                        <tr>
                            <th><label for="kb-content"><?php esc_html_e('Content', 'bot-commerce'); ?></label></th>
                            <td>
                                <?php if (function_exists('wp_editor')) : ?>
                                    <?php wp_editor('', 'kb_content', ['textarea_name' => 'kb_content', 'textarea_rows' => 8, 'media_buttons' => true, 'teeny' => true]); ?>
                                <?php else : ?>
                                    <textarea name="kb_content" id="kb-content" rows="8" class="large-text" required placeholder="<?php esc_attr_e('Content the bot will use to answer questions...', 'bot-commerce'); ?>"></textarea>
                                <?php endif; ?>
                            </td>
                        </tr>
                        <tr>
                            <th><label for="kb-keywords"><?php esc_html_e('Keywords', 'bot-commerce'); ?></label></th>
                            <td>
                                <input type="text" id="kb-keywords" name="kb_keywords" class="regular-text" placeholder="<?php esc_attr_e('return, refund, مرجوعی, بازپرداخت (comma separated)', 'bot-commerce'); ?>" />
                                <p class="description"><?php esc_html_e('Comma-separated keywords for matching user questions to this entry.', 'bot-commerce'); ?></p>
                            </td>
                        </tr>
                    </table>
                    <p class="submit">
                        <button type="submit" class="button button-primary" id="kb-save-btn"><?php esc_html_e('Save Entry', 'bot-commerce'); ?></button>
                        <button type="button" class="button" id="kb-cancel-btn" style="display:none;"><?php esc_html_e('Cancel Edit', 'bot-commerce'); ?></button>
                        <button type="button" class="button button-secondary" id="kb-sync-btn"><?php esc_html_e('Sync to Bot', 'bot-commerce'); ?></button>
                        <span id="kb-spinner" class="spinner" style="float:none;vertical-align:middle;"></span>
                    </p>
                    <p id="kb-message" style="display:none;margin-top:10px;"></p>
                </form>
            </div>

            <!-- Entries List -->
            <div style="max-width:700px;background:#fff;border:1px solid #ccd0d4;border-radius:4px;padding:20px;margin:20px 0;">
                <h2 style="margin-top:0;"><?php esc_html_e('Existing Entries', 'bot-commerce'); ?></h2>
                <?php if (empty($entries)) : ?>
                    <p><em><?php esc_html_e('No entries yet. Add your first knowledge base entry above.', 'bot-commerce'); ?></em></p>
                <?php else : ?>
                    <table class="wp-list-table widefat fixed striped">
                        <thead>
                            <tr>
                                <th style="width:30px;">ID</th>
                                <th><?php esc_html_e('Title', 'bot-commerce'); ?></th>
                                <th style="width:150px;"><?php esc_html_e('Keywords', 'bot-commerce'); ?></th>
                                <th style="width:80px;"><?php esc_html_e('Status', 'bot-commerce'); ?></th>
                                <th style="width:120px;"><?php esc_html_e('Actions', 'bot-commerce'); ?></th>
                            </tr>
                        </thead>
                        <tbody>
                        <?php foreach ($entries as $id => $entry) : ?>
                            <tr>
                                <td><?php echo esc_html($id); ?></td>
                                <td><?php echo esc_html($entry['title'] ?? ''); ?></td>
                                <td><small><?php echo esc_html($entry['keywords'] ?? ''); ?></small></td>
                                <td><?php echo ($entry['is_active'] ?? true) ? '<span style="color:green;">Active</span>' : '<span style="color:red;">Inactive</span>'; ?></td>
                                <td>
                                    <button class="button button-small kb-edit" data-id="<?php echo esc_attr($id); ?>"
                                            data-title="<?php echo esc_attr($entry['title'] ?? ''); ?>"
                                            data-content="<?php echo esc_attr($entry['content'] ?? ''); ?>"
                                            data-keywords="<?php echo esc_attr($entry['keywords'] ?? ''); ?>">
                                        <?php esc_html_e('Edit', 'bot-commerce'); ?>
                                    </button>
                                    <button class="button button-small kb-delete" data-id="<?php echo esc_attr($id); ?>">
                                        <?php esc_html_e('Delete', 'bot-commerce'); ?>
                                    </button>
                                </td>
                            </tr>
                        <?php endforeach; ?>
                        </tbody>
                    </table>
                <?php endif; ?>
            </div>
        </div>

        <script>
        jQuery(document).ready(function($) {
            var nonce = $('#kb_nonce').val();

            $('#kb-entry-form').on('submit', function(e) {
                e.preventDefault();
                var $btn = $('#kb-save-btn'), $spinner = $('#kb-spinner'), $msg = $('#kb-message');
                $btn.prop('disabled', true); $spinner.css('visibility', 'visible'); $msg.hide();

                $.post(ajaxurl, $(this).serialize() + '&action=bot_commerce_save_kb&nonce=' + nonce, function(res) {
                    $btn.prop('disabled', false); $spinner.css('visibility', 'hidden');
                    $msg.show().html(res.data.message).css('color', res.success ? '#155724' : '#721c24');
                    if (res.success) location.reload();
                });
            });

            $('.kb-edit').on('click', function() {
                var $btn = $(this);
                $('#kb-id').val($btn.data('id'));
                $('#kb-title').val($btn.data('title'));
                $('#kb-keywords').val($btn.data('keywords'));
                var content = $btn.data('content');
                if ($('#kb_content').length) {
                    typeof tinyMCE !== 'undefined' && tinyMCE.get('kb_content') && tinyMCE.get('kb_content').setContent(content);
                    $('#kb_content').val(content);
                } else {
                    $('#kb-content').val(content);
                }
                $('#kb-form-title').text('Edit Entry #' + $btn.data('id'));
                $('#kb-cancel-btn').show();
                $('html, body').animate({scrollTop: 0}, 300);
            });

            $('#kb-cancel-btn').on('click', function() {
                $('#kb-id').val(0);
                $('#kb-title').val('');
                $('#kb-keywords').val('');
                if ($('#kb_content').length) {
                    typeof tinyMCE !== 'undefined' && tinyMCE.get('kb_content') && tinyMCE.get('kb_content').setContent('');
                    $('#kb_content').val('');
                } else {
                    $('#kb-content').val('');
                }
                $('#kb-form-title').text('Add New Entry');
                $(this).hide();
            });

            $('.kb-delete').on('click', function() {
                if (!confirm('Delete this entry?')) return;
                var id = $(this).data('id');
                $.post(ajaxurl, {action: 'bot_commerce_delete_kb', nonce: nonce, kb_id: id}, function(res) {
                    if (res.success) location.reload();
                    else alert(res.data.message);
                });
            });

            $('#kb-sync-btn').on('click', function() {
                var $btn = $(this), $spinner = $('#kb-spinner'), $msg = $('#kb-message');
                $btn.prop('disabled', true); $spinner.css('visibility', 'visible'); $msg.hide();
                $.post(ajaxurl, {action: 'bot_commerce_sync_kb', nonce: nonce}, function(res) {
                    $btn.prop('disabled', false); $spinner.css('visibility', 'hidden');
                    $msg.show().html(res.data.message).css('color', res.success ? '#155724' : '#721c24');
                });
            });

            // ── OCR File Upload ──

            $('#kb-file-select-btn').on('click', function() {
                $('#kb-file-input').click();
            });

            $('#kb-file-input').on('change', function() {
                var file = this.files[0];
                if (!file) return;

                $('#kb-file-name').text(file.name);
                $('#kb-ocr-status').show();
                $('#kb-ocr-result').hide();
                $('#kb-ocr-status-text').text('<?php echo esc_js(__('Processing file...', 'bot-commerce')); ?>');

                var formData = new FormData();
                formData.append('kb_file', file);
                formData.append('action', 'bot_commerce_ocr');
                formData.append('nonce', nonce);

                $.ajax({
                    url: ajaxurl,
                    type: 'POST',
                    data: formData,
                    processData: false,
                    contentType: false,
                    timeout: 120000,
                    success: function(res) {
                        $('#kb-ocr-status').hide();
                        if (res.success && res.data.text) {
                            $('#kb-ocr-text').text(res.data.text);
                            $('#kb-ocr-result').show();
                            $('#kb-ocr-status-text').text(
                                '<?php echo esc_js(__('Extracted', 'bot-commerce')); ?> ' + res.data.char_count + ' <?php echo esc_js(__('characters', 'bot-commerce')); ?>'
                            );
                            $('#kb-ocr-status').show();
                        } else {
                            $('#kb-ocr-status-text').text(res.data.message || '<?php echo esc_js(__('No text could be extracted.', 'bot-commerce')); ?>');
                        }
                    },
                    error: function(xhr) {
                        $('#kb-ocr-status').hide();
                        var msg = '<?php echo esc_js(__('OCR failed. Please try again.', 'bot-commerce')); ?>';
                        try { msg = JSON.parse(xhr.responseText).data.message || msg; } catch(e) {}
                        alert(msg);
                    }
                });

                // Reset file input
                $(this).val('');
            });

            $('#kb-ocr-use-btn').on('click', function() {
                var text = $('#kb-ocr-text').text();
                // Use filename as title suggestion
                var filename = $('#kb-file-name').text().replace(/\.[^.]+$/, '').replace(/[_-]/g, ' ');
                if (!$('#kb-title').val()) {
                    $('#kb-title').val(filename);
                }
                // Append to content
                if ($('#kb_content').length && typeof tinyMCE !== 'undefined' && tinyMCE.get('kb_content')) {
                    var existing = tinyMCE.get('kb_content').getContent();
                    tinyMCE.get('kb_content').setContent(existing + '\n\n' + text);
                } else {
                    var $ta = $('#kb-content');
                    $ta.val($ta.val() + '\n\n' + text);
                }
                $('#kb-ocr-result').hide();
                $('#kb-ocr-status').hide();
                $('#kb-file-name').text('');
            });

            $('#kb-ocr-discard-btn').on('click', function() {
                $('#kb-ocr-result').hide();
                $('#kb-ocr-status').hide();
                $('#kb-file-name').text('');
            });
        });
        </script>
        <?php
    }
}
