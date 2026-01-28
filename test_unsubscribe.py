import json
import unittest
from unittest.mock import AsyncMock

from core.solana_client import SolanaClient


class SolanaClientUnsubscribeTest(unittest.IsolatedAsyncioTestCase):
    async def test_unsubscribe_cleans_pool_state(self):
        """Ensure unsubscribe sends RPC calls and cleans tracking maps."""
        mint = "TestMint111111111111111111111111111111111"
        pool_a = "PoolAddressAAA"
        pool_b = "PoolAddressBBB"

        client = SolanaClient(on_price_update=lambda *_: None)
        client.running = True
        client.connection = AsyncMock()

        # Seed tracking state
        client.subscribed_mints.add(mint)
        client.pool_to_mint = {pool_a: mint, pool_b: mint}
        client.subscription_ids = {pool_a: 101, pool_b: 202}
        client.pool_info = {pool_a: object(), pool_b: object()}
        client.pending_subscriptions = {999: pool_a}

        result = await client.unsubscribe_from_mint(mint)

        self.assertEqual(result["status"], "unsubscribed")
        self.assertEqual(result["pools_removed"], 2)
        self.assertFalse(client.pool_to_mint)
        self.assertFalse(client.subscription_ids)
        self.assertFalse(client.pool_info)
        self.assertNotIn(mint, client.subscribed_mints)
        self.assertFalse(client.pending_subscriptions)

        # Validate RPC payloads
        sent_payloads = [json.loads(call.args[0]) for call in client.connection.send.call_args_list]
        self.assertEqual(len(sent_payloads), 2)
        self.assertTrue(all(payload["method"] == "accountUnsubscribe" for payload in sent_payloads))
        params_sent = [payload["params"][0] for payload in sent_payloads]
        self.assertCountEqual(params_sent, [101, 202])


if __name__ == "__main__":
    unittest.main()

