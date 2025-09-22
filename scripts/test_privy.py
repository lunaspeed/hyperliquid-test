import json
import os

import privy
from hyperliquid.exchange import Exchange
from hyperliquid.info import Info
from hyperliquid.utils import constants

def main():
    client = privy.PrivyHTTPClient(
        app_id= os.getenv("PRIVY_APP_ID"),
        app_secret= os.getenv("PRIVY_APP_SECRET")
    )

    wallet_id = ""
    wallet_address = ""
    account = privy.create_eth_account(client, wallet_address, wallet_id)
    exchange = Exchange(account, constants.MAINNET_API_URL, account_address=wallet_address)

    order_result = exchange.order("ETH", True, 0.02, 4000, {"limit": {"tif": "Gtc"}})
    print(json.dumps(order_result, indent=2))


if __name__ == "__main__":
    main()