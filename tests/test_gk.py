import io
import json
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from gk.lexer import tokenize
from gk.parser import parse_source
from gk.interpreter import Interpreter, SecurityError
from gk.checker import check_program
from gk.cli import main as cli_main


def run_code(code: str):
    return Interpreter().run(parse_source(code))


def check_code(code: str):
    return check_program(parse_source(code))


class TestGkV1Core(unittest.TestCase):
    def test_lexer_tokens(self):
        toks = tokenize("let x = 10 + 2")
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


class TestGkV2Language(unittest.TestCase):
    def test_while_loop_and_reassignment(self):
        out = run_code("""
        let i = 1
        let total = 0
        while i <= 5 {
          total = total + i
          i = i + 1
        }
        print total
        """)
        self.assertEqual(out, ["15"])

    def test_while_break_and_continue(self):
        out = run_code("""
        let i = 0
        let acc = 0
        while i < 10 {
          i = i + 1
          if i % 2 == 0 {
            continue
          }
          if i > 5 {
            break
          }
          acc = acc + i
        }
        print acc
        """)
        self.assertEqual(out, ["9"])

    def test_for_in_range_and_array(self):
        out = run_code("""
        let nums = [10, 20]
        push(nums, 30)
        let s = 0
        for n in nums {
          s = s + n
        }
        print s
        let r = 0
        for k in range(1, 4) {
          r = r + k
        }
        print r
        """)
        self.assertEqual(out, ["60", "6"])

    def test_map_element_level_taint_tracking(self):
        out = run_code("""
        let req = {
          "user": "girish",
          "token": tainted("secret-tok")
        }
        print is_tainted(req["user"])
        print is_tainted(req["token"])
        print len(keys(req))
        """)
        self.assertEqual(out, ["False", "True", "2"])

    def test_logical_operators(self):
        out = run_code("""
        print true && false
        print true || false
        print !false
        """)
        self.assertEqual(out, ["False", "True", "True"])


class TestGkV2StaticChecker(unittest.TestCase):
    def test_clean_script_has_no_diagnostics(self):
        diags = check_code("""
        cap exec
        let raw = tainted("ls")
        let clean = sanitize(raw)
        print exec(clean)
        """)
        self.assertEqual(diags, [])

    def test_missing_cap_and_tainted_sink_detected(self):
        diags = check_code("""
        let raw = ffi_call("py:upper", "whoami")
        print exec(raw)
        """)
        codes = {d.code for d in diags}
        self.assertIn("MISSING_CAP", codes)
        self.assertIn("TAINTED_SINK", codes)

    def test_unused_cap_warning(self):
        diags = check_code("""
        cap fs
        print "hello"
        """)
        self.assertEqual(len(diags), 1)
        self.assertEqual(diags[0].severity, "warning")
        self.assertEqual(diags[0].code, "UNUSED_CAP")

    def test_branch_join_catches_conditional_taint(self):
        diags = check_code("""
        cap exec
        let x = "safe"
        if true {
          x = tainted("bad")
        }
        print exec(x)
        """)
        self.assertTrue(any(d.code == "TAINTED_SINK" for d in diags))

    def test_cli_check_json_and_exit_code(self):
        demo = Path(__file__).resolve().parent.parent / "examples" / "unsafe_ci_demo.gk"
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = cli_main(["check", "--json", str(demo)])
        self.assertEqual(code, 1)
        payload = json.loads(buf.getvalue())
        self.assertFalse(payload["ok"])
        self.assertGreaterEqual(payload["error_count"], 2)
        self.assertGreaterEqual(payload["warning_count"], 1)

    def test_cli_run_strict_blocks_before_execution(self):
        demo = Path(__file__).resolve().parent.parent / "examples" / "unsafe_ci_demo.gk"
        err = io.StringIO()
        with redirect_stderr(err):
            code = cli_main(["run", "--strict", str(demo)])
        self.assertEqual(code, 1)
        self.assertIn("TAINTED_SINK", err.getvalue())


if __name__ == "__main__":
    unittest.main()
