"""Tests of a module written in Nox (module.nox), from Python: run.nox runs them."""
import array
import inspect
import math
import random
import subprocess
import sys
import threading
import time
import types
import unittest

import module as m

try:
    import numpy as np
except ImportError:
    np = None
with_numpy = unittest.skipUnless(np, "no NumPy")


class Numbers(unittest.TestCase):
    def test_defaults_and_names(self):
        self.assertEqual(m.add(1), 11)
        self.assertEqual(m.add(1, 2), 3)
        self.assertEqual(m.add(b=1, a=2), 3)
        self.assertEqual(m.add(1, b=2), 3)
        self.assertIsNone(m.nothing())
        self.assertEqual(m.many(*range(11)), 55 + 12)

    def test_ranges(self):
        self.assertEqual(m.small(-128, 65535, 2**64 - 1), (-128, 65535, 2**64 - 1))
        for given in [(128, 0, 0), (-129, 0, 0), (0, 65536, 0), (0, -1, 0), (0, 0, 2**64), (0, 0, -1), (10**30, 0, 0)]:
            with self.assertRaises(OverflowError):
                m.small(*given)
        with self.assertRaisesRegex(OverflowError, r"small\(\) 'a': 128 doesn't fit in i8"):
            m.small(128, 0, 0)
        with self.assertRaises(TypeError):
            m.add(1.5)

    def test_floats_bools_none(self):
        self.assertEqual(m.half(3), 1.5)
        self.assertTrue(math.isinf(m.half(math.inf)))
        self.assertTrue(math.isnan(m.half(math.nan)))
        self.assertIs(m.opposite(True), False)
        with self.assertRaisesRegex(TypeError, "expected a bool, not 'int'"):
            m.opposite(1)
        self.assertIsNone(m.maybe())
        self.assertIsNone(m.maybe(None))
        self.assertEqual(m.maybe(41), 42)


class Text(unittest.TestCase):
    def test_text(self):
        self.assertEqual(m.length("héllo"), 6)
        self.assertEqual(m.length("a\0b"), 3)
        self.assertEqual(m.greet("Zoë 🦉"), "hello, Zoë 🦉")
        with self.assertRaises(TypeError):
            m.length(b"abc")
        with self.assertRaises(UnicodeEncodeError):
            m.length("\ud800")

    def test_bytes(self):
        for kind in (bytes, bytearray, memoryview):
            self.assertEqual(m.checksum(kind(b"\x01\x02\xff")), 258)
        self.assertEqual(m.reversed(b"abc"), b"cba")
        self.assertEqual(m.reversed(b""), b"")
        with self.assertRaisesRegex(TypeError, r"checksum\(\) 'data': expected an array of u8, not 'str'"):
            m.checksum("abc")


class Structs(unittest.TestCase):
    def test_tuples(self):
        self.assertEqual(m.swap((1, 2.5)), (2.5, 1))
        self.assertEqual(m.swap([1, 2.5]), (2.5, 1))
        with self.assertRaisesRegex(ValueError, "expected 2 items, not 3"):
            m.swap((1, 2, 3))
        with self.assertRaises(TypeError):
            m.swap(5)

    def test_structs(self):
        self.assertEqual(m.moved({"x": 1}), {"x": 2.0, "y": 0.5, "name": None})
        self.assertEqual(m.moved({"x": 1, "y": 2, "name": 3}, step=-1), {"x": 0.0, "y": 2.0, "name": 3})
        self.assertEqual(m.moved(types.SimpleNamespace(x=1, y=4)), {"x": 2.0, "y": 4.0, "name": None})
        with self.assertRaisesRegex(TypeError, r"moved\(\) 'p': 'x' is missing"):
            m.moved({"y": 1})
        with self.assertRaisesRegex(TypeError, "'z' isn't one of 'x', 'y', 'name'"):
            m.moved({"x": 1, "z": 1})
        with self.assertRaisesRegex(TypeError, "expected a dict or an object with 'x', 'y', 'name', not 'int'"):
            m.moved(5)

        class Bad:
            @property
            def x(self):
                raise KeyError("mine")

        with self.assertRaisesRegex(KeyError, "mine"):
            m.moved(Bad())

    def test_names_of_variants(self):
        self.assertEqual(m.other("mean"), "sum")
        self.assertEqual(m.other(), "sum")
        with self.assertRaisesRegex(ValueError, "'median' isn't one of 'mean', 'sum'"):
            m.other("median")
        with self.assertRaisesRegex(TypeError, "expected one of 'mean', 'sum', not 'int'"):
            m.other(1)

    def test_a_type_of_its_own(self):
        self.assertEqual(m.warmer(20), "21.0 C")
        self.assertEqual(m.warmer(types.SimpleNamespace(unit="F", value=212), times=2), "102.0 C")
        with self.assertRaisesRegex(TypeError, r"warmer\(\) 't': must be real number"):
            m.warmer("hot")

    def test_lists(self):
        self.assertEqual(m.powers(3), [1, 3, 9, 27])


class Calls(unittest.TestCase):
    def test_what_is_wrong_is_said(self):
        for call, said in [
            (lambda: m.add(), r"add\(\) needs 'a'"),
            (lambda: m.add(1, 2, 3), r"add\(\) takes at most 2 arguments by place, not 3"),
            (lambda: m.add(1, a=2), r"add\(\) got 'a' twice"),
            (lambda: m.add(1, c=2), r"add\(\) has no parameter 'c'"),
            (lambda: m.powers(n=2), r"powers\(\) has no parameter 'n'"),
            (lambda: m.moved({"x": 1}, 2), r"moved\(\) takes at most 1 argument by place, not 2"),
            (lambda: m.nothing(1), r"nothing\(\) takes at most 0 arguments by place, not 1"),
            (lambda: m.nothing(a=1), r"nothing\(\) has no parameter 'a'"),
        ]:
            with self.assertRaisesRegex(TypeError, said):
                call()

    def test_signatures(self):
        self.assertEqual(str(inspect.signature(m.add)), "(a, b=10)")
        self.assertEqual(str(inspect.signature(m.moved)), "(p, *, step=1.0)")
        self.assertEqual(str(inspect.signature(m.powers)), "(n, /)")
        self.assertEqual(m.add.__doc__, "Adds two numbers.")
        self.assertEqual(m.add.__name__, "add")
        self.assertEqual(m.__doc__, "What the tests call.")
        self.assertEqual(m.VERSION, "1.2")

    def test_exceptions(self):
        self.assertEqual(m.refuse(3), 3)
        with self.assertRaisesRegex(ValueError, "^10 is too many$"):
            m.refuse(10)
        with self.assertRaisesRegex(IndexError, "^-1 is less than 0$"):
            m.refuse(-1)
        with self.assertRaisesRegex(RuntimeError, "^the array is empty$"):
            m.average(array.array("d"))

    def test_objects(self):
        self.assertEqual(m.calls(lambda x: x * 2, 1, 10), 1024)
        with self.assertRaises(ZeroDivisionError):
            m.calls(lambda x: 1 / 0, 1)
        with self.assertRaises(TypeError):
            m.calls(lambda x: "text", 1)
        with self.assertRaises(TypeError):
            m.calls(None, 1)
        thing = object()
        self.assertIs(m.same(thing), thing)
        self.assertEqual(m.joined(["a", 1, None]), 'a1None, "(')
        self.assertEqual(m.joined(iter("abc"), end=None), "abc")
        with self.assertRaises(TypeError):
            m.joined(5)

        def stops():
            yield 1
            raise OSError("no more")

        with self.assertRaisesRegex(OSError, "no more"):
            m.joined(stops())


class Panics(unittest.TestCase):
    def test_says_where_in_python(self):
        program = "import module\ndef mine():\n    print('before', end='')\n    module.stops('by design')\nmine()"
        ended = subprocess.run([sys.executable, "-c", program], capture_output=True, text=True)
        self.assertEqual((ended.returncode, ended.stdout), (134, "before"))
        self.assertIn("line 4, in mine", ended.stderr)
        self.assertIn("panic: by design", ended.stderr)
        self.assertIn("module.nox:", ended.stderr)


class Arrays(unittest.TestCase):
    def test_without_numpy(self):
        xs = array.array("d", [1, 2, 3, 6])
        self.assertEqual(m.average(xs), 3)
        self.assertEqual(m.average(xs, "sum"), 12)
        m.scale(xs, 2)
        self.assertEqual(list(xs), [2, 4, 6, 12])
        xs.append(1)                           # (the memory was given back)
        with self.assertRaisesRegex(TypeError, "expected an array of f64, not 'list'"):
            m.average([1.0])
        with self.assertRaisesRegex(TypeError, "expected an array of f64, not of f32"):
            m.average(array.array("f", [1]))
        with self.assertRaises(BufferError):
            m.scale(memoryview(b"12345678").cast("d"), 2)

    @with_numpy
    def test_numpy(self):
        xs = np.array([1.0, 2, 3])
        self.assertEqual(m.average(xs), 2)
        with self.assertRaisesRegex(ValueError, "aren't beside each other"):
            m.average(xs[::2])
        with self.assertRaisesRegex(TypeError, "not of i64"):
            m.average(np.arange(3))
        with self.assertRaisesRegex(TypeError, "expected an array of 1 dimension, not 2"):
            m.average(np.zeros((2, 2)))
        with self.assertRaises(TypeError):
            m.average(xs.astype(">f8"))
        with self.assertRaises(TypeError):
            m.average(xs.astype(complex))
        still = np.ones(3)
        still.flags.writeable = False
        self.assertEqual(m.average(still), 1)
        with self.assertRaises(ValueError):
            m.scale(still, 2)
        crooked = np.frombuffer(b"\0" * 17, dtype=np.uint8)[1:].view(np.float64)
        with self.assertRaisesRegex(ValueError, "isn't aligned"):
            m.average(crooked)

    @with_numpy
    def test_views(self):
        a = np.arange(12.0).reshape(3, 4)
        for v in (a, a.T, a[::-1], a[:, ::2], a[1:, 1:], np.asfortranarray(a)):
            self.assertEqual(m.trace(v), np.trace(v))
            out = m.twice(v)
            self.assertTrue((out == v).all() and out.flags.c_contiguous and out.flags.owndata)
        self.assertTrue(m.in_one_run(a) and m.in_one_run(a[1:]) and m.in_one_run(np.empty((0, 3))[:, ::2]))
        self.assertFalse(m.in_one_run(a.T) or m.in_one_run(a[:, 1:]))
        b = np.arange(9, dtype=np.int32).reshape(3, 3)
        turned = b.T.copy()
        m.turn(b)
        self.assertTrue((b == turned).all())
        self.assertEqual(m.twice(np.empty((0, 3))).shape, (0, 3))

    @with_numpy
    def test_made_here(self):
        out = m.squares(5)
        self.assertEqual((out.dtype, out.tolist()), (np.int64, [0, 1, 4, 9, 16]))
        self.assertEqual(m.squares(0).shape, (0,))


class Threads(unittest.TestCase):
    def test_others_go_on(self):
        # (they take turns with the lock, too: this is only true at once)
        for work in (lambda: m.slow_sum(array.array("d", [1.0]) * 100000, 2000), lambda: m.let_go(100_000_000)):
            turns = 0
            running = threading.Thread(target=work)
            running.start()
            while running.is_alive():
                turns += 1
                time.sleep(0.0005)
            self.assertGreater(turns, 2)

    def test_many_at_once(self):
        wrong = []

        def work():
            for i in range(3000):
                if m.greet(str(i)) != f"hello, {i}" or m.moved({"x": i})["x"] != i + 1:
                    wrong.append(i)
                try:
                    m.refuse(i + 10)
                    wrong.append(i)
                except ValueError as e:
                    if str(e) != f"{i + 10} is too many":
                        wrong.append(e)

        all_of_them = [threading.Thread(target=work) for _ in range(8)]
        for t in all_of_them:
            t.start()
        for t in all_of_them:
            t.join()
        self.assertEqual(wrong, [])

    @unittest.skipIf(sys.platform == "win32", "signals are different there")
    def test_ctrl_c(self):
        import signal

        def stop(*_):
            raise KeyboardInterrupt

        before = signal.signal(signal.SIGALRM, stop)
        signal.setitimer(signal.ITIMER_REAL, 0.1)
        with self.assertRaises(KeyboardInterrupt):
            m.forever(2**60)
        signal.signal(signal.SIGALRM, before)


class Anything(unittest.TestCase):
    """Whatever a function is called with, it answers or raises an exception, and keeps nothing."""

    def test_anything(self):
        class Odd:
            x = 1.5

            def __index__(self):
                raise ArithmeticError

            def __iter__(self):
                return self

            def __next__(self):
                raise StopIteration

        pool = [None, True, 0, 1, -1, 2**31, 2**64, 10**40, 1.5, math.nan, "", "mean", "é\0", "\ud800", b"", b"ab", bytearray(8)]
        pool += [(), (1, 2.0), [1, 2], {}, {"x": 1}, {"x": "a"}, {1: 2}, {"x": 1, 2: 3}, set(), object(), Odd(), Odd, len, m, m.add]
        pool += [memoryview(b"abcdefgh").cast("d"), array.array("d", [1, 2]), array.array("i", [1]), iter([1]), range(3)]
        if np:
            pool += [np.float64(2), np.int8(3), np.bool_(True), np.zeros(3), np.zeros((2, 2)), np.zeros((2, 2), np.int32)]
            pool += [np.zeros((0, 2)), np.array(1.0), np.array(["a"]), np.array([None]), np.zeros((4, 4))[::-1, ::2]]
            pool += [np.zeros(2, dtype=[("a", "f8"), ("b", "i1")])["a"].reshape(1, 2)]
        functions = [f for n, f in vars(m).items() if callable(f) and n not in ("forever", "let_go", "slow_sum", "squares", "calls", "stops")]
        names = "a b x xs m n p way o words end text pair".split()
        rng = random.Random(1)

        def go(turns):
            done = 0
            for _ in range(turns):
                f = rng.choice(functions)
                places = [rng.choice(pool) for _ in range(rng.choice((0, 1, 1, 1, 2, 2, 3)))]
                named = {rng.choice(names): rng.choice(pool) for _ in range(rng.choice((0, 0, 0, 1, 2)))}
                try:
                    f(*places, **named)
                    done += 1
                except (TypeError, ValueError, OverflowError, RuntimeError, BufferError, ArithmeticError, IndexError):
                    pass
            return done

        self.assertGreater(go(20000), 500)
        if hasattr(sys, "_is_gil_enabled"):
            return                             # (it counts another way, and not all of them)
        before = [sys.getrefcount(x) for x in pool]
        go(20000)
        grown = [(x, a, b) for x, a, b in zip(pool, before, map(sys.getrefcount, pool)) if x is not None and a < 10**6 and abs(b - a) > 100]
        self.assertEqual(grown, [])

    def test_nothing_is_kept(self):
        text, number = "a text of its own"[1:], 123456.5
        calls = [
            lambda: m.maybe(),
            lambda: m.same(None),
            lambda: m.same(text),
            lambda: m.moved({"x": number, "name": None}),
            lambda: m.joined([text, None, number], end=None),
            lambda: m.joined(5),
            lambda: m.average(None),
            lambda: m.average(text),
            lambda: m.other(text),
            lambda: m.swap((1, number, None)),
            lambda: m.calls(lambda x: None, number),
            lambda: m.calls(lambda x: number, number),
            lambda: m.nothing(),
            lambda: m.nothing(text, a=number),
        ]
        for i, call in enumerate(calls):
            before = [sys.getrefcount(x) for x in (None, text, number)]
            for _ in range(10000):
                try:
                    call()
                except (TypeError, ValueError):
                    pass
            for a, b in zip(before, [sys.getrefcount(x) for x in (None, text, number)]):
                self.assertLess(abs(a - b), 5000, i)


if __name__ == "__main__":
    unittest.main()
