# 3-Step Launch Guide — SEC EDGAR XBRL Normalizer

Everything in this folder is **ready to deploy** (`Dockerfile`, `render.yaml`, tests, OpenAPI docs, and x402 middleware). The only steps left require your personal accounts:

## 1. Push this folder to GitHub
1. Create a new empty repository on https://github.com/new named `sec-edgar-xbrl-normalizer`.
2. In PowerShell inside this `product/` folder, run:
   ```powershell
   git remote add origin https://github.com/<YOUR-USERNAME>/sec-edgar-xbrl-normalizer.git
   git branch -M main
   git push -u origin main
   ```

## 2. Deploy on Render (Free starter tier)
1. Sign in at https://render.com with your GitHub account.
2. Click **New + → Blueprint** (or **Web Service**) and select `sec-edgar-xbrl-normalizer`.
3. Render automatically reads `render.yaml` and `Dockerfile`.
4. When prompted for `SEC_USER_AGENT`, enter:
   `SEC-EDGAR-XBRL-Normalizer/1.0 (your-real-email@example.com)`
5. Click **Apply / Deploy** — you'll get a public `https://sec-edgar-xbrl-normalizer.onrender.com` URL!

## 3. Turn on Payments
- **Easiest (bank payout): RapidAPI**
  1. Sign up as a provider at https://rapidapi.com/provider.
  2. Add your Render base URL and import `https://<your-render-url>/openapi.json` (RapidAPI builds all endpoint docs automatically!).
  3. Set pricing tiers (e.g., Free: 100 req/mo, Starter: \$9–\$29/mo, Pro: \$99/mo).
- **AI-to-AI native (USDC): x402**
  1. Set these env vars in Render:
     - `X402_ENABLED=true`
     - `X402_NETWORK=base`
     - `X402_ASSET=USDC`
     - `X402_PRICE=10000` *(e.g. \$0.01 in 6-decimal USDC units)*
     - `X402_PAY_TO=<your-wallet-address>`
     - `X402_PROVIDER_URL=<your-facilitator-url>`
