# PriceWatch India (personal-use Chrome extension)

## Install
1. Extract this ZIP to a permanent folder.
2. Open `chrome://extensions` in Chrome.
3. Enable **Developer mode**.
4. Click **Load unpacked** and select the extracted `pricewatch-india` folder.
5. Pin PriceWatch India to the Chrome toolbar.

## Use
- For NSE stocks use `RELIANCE.NS`, `TCS.NS`, etc. For BSE use `.BO` (e.g. `INFY.BO`). Symbols must be recognized by Yahoo Finance.
- Gold spot is INR/gram and silver spot is INR/kilogram, derived from Gold API's INR/troy-ounce quotes.
- Set a target and choose at/above or at/below. Alerts fire once when first observed beyond the threshold and rearm when a later observed price returns to the safe side.
- Use **Refresh now** to test retrieval and **Test alert** to test desktop notifications.
- If a provider rejects a request, the alert shows an error and does not invent a price.

## Important limitations
- Yahoo Finance chart API is unofficial and can reject requests, throttle or change without warning. NSE/BSE quote freshness varies.
- MCX futures are listed as an option but are **not yet connected** to a verified free data feed. They show a clear error, not a spot-price substitute. Do not rely on MCX alerts until a data provider is integrated.
- Gold API `/price/XAU/INR` and `/price/XAG/INR` are used. If INR is not supported for your request, the extension displays an error rather than silently mispricing.
- Monitoring runs only while Chrome is active; sleep/offline periods may miss a crossing. Checks and source quotes can be delayed.
- No broker integration, trading, or guarantee of alert delivery. No API keys required for the currently connected sources.
- For personal research and notifications, not execution or financial advice.

## Files
- `manifest.json`: Chrome Manifest V3 permissions
- `background.js`: periodic checking, threshold state and notifications
- `prices.js`: provider integrations and unit conversion
- `popup.html`, `popup.css`, `popup.js`: interface

## Troubleshooting
Go to `chrome://extensions` > PriceWatch India > **Service worker** > Inspect to view errors. If a quote fails, first check the ticker and whether the source is reachable. Chrome/OS notification settings must allow notifications.
