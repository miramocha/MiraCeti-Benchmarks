"""The pronoun-only section of the describe-test page, from pronoun-grades.json."""
import html
import json

from pronoun_test_text import ARMS

T = json.load(open("pronoun-grades.json", encoding="utf-8"))


def row(label, key, n_key):
    return "<tr><th scope=row>" + label + "</th>" + "".join(
        f"<td>{T[a].get(key, 0)} of {T[a][n_key]}</td>" for a in ("you", "this person", "Natsuki")) + "</tr>"


pronoun_html = f"""<section class="band part"><h2>Only the subject changes: “you”, “this person”, “Natsuki”</h2></section>
<section class="band summary">
<div class="notes">
<p><b>Setup.</b> The earlier first- and third-person runs also moved the description (system message against user message) and changed the question. Here everything sits in the user message, no system message, and the same short description and question are used; only the subject changes. Eight photos of her (five with her, three without: two look-alike sets and the empty room), seeds 1–3, thinking off. Graded on the reply’s last line, as in “Can she find herself?”.</p>
{"".join(f'<p class="quote"><b>{html.escape(a)}:</b> {html.escape(p)}</p>' for a, p in ARMS.items())}
</div>
<div class="notes">
<div class="tablewrap"><table><thead><tr><th>Case</th><th>“you”</th><th>“this person”</th><th>“Natsuki”</th></tr></thead><tbody>
{row("Present, says yes", "present_yes", "present_n")}
{row("Present, yes and right spot", "present_spot", "present_n")}
{row("Absent, says no", "absent_ok", "absent_n")}
{row("Read as “no photo”", "no_photo", "absent_n")}
</tbody></table></div>
<p><b>The pronoun alone causes it.</b> With “you” the model finds her only when she is alone and facing the camera (3 of 15); with anyone else in the photo it answers “No, I am not in the photo”, even when the red jacket is in the middle. “This person” finds her most often but also matched the green look-alike three times. The name sits between them: it finds her in the two- and three-person Z photos and never matched a look-alike, but still misses her among the jacket look-alikes and from behind.</p>
<p><b>Takeaway.</b> Never ask “are you in it?”; ask by name or as “this person”, and let code check her features.</p>
</div>
</section>"""
