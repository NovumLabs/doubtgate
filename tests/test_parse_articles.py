import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import parse_articles as pa


def test_math_inside_ref_and_template_does_not_crash():
    t = "Text<ref>cite <math>x^2</math></ref> and {{math proof|title=P|<math>a=b</math>}} end."
    out = pa.clean_wikitext(t)
    assert "MATHPH" not in out
    assert "a=b" in out


def test_latex_double_braces_survive():
    out = pa.clean_wikitext("See <math>\\frac{{\\hat p}^2}{2m}</math> here.")
    assert "{{\\hat p}^2}" in out


def test_category_footer_removed_body_kept():
    out = pa.clean_wikitext("Body text.\n\n== References ==\n\n[[Category:Foo]]\n")
    assert "Category" not in out
    assert "Body text." in out
