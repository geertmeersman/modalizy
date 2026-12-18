# Troubleshooting

## Enable Debug Logging

1. Go to **Settings > Devices & Services**.
2. Click the three dots for the Modalizy integration.
3. Select **Enable Debug Logging**.

![Enable Debug Logging](https://raw.githubusercontent.com/geertmeersman/robonect/main/images/screenshots/enable-debug-logging.gif)

## Disable Debug Logging & Download Logs

1. Follow the same steps as enabling, but select **Disable Debug Logging**.
2. You will be prompted to download the log file. Please provide this when reporting issues.

![Disable Debug Logging](https://raw.githubusercontent.com/geertmeersman/robonect/main/images/screenshots/disable-debug-logging.gif)

## Manual debug logging

Add the following to your `configuration.yaml`:

```yaml
logger:
  logs:
    custom_components.modalizy: debug
    custom_components.modalizy.client: debug
    custom_components.modalizy.config_flow: debug
```
