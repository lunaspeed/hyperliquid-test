import json
import os
from typing import List

import hyperliquid

import privy
from hyperliquid.exchange import Exchange
from hyperliquid.utils import constants
from hyperliquid.utils.signing import (
    sign_multi_sig_user_signed_action_payload,
    WITHDRAW_SIGN_TYPES, OrderRequest, order_request_to_order_wire, OrderWire, get_timestamp_ms,
    order_wires_to_order_action, user_signed_payload, sign_inner
)

from utils.logger import setup_logging

"""
Example: withdraw_from_bridge using Hyperliquid multisig.

Prerequisites:
- Your HL account has been converted to a multisig user via Exchange.convert_to_multi_sig_user
  with authorized users including mult_1 and mult_2 and an appropriate threshold (e.g., 2).
- You have access to two signing wallets (mult_1 and mult_2). In this example we use Privy-backed
  EOAs created via privy.create_eth_account.

Flow:
1) Build the inner withdraw action: { type: "withdraw3", destination, amount, time }
2) Each signer (mult_1 and mult_2) signs the inner action using sign_multi_sig_user_signed_action_payload
3) Submit the outer multi_sig action via Exchange.multi_sig with the collected signatures

Note: Exchange.withdraw_from_bridge() is for single-sig accounts. For multisig accounts,
      use Exchange.multi_sig with an inner withdraw action and signatures as below.
"""

def build_withdraw_action(amount: float, destination: str, timestamp: int) -> dict:
    return {
        "destination": destination,
        "amount": str(amount),
        # "hyperliquidChain": "Mainnet",
        # "signatureChainId": "0xa4b1",
        "time": timestamp,
        "type": "withdraw3",
    }

# def sign_user_signed_action(wallet, action, payload_types, primary_type, is_mainnet):
#     # signatureChainId is the chain used by the wallet to sign and can be any chain.
#     # hyperliquidChain determines the environment and prevents replaying an action on a different chain.
#     action["signatureChainId"] = "0xa4b1"
#     action["hyperliquidChain"] = "Mainnet"
#     data = user_signed_payload(primary_type, payload_types, action)
#     return sign_inner(wallet, data)
#
# hyperliquid.utils.signing.sign_user_signed_action = sign_user_signed_action

def build_order_action(exchange, order: OrderRequest) -> any:

    order_wires: List[OrderWire] = [
        order_request_to_order_wire(order, exchange.info.name_to_asset(order["coin"]))
    ]
    # timestamp = get_timestamp_ms()

    order_action = order_wires_to_order_action(order_wires)
    return order_action


def main():
    logger = setup_logging("multisig-test", "DEBUG", "multisig-test")
    # Privy client for fetching signers
    client = privy.PrivyHTTPClient(
        app_id= os.getenv("PRIVY_APP_ID"),
        app_secret= os.getenv("PRIVY_APP_SECRET")
    )

    # Multisig users (authorized users) — these are EOAs that will produce signatures
    mult_1_wallet_id = "xxx"
    mult_1_address = "aaa"

    mult_2_wallet_id = "xxx1"
    mult_2_address = "bbb"

    # The multisig account user address on Hyperliquid (the multiSigUser)
    multisig_user_address = "ccc"  # e.g., the HL account address after conversion

    # Outer sender account used to submit the multi_sig action; can be any of the authorized users
    outer_sender_wallet_id = mult_1_wallet_id
    outer_sender_address = mult_1_address

    # Create EthAccount objects via Privy
    mult_1 = privy.create_eth_account(client, mult_1_address, mult_1_wallet_id)
    mult_2 = privy.create_eth_account(client, mult_2_address, mult_2_wallet_id)
    outer_sender = privy.create_eth_account(client, outer_sender_address, outer_sender_wallet_id)

    # Exchange instance uses the outer_sender as the wallet and sets account_address to the multisig user
    exchange = Exchange(outer_sender, constants.MAINNET_API_URL, account_address=multisig_user_address)

    # Build inner withdraw action
    from hyperliquid.utils.signing import get_timestamp_ms
    nonce = get_timestamp_ms()
    inner_action = build_withdraw_action(2, destination="dddd", timestamp=nonce)

    # Each authorized signer signs the inner action payload
    is_mainnet = True
    # The sign types for withdraw are provided by the SDK as WITHDRAW_SIGN_TYPES
    # Each signature is EIP-712 over the inner payload, augmented with payloadMultiSigUser and outerSigner
    sig1 = sign_multi_sig_user_signed_action_payload(
        mult_1,
        inner_action,
        is_mainnet,
        WITHDRAW_SIGN_TYPES,
        "HyperliquidTransaction:Withdraw",
        payload_multi_sig_user=multisig_user_address,
        outer_signer=outer_sender_address,
    )
    sig2 = sign_multi_sig_user_signed_action_payload(
        mult_2,
        inner_action,
        is_mainnet,
        WITHDRAW_SIGN_TYPES,
        "HyperliquidTransaction:Withdraw",
        payload_multi_sig_user=multisig_user_address,
        outer_signer=outer_sender_address,
    )

    signatures = [sig1, sig2]

    logger.info(f"signatures: {signatures}")

    inner_action["signatureChainId"] = "0x66eee"
    inner_action["hyperliquidChain"] = "Mainnet"

    # Submit the multi_sig action. For simple user-signed actions like withdraw, vault_address can be None
    result = exchange.multi_sig(
        multi_sig_user=multisig_user_address,
        inner_action=inner_action,
        signatures=signatures,
        nonce=nonce,
        vault_address=None,
    )

    logger.info(json.dumps(result, indent=2))





if __name__ == "__main__":
    main()
