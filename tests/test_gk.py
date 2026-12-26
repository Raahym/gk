import unittest
from gk.lexer import tokenize
from gk.parser import parse_source
from gk.interpreter import Interpreter, SecurityError


def run_code(code: str):
    return Interpreter().run(parse_source(code))


class TestGk(unittest.TestCase):
    def test_lexer_tokens(self):
        toks = tokenize('let x = 10 + 2')
        self.assertEqual([t.kind for t in toks[:-1]], ["LET", "IDENT", "EQUAL", "NUMBER", "PLUS", "NUMBER"])

    def test_basic_fn_and_arithmetic(self):
        out = run_code("""
        fn add(a, b) {
          return a + b
        }
        print add(20, 22)
        """)
        self.assertEqual(out, ["42"])

    def test_taint_propagation_and_block(self):
        with self.assertRaises(SecurityError):
            run_code("""
            cap exec
            let user_input = tainted("whoami")
            let cmd = "echo " + user_input
            print exec(cmd)
            """)

    def test_sanitize_allows_sink(self):
        out = run_code("""
        cap exec
        let user_input = tainted("whoami")
        let safe = sanitize(user_input)
        print exec(safe)
        """)
        self.assertEqual(out, ["[sim:exec] whoami"])

    def test_missing_capability_blocked(self):
        with self.assertRaises(SecurityError):
            run_code('print read_file("secret.txt")')

    def test_ffi_python_and_c_abi_tainted_by_default(self):
        out = run_code("""
        let u = ffi_call("py:upper", "gk")
        print u
        print is_tainted(u)
        let n = ffi_call("c:strlen", "hello")
        print n
        print is_tainted(n)
        """)
        self.assertEqual(out, ["GK [tainted]", "True", "5 [tainted]", "True"])


if __name__ == "__main__":
    unittest.main()
