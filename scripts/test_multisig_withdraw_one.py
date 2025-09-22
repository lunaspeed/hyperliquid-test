import json
from typing import List

import hyperliquid

from hyperliquid.exchange import Exchange
from hyperliquid.utils import constants
from hyperliquid.utils.signing import (
    sign_multi_sig_user_signed_action_payload,
    WITHDRAW_SIGN_TYPES, OrderRequest, order_request_to_order_wire, OrderWire, get_timestamp_ms,
    order_wires_to_order_action, user_signed_payload, sign_inner
)
import eth_account
from eth_account.signers.local import LocalAccount

from utils.logger import setup_logging

def sign_user_signed_action(wallet, action, payload_types, primary_type, is_mainnet):
    # signatureChainId is the chain used by the wallet to sign and can be any chain.
    # hyperliquidChain determines the environment and prevents replaying an action on a different chain.
    # action["signatureChainId"] = "0x66eee"
    # action["hyperliquidChain"] = "Mainnet" if is_mainnet else "Testnet"
    data = user_signed_payload(primary_type, payload_types, action)
    return sign_inner(wallet, data)

hyperliquid.utils.signing.sing_user_signed_action = sign_user_signed_action

def build_withdraw_action(amount: float, destination: str, timestamp: int) -> dict:
    return {
        "amount": str(amount),
        "destination": destination,
        "hyperliquidChain": "Mainnet",
        "signatureChainId": "0x66eee",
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
    multisig_user_address = ""
    account: LocalAccount = eth_account.Account.from_key("")
    signer_address = account.address
    exchange: Exchange = Exchange(account, constants.MAINNET_API_URL,
                                       account_address=multisig_user_address)

    # Build inner withdraw action
    from hyperliquid.utils.signing import get_timestamp_ms
    nonce = get_timestamp_ms()
    inner_action = build_withdraw_action(2, destination="ddd", timestamp=nonce)

    # Each authorized signer signs the inner action payload
    is_mainnet = True
    # The sign types for withdraw are provided by the SDK as WITHDRAW_SIGN_TYPES
    # Each signature is EIP-712 over the inner payload, augmented with payloadMultiSigUser and outerSigner
    sig1 = sign_multi_sig_user_signed_action_payload(
        account,
        inner_action,
        is_mainnet,
        WITHDRAW_SIGN_TYPES,
        "HyperliquidTransaction:Withdraw",
        payload_multi_sig_user=multisig_user_address,
        outer_signer=signer_address,
    )

    signatures = [sig1]

    logger.info(f"signatures: {signatures}")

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
