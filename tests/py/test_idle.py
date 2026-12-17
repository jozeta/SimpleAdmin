import unittest

from tests.helpers import load_built_python

sa = load_built_python()


class Clock:
    def __init__(self):
        self.t = 500.0

    def __call__(self):
        return self.t


class IdleTrackerTests(unittest.TestCase):
    def test_idle_expiry_fake_clock(self):
        clock = Clock()
        idle = sa.IdleTracker(60, now=clock)
        self.assertEqual(idle.remaining(), 60)
        self.assertFalse(idle.expired())
        clock.t += 45
        self.assertEqual(idle.remaining(), 15)
        idle.touch()
        self.assertEqual(idle.remaining(), 60)
        clock.t += 59.5
        self.assertFalse(idle.expired())
        clock.t += 1
        self.assertTrue(idle.expired())
        self.assertEqual(idle.remaining(), 0)

    def test_idle_zero_never_expires(self):
        clock = Clock()
        idle = sa.IdleTracker(0, now=clock)
        clock.t += 10 ** 9
        self.assertIsNone(idle.remaining())
        self.assertFalse(idle.expired())
        idle.touch()
        self.assertIsNone(idle.remaining())


if __name__ == "__main__":
    unittest.main()
