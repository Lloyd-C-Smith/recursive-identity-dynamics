from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from rid_identity import Experiment
from rid_identity.cli import main
from rid_identity.reporting import from_csv, html_report, report_data


HEADER = "history,probe,depth,response\n"


class ReportTests(TestCase):
    def test_roundtrip_text_and_order(self):
        data = HEADER + '"a,b",p,1,01\nc,q,0,1\n"a,b",q,0,1\nc,p,1,1\n'
        table = from_csv(StringIO(data))
        self.assertEqual(table.histories, ("a,b", "c"))
        self.assertEqual(table.rows, (("01", "1"), ("1", "1")))
        self.assertEqual(table.curve, ((0, 1), (1, 2)))

    def test_reject_partial_duplicate_ambiguous_and_invalid_data(self):
        for data in ("", "a,p,1,ok\nb,q,0,no", "a,p,0,ok\na,p,0,ok",
                     "a,p,0,ok\nb,p,1,ok", "a,p,-1,x", "a,p,0, ", "a,p,2", "a,p,3,x,y"):
            with self.subTest(data=data), self.assertRaises(ValueError):
                from_csv(StringIO(HEADER + data))
        with self.assertRaisesRegex(ValueError, "max_cells"):
            from_csv(StringIO(HEADER + "a,p,0,x\nb,p,0,x"), max_cells=1)
        with self.assertRaisesRegex(ValueError, "header"):
            from_csv(StringIO("a,b,c\n"))

    def test_html_handles_literal_markup_as_data(self):
        value = "</script><b>quoted & safe</b>"
        table = Experiment.measure((value,), ("x",), lambda h, p: value)
        html = html_report(report_data(table))
        self.assertNotIn(value, html)
        self.assertNotIn("__RID_DATA__", html)
        data = html.split('id="data">')[1].split("</script>")[0]
        self.assertEqual(json.loads(data)[0]["rows"][0][0], value)
        with self.assertRaises(ValueError):
            html_report()
        huge = Experiment.measure((1,), (1,), lambda h, p: 0, depth=lambda p: 2**53)
        with self.assertRaises(ValueError):
            html_report(report_data(huge))

    def test_display_distinguishes_mixed_labels(self):
        table = Experiment.measure(("1", 1), ("x",), lambda h, p: h)
        report = report_data(table)
        self.assertNotEqual(*report["histories"])
        self.assertNotEqual(*report["rows"])
        self.assertEqual(table.curve, ((0, 2),))

    def test_cli_and_all_examples(self):
        with redirect_stdout(StringIO()) as out:
            main(["--json"])
        reports = json.loads(out.getvalue())
        self.assertEqual([r["name"] for r in reports],
                         ["Cache", "Network", "Controller", "Particles", "Recovery", "Spares", "Retry"])
        for r in reports:
            if "intervention" in r:
                self.assertEqual(len(r["intervention"]["rows"]), len(r["histories"]))
        with redirect_stdout(StringIO()) as out:
            main(["network"])
        self.assertIn("Quiet ticks", out.getvalue())
        with patch("sys.stdin", StringIO(HEADER + "a,q,0,1")), redirect_stdout(StringIO()) as out:
            main(["--csv", "-", "--json"])
        self.assertEqual(json.loads(out.getvalue())[0]["rows"], [["1"]])

    def test_bundled_lab_matches_current_simulations(self):
        bundled = Path(__file__).resolve().parents[1] / "examples" / "observation-lab.html"
        with TemporaryDirectory() as folder, redirect_stdout(StringIO()):
            output = Path(folder) / "lab.html"
            main(["--html", str(output)])
            self.assertEqual(output.read_text(encoding="utf-8"), bundled.read_text(encoding="utf-8"))

    def test_cli_file_output_and_errors(self):
        with TemporaryDirectory() as temp, redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            source = Path(temp) / "measurements.csv"
            output = source.with_suffix(".html")
            contents = HEADER + "A,probe,0,hit\n"
            source.write_text(contents, encoding="utf-8")
            main(["--csv", str(source), "--html", str(output)])
            self.assertIn("Measurements", output.read_text(encoding="utf-8"))
            for args in (["cache", "--csv", str(source)],
                         ["--csv", str(source), "--html", str(source)],
                         ["--csv", str(output)], ["--json", "--html", str(output)]):
                with self.assertRaises(SystemExit) as cm:
                    main(args)
                self.assertEqual(cm.exception.code, 2)
            self.assertEqual(source.read_text(encoding="utf-8"), contents)
