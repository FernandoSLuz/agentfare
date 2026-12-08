"""The Brazilian Portuguese guide follows the English one: README.pt-BR.md follows README.md, and each page docs/NAME.pt-BR.md
follows docs/NAME.md.

What may differ is the prose: headings, sentences, table text, the alt text of images and the anchors that follow the
translated headings. Everything that has to be true in both languages is compared, pair by pair, with the English file:

* the headings, in the same number, order and level;
* every fenced code block (shell, YAML, command output), every `<!-- run: ... -->` marker and every generated table, byte for
  byte and in the same order, so a command, a figure or a price is never different in one language;
* every image, and every link to a file, to another document or to the web, in the same order (a link to a heading follows the
  translated heading, in the file itself or in another file that has a twin, so it is checked against the headings of the file
  it lands in, and a file links to the files of its own language);
* the language switch on the first line of each file, and the sentences that name the version;
* the same style as the English files: no emoji, no long dashes, no spaces at the end of a line.

A paragraph left in English is caught too: a long line of prose that is identical in both files fails the test.

To copy the code blocks and generated tables of the English files into their Portuguese twins after an English file changed (the
translated prose around them stays), run:

    python tests/test_readme_pt.py --write

Then translate the prose that changed. The links to the documents that exist only in English (docs/ROUTING.md and the others
without a twin) stay as they are.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

from agentfare import __version__

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
EN = ROOT / "README.md"
PT = ROOT / "README.pt-BR.md"
SUFFIX = ".pt-BR.md"
# (English file, its Portuguese twin): the README, then every page of docs/ that has a twin.
PAIRS = [(EN, PT)] + [(twin.with_name(twin.name[: -len(SUFFIX)] + ".md"), twin) for twin in sorted(DOCS.glob("*" + SUFFIX))]
ENGLISH_NAME = {pt.name: en.name for en, pt in PAIRS}  # GETTING-STARTED.pt-BR.md -> GETTING-STARTED.md
in_each_pair = pytest.mark.parametrize(("en", "pt"), PAIRS, ids=[pt.name for _, pt in PAIRS])
in_each_portuguese_file = pytest.mark.parametrize("pt", [pt for _, pt in PAIRS], ids=[pt.name for _, pt in PAIRS])

FENCE_OPEN = re.compile(r"^([ \t]*)```([\w-]*)[ \t]*$")
FENCE_CLOSE = re.compile(r"^[ \t]*```[ \t]*$")
RUN_MARKER = re.compile(r"^<!-- run: .*? -->$")
GENERATED = re.compile(r"<!-- generated: [a-z-]+ -->\n.*?<!-- /generated -->", re.DOTALL)
HEADING = re.compile(r"^(#{1,6})[ \t]+(?P<title>.+?)[ \t#]*$")
LINK = re.compile(r"!?\[[^\]]*\]\((?P<target>[^)\s]+)(?:\s+\"[^\"]*\")?\)")
HTML_REF = re.compile(r"<(?:img|a)\b[^>]*?\b(?:src|href)=\"(?P<target>[^\"]+)\"")
MD_IMAGE = re.compile(r"!\[(?P<alt>[^\]]*)\]\((?P<target>[^)\s]+)\)")
HTML_IMAGE = re.compile(r"<img\b[^>]*?\bsrc=\"(?P<target>[^\"]+)\"[^>]*?\balt=\"(?P<alt>[^\"]*)\"")
EMOJI = re.compile("[\U0001f300-\U0001faff☀-➿⭐⬆✅❌]")
SCHEME = re.compile(r"[a-z][a-z0-9+.-]*:", re.IGNORECASE)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


# ---- the parts of a file -----------------------------------------------------------------------------------------------
def fences(text: str) -> list[tuple[int, int]]:
    """(first line, last line) of every fenced code block, the run marker above it included, indented fences too."""
    lines = text.split("\n")
    found: list[tuple[int, int]] = []
    start: int | None = None
    for i, line in enumerate(lines):
        if start is None and FENCE_OPEN.match(line):
            start = i
        elif start is not None and FENCE_CLOSE.match(line):
            first = start - 1 if start and RUN_MARKER.match(lines[start - 1]) else start
            found.append((first, i))
            start = None
    assert start is None, "a code fence is never closed"
    return found


def spans(text: str) -> list[tuple[int, int, str]]:
    """(start, end, text) of the parts of the file that are the same in both languages, in file order: fenced blocks with their
    run marker, and generated tables."""
    lines = text.split("\n")
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line) + 1)
    found = [(offsets[first], offsets[last] + len(lines[last]), "\n".join(lines[first : last + 1])) for first, last in fences(text)]
    found += [(m.start(), m.end(), m.group(0)) for m in GENERATED.finditer(text)]
    return sorted(found)


def verbatim(text: str) -> list[str]:
    return [block for _, _, block in spans(text)]


def prose(text: str) -> str:
    """The text without the verbatim parts."""
    for block in sorted(verbatim(text), key=len, reverse=True):
        text = text.replace(block, "")
    return text


def headings(text: str) -> list[tuple[int, str]]:
    out = []
    inside = False
    for line in text.split("\n"):
        if FENCE_OPEN.match(line) and not inside:
            inside = True
        elif FENCE_CLOSE.match(line) and inside:
            inside = False
        elif not inside and (m := HEADING.match(line)):
            out.append((len(m.group(1)), m["title"]))
    return out


def slugs(text: str) -> set[str]:
    """The anchors GitHub gives the headings of a markdown file (letters with accents stay)."""
    seen: dict[str, int] = {}
    found = set()
    for _, title in headings(text):
        title = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", title).replace("`", "").lower()
        slug = "".join(c for c in title if c.isalnum() or c in " -_").replace(" ", "-")
        count = seen.get(slug, 0)
        seen[slug] = count + 1
        found.add(slug if count == 0 else f"{slug}-{count}")
    return found


def body(text: str) -> str:
    """The file without its first line, the language switch."""
    return text.split("\n", 1)[1]


def raw_targets(text: str) -> list[str]:
    """Every link and image target outside code, in file order, as it is written."""
    cleaned = body(text)
    for block in verbatim(text):
        cleaned = cleaned.replace(block, "")
    cleaned = re.sub(r"`[^`\n]*`", "", cleaned)
    found = sorted([(m.start(), m["target"]) for m in LINK.finditer(cleaned)] + [(m.start(), m["target"]) for m in HTML_REF.finditer(cleaned)])
    return [t for _, t in found]


def place(target: str) -> str:
    """Where a link goes, written the way both languages share. An anchor of the file itself is ``#``. A link to a file that has
    a twin names the English file, and an anchor in it is ``#`` too, because it follows the translated heading. Any other link
    stays as it is written."""
    if target.startswith("#"):
        return "#"
    if SCHEME.match(target):
        return target
    path, hash_, _ = target.partition("#")
    folder, slash, name = path.rpartition("/")
    if name not in ENGLISH_NAME and name not in ENGLISH_NAME.values():
        return target
    return f"{folder}{slash}{ENGLISH_NAME.get(name, name)}{hash_}"


def targets(text: str) -> list[str]:
    """Every link and image target outside code, in file order, as the place it goes to."""
    return [place(t) for t in raw_targets(text)]


def images(text: str) -> list[tuple[str, str]]:
    """(target, alt) of every image, Markdown or HTML, in file order."""
    cleaned = body(text)
    for block in verbatim(text):
        cleaned = cleaned.replace(block, "")
    found = [(m.start(), m["target"], m["alt"]) for m in MD_IMAGE.finditer(cleaned)]
    found += [(m.start(), m["target"], m["alt"]) for m in HTML_IMAGE.finditer(cleaned)]
    return [(target, alt) for _, target, alt in sorted(found)]


# ---- the two files of a pair line up -------------------------------------------------------------------------------------
def test_the_readme_and_its_pages_each_have_a_twin() -> None:
    assert len(PAIRS) >= 9, "the README and the eight pages of the guide each have a Portuguese twin"
    for en, pt in PAIRS:
        assert en.is_file(), f"{pt.name} is the twin of {en.name}, which does not exist"


@in_each_pair
def test_each_file_links_to_the_other_on_its_first_line(en: Path, pt: Path) -> None:
    assert read(en).split("\n", 1)[0] == f"**English** | [Português (Brasil)]({pt.name})"
    assert read(pt).split("\n", 1)[0] == f"[English]({en.name}) | **Português (Brasil)**"


@in_each_pair
def test_the_headings_have_the_same_levels_in_the_same_order(en: Path, pt: Path) -> None:
    english, portuguese = headings(read(en)), headings(read(pt))
    assert len(portuguese) == len(english), f"{en.name} has {len(english)} headings and {pt.name} has {len(portuguese)}"
    assert [level for level, _ in portuguese] == [level for level, _ in english], "a heading has another level"
    assert [t for _, t in portuguese] != [t for _, t in english], "the headings are not translated"


def test_the_headings_are_translated() -> None:
    same = [title for en, pt in PAIRS for (_, title), (_, other) in zip(headings(read(en)), headings(read(pt))) if title == other]
    # names that are the same word in both languages, or code, stay
    assert len(same) <= 6, f"headings left in English: {same}"


@in_each_pair
def test_every_code_block_output_and_generated_table_is_identical_and_in_order(en: Path, pt: Path) -> None:
    english, portuguese = verbatim(read(en)), verbatim(read(pt))
    assert len(portuguese) == len(english), f"{en.name} has {len(english)} code blocks and generated tables, {pt.name} has {len(portuguese)}"
    for number, (a, b) in enumerate(zip(english, portuguese), 1):
        assert a == b, f"block {number} differs; run `python tests/test_readme_pt.py --write`:\n{a[:200]}\n---\n{b[:200]}"


def test_the_guide_has_code_blocks_and_generated_tables_to_compare() -> None:
    assert sum(len(verbatim(read(en))) for en, _ in PAIRS) >= 40


@in_each_pair
def test_the_run_markers_and_generated_markers_are_the_same(en: Path, pt: Path) -> None:
    marker = re.compile(r"<!-- (?:run: .*?|generated: [a-z-]+|/generated) -->")
    assert marker.findall(read(pt)) == marker.findall(read(en))


@in_each_pair
def test_the_images_are_the_same_and_every_one_has_its_own_translated_alt_text(en: Path, pt: Path) -> None:
    english, portuguese = images(read(en)), images(read(pt))
    assert [t for t, _ in portuguese] == [t for t, _ in english]
    for (target, alt_en), (_, alt_pt) in zip(english, portuguese):
        assert alt_pt.strip(), f"{target} has no alt text"
        assert alt_pt != alt_en or len(alt_en) <= 3, f"the alt text of {target} is not translated"


def test_the_guide_has_images_to_compare() -> None:
    assert sum(len(images(read(en))) for en, _ in PAIRS) >= 12


@in_each_pair
def test_every_link_goes_to_the_same_place(en: Path, pt: Path) -> None:
    english, portuguese = targets(read(en)), targets(read(pt))
    assert portuguese == english, [(a, b) for a, b in zip(english, portuguese) if a != b][:5]


def test_the_guide_is_full_of_links_to_its_own_sections() -> None:
    """A link to a heading of the file itself or of another file of the guide: the ones that follow the translated headings."""
    assert sum(1 for en, _ in PAIRS for t in targets(read(en)) if t.endswith("#")) >= 15


@in_each_pair
def test_a_file_links_to_the_files_of_its_own_language(en: Path, pt: Path) -> None:
    """Below the language switch of the first line, an English file never sends the reader to a Portuguese twin, and a
    Portuguese file never sends the reader to the English file when a twin exists."""
    for path, other_language in ((en, set(ENGLISH_NAME)), (pt, set(ENGLISH_NAME.values()))):
        linked = {t.partition("#")[0].rpartition("/")[2] for t in raw_targets(read(path)) if not SCHEME.match(t)}
        assert not linked & other_language, f"{path.name} links to {sorted(linked & other_language)}: link the file of its own language"


# ---- the links of the Portuguese files resolve -------------------------------------------------------------------------
def in_page_anchors(text: str) -> list[str]:
    return sorted({m["target"] for m in LINK.finditer(re.sub(r"`[^`\n]*`", "", prose(text))) if m["target"].startswith("#")})


ANCHORS = [(pt, anchor) for _, pt in PAIRS for anchor in in_page_anchors(read(pt))]
FILE_LINKS = [(pt, target) for _, pt in PAIRS for target in sorted({t for t in raw_targets(read(pt)) if not t.startswith("#") and not SCHEME.match(t)})]


def test_the_portuguese_files_have_links_to_check() -> None:
    assert len(ANCHORS) >= 5 and len(FILE_LINKS) >= 50


@pytest.mark.parametrize(("pt", "anchor"), ANCHORS, ids=[f"{pt.name} {anchor}" for pt, anchor in ANCHORS])
def test_an_in_page_link_points_at_a_heading_of_the_portuguese_file(pt: Path, anchor: str) -> None:
    assert anchor[1:] in slugs(read(pt)), f"{anchor} is not a heading of {pt.name}"


@pytest.mark.parametrize(("pt", "target"), FILE_LINKS, ids=[f"{pt.name} -> {target}" for pt, target in FILE_LINKS])
def test_a_relative_link_resolves(pt: Path, target: str) -> None:
    file_part, _, anchor = target.partition("#")
    destination = (pt.parent / file_part).resolve()
    assert destination.exists(), f"{pt.name} links to {target}, which does not exist"
    if anchor and destination.suffix == ".md":
        assert anchor in slugs(read(destination)), f"{pt.name} links to {target}: {destination.name} has no heading #{anchor}"


# ---- the prose is Portuguese and keeps the style ---------------------------------------------------------------------
@in_each_pair
def test_no_long_prose_line_was_left_in_english(en: Path, pt: Path) -> None:
    def long_lines(text: str) -> set[str]:
        out = set()
        for line in prose(body(text)).split("\n"):
            plain = re.sub(r"`[^`]*`|\[[^\]]*\]\([^)]*\)|<[^>]+>|[|*#>\-]", "", line).strip()
            if len(plain) > 60 and not line.startswith(("|", "[![")):
                out.add(line.strip())
        return out

    left = sorted(long_lines(read(en)) & long_lines(read(pt)))
    assert not left, f"{len(left)} long lines of {pt.name} are the same as in English, translate them: {left[:3]}"


def test_the_text_reads_as_portuguese() -> None:
    """The README and its pages together, as when they were one file: a short page need not hold every one of these words."""
    text = "\n".join(re.sub(r"`[^`\n]*`", "", prose(read(pt))) for _, pt in PAIRS)  # a quoted message of the tool stays in English
    for word in (" você ", " não ", " são ", " uma ", " para "):
        assert word in text, f"{word.strip()!r} never appears in the Portuguese files"
    for word in (" the ", " you ", " which "):
        assert text.count(word) <= 3, f"too much English: {word.strip()!r} appears {text.count(word)} times"


@in_each_portuguese_file
def test_a_portuguese_file_reads_as_portuguese(pt: Path) -> None:
    """Each file on its own: the commonest words of the language are there, however short the file is."""
    text = re.sub(r"`[^`\n]*`", "", prose(read(pt)))
    assert sum(text.count(word) for word in (" de ", " do ", " da ", " que ", " um ", " uma ", " para ", " não ")) >= 10, f"{pt.name} does not read as Portuguese"


def test_the_version_is_the_one_of_the_package() -> None:
    """The sentence that names the version is in the Limitations page, once in each language."""
    for column, sentence in ((1, "A versão é"), (0, "The version is")):
        stated = [version for pair in PAIRS for version in re.findall(rf"{sentence} (\S+)", read(pair[column]))]
        assert stated == [__version__], f"`{sentence} ...` should name {__version__} once: found {stated}"
    assert f"A versão é {__version__}" in read(DOCS / "LIMITATIONS.pt-BR.md"), "the status line of the Limitações page names another version"
    assert f"The version is {__version__}" in read(DOCS / "LIMITATIONS.md")


@in_each_portuguese_file
def test_the_prose_has_no_emoji_and_no_long_dashes(pt: Path) -> None:
    text = prose(read(pt))
    text = re.sub(r"`[^`\n]*`", "", text)
    assert not EMOJI.search(text), f"{pt.name}: no emoji"
    assert "—" not in text and "–" not in text, f"{pt.name}: use a comma, a colon or a full stop instead of a long dash"


@in_each_portuguese_file
def test_no_line_ends_in_spaces(pt: Path) -> None:
    lines = [n for n, line in enumerate(read(pt).split("\n"), 1) if line != line.rstrip()]
    assert not lines, f"{pt.name}: spaces at the end of lines {lines[:5]}"


def test_the_file_ends_with_the_license_section_and_then_only_the_support_block() -> None:
    """The shared public-repo template appends its delimited support block after the last section of the README."""
    body = re.sub(r"\n*<!-- public-repo-support:start -->.*?<!-- public-repo-support:end -->\n*", "\n", read(PT), flags=re.S)
    assert headings(body)[-1] == (2, "Licença")
    assert body.rstrip("\n").split("\n")[-1].startswith("O AgentFare é distribuído sob a licença MIT")


# ---- maintenance entry point ------------------------------------------------------------------------------------------
def synced(pt: str, en: str, names: str = "the English file and its twin") -> str:
    """``pt`` with every code block and generated table taken from ``en``. The translated prose stays."""
    english, portuguese = verbatim(en), spans(pt)
    if len(english) != len(portuguese):
        raise SystemExit(
            f"{names}: {len(english)} code blocks and generated tables in English and {len(portuguese)} in Portuguese: "
            "add or remove the missing ones by hand first, then run this again"
        )
    out, position = [], 0
    for (first, last, _), new in zip(portuguese, english):
        out += [pt[position:first], new]
        position = last
    out.append(pt[position:])
    return "".join(out)


def main(argv: list[str]) -> int:
    if argv[1:] != ["--write"]:
        print("usage: python tests/test_readme_pt.py --write   (copies the code blocks and generated tables of each English file into its Portuguese twin)")
        return 2
    for en, pt in PAIRS:
        name = pt.relative_to(ROOT).as_posix()
        before = read(pt)
        after = synced(before, read(en), f"{en.relative_to(ROOT).as_posix()} and {name}")
        if after == before:
            print(f"{name} is up to date")
        else:
            pt.write_text(after, encoding="utf-8")
            print(f"{name} updated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
