import json
import os

from hyperliquid.utils.types import Cloid

import privy
from hyperliquid.exchange import Exchange
from hyperliquid.info import Info
from hyperliquid.utils import constants

def main():
    client = privy.PrivyHTTPClient(
        app_id= os.getenv("PRIVY_APP_ID"),
        app_secret= os.getenv("PRIVY_APP_SECRET"),
        authorization_key=os.getenv("PRIVY_APP_AUTH_KEY")
    )

    wallet_id = ""
    wallet_address = ""
    account = privy.create_eth_account(client, wallet_address, wallet_id)
    exchange = Exchange(account, constants.MAINNET_API_URL, account_address=wallet_address)

    cloid = Cloid.from_int(100000)
    pair = "ETH"
    order_result = exchange.order(pair, True, 0.03, 3900, {"limit": {"tif": "Gtc"}}, cloid=cloid)
    print(json.dumps(order_result, indent=2))
    # {
    #     "status": "ok",
    #     "response": {
    #         "type": "order",
    #         "data": {
    #             "statuses": [
    #                 {
    #                     "resting": {
    #                         "oid": 171407142979
    #                     }
    #                 }
    #             ]
    #         }
    #     }
    # }

    # result = exchange.cancel_by_cloid(pair, cloid)
    # print(json.dumps(order_result, indent=2))

    # orders = [
    #     {
    #         "coin": pair,
    #         "is_buy": False,
    #         "sz": 0.02,
    #         "limit_px": 4100,
    #         "order_type": {"trigger": {"triggerPx": 4800, "isMarket": True, "tpsl": "sl"}},
    #         "reduce_only": True,
    #     },
    #
    # ]
    #
    # result = exchange.bulk_orders(orders)
    # print(json.dumps(result, indent=2))



if __name__ == "__main__":
    main()