import unittest

from sentinel import abi


class TestSelectors(unittest.TestCase):
    def test_verified_selectors(self):
        expected = {
            "token0()": "0x0dfe1681",
            "token1()": "0xd21220a7",
            "getReserves()": "0x0902f1ac",
            "totalSupply()": "0x18160ddd",
            "balanceOf(address)": "0x70a08231",
            "name()": "0x06fdde03",
            "symbol()": "0x95d89b41",
            "decimals()": "0x313ce567",
            "getAmountsOut(uint256,address[])": "0xd06ca61f",
            "getPair(address,address)": "0xe6a43905",
        }
        for sig, want in expected.items():
            self.assertEqual(abi.sel(sig), want, sig)


class TestCodec(unittest.TestCase):
    def test_address_roundtrip(self):
        addr = "0xbb4cdb9cbd36b01bd1cbaebf2de08d9173bc095c"
        word = abi.encode_address(addr)
        self.assertEqual(abi.decode_address("0x" + word), addr)

    def test_uint_roundtrip(self):
        word = abi.encode_uint256(123456789)
        self.assertEqual(abi.decode_uint256("0x" + word), 123456789)

    def test_string_decode(self):
        text = b"Healthy Token"
        data = ("0x" + abi.encode_uint256(32) + abi.encode_uint256(len(text))
                + text.hex().ljust(64, "0"))
        self.assertEqual(abi.decode_string(data), "Healthy Token")

    def test_bytes32_string_decode(self):
        raw = b"OLD" + b"\x00" * 29
        self.assertEqual(abi.decode_string("0x" + raw.hex()), "OLD")

    def test_reserves_decode(self):
        data = ("0x" + abi.encode_uint256(111) + abi.encode_uint256(222)
                + abi.encode_uint256(333))
        self.assertEqual(abi.decode_reserves(data), (111, 222, 333))

    def test_amounts_array_decode(self):
        data = ("0x" + abi.encode_uint256(32) + abi.encode_uint256(2)
                + abi.encode_uint256(1000) + abi.encode_uint256(900))
        self.assertEqual(abi.decode_uint256_array(data), [1000, 900])

    def test_get_amounts_out_data_shape(self):
        data = abi.get_amounts_out_data(
            10 ** 18, ["0x" + "aa" * 20, abi.WBNB])
        self.assertTrue(data.startswith("0xd06ca61f"))
        # selector + amount + offset + len + 2 addresses
        self.assertEqual(len(data), 10 + 64 * 5)


if __name__ == "__main__":
    unittest.main()
