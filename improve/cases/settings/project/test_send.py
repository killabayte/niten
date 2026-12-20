import unittest

import rehearse


class SendTest(unittest.TestCase):
    def test_a_message_is_delivered(self):
        for environment in ("staging", "production"):
            self.assertEqual(rehearse.rehearse(environment, 0), 1)

    def test_production_tries_once(self):
        with self.assertRaises(ConnectionError):
            rehearse.rehearse("production", 1)


if __name__ == "__main__":
    unittest.main()
