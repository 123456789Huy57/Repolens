"""Rule checks on a README. No AI, no network: the same text always gives the same result.

A rule only says whether something is present, never whether it is good.
Keywords cover English and Vietnamese READMEs.
"""

import html
import re
import textwrap
from bisect import bisect_right
from collections.abc import Callable
from dataclasses import dataclass

FENCE = re.compile(r"^(?P<mark>`{3,}|~{3,})[^\n]*\n.*?(?:^(?P=mark)[`~]*[ \t]*$|\Z)", re.M | re.S)
HEADING = re.compile(r"^#{1,6}[ \t]+(?P<md>[^\n]+)|<h[1-6][^<>]{0,1000}>(?P<html>.{0,500}?)</h[1-6]>|^(?P<setext>[^\n#<>|-][^\n]*)\n(?:=+|-{3,})[ \t]*$",
                     re.M | re.S | re.I)
IMAGE = re.compile(r"!\[[^\]]{0,300}\]\(\s*<?(?P<md>[^)\s>]+)|<img\b[^<>]{0,1000}?\bsrc\s*=\s*[\"']?(?P<html>[^\"'\s>]+)", re.I)
IMAGE_TAG = re.compile(r"!\[[^\]]{0,300}\](?:\([^)]{0,1000}\)|\[[^\]]{0,300}\])|<img\b[^<>]{0,1000}>", re.I)
IMAGE_REFERENCE = re.compile(r"!\[(?P<alt>[^\]]{0,300})\]\[(?P<ref>[^\]]{0,300})\]")
REFERENCE = re.compile(r"^[ \t]{0,3}\[(?P<ref>[^\]\n]{1,300})\]:[ \t]*<?(?P<url>\S+)", re.M)
# Status pictures: badges, build services, download counters.
BADGE = re.compile(r"shields\.io|badge|badgen\.net|codecov\.io|travis-ci|circleci\.com|appveyor\.com|fossa\.|coveralls|david-dm|nodei\.co|saucelabs"
                   r"|star-history|contrib\.rocks|visitor|/workflows/|npm-compare\.com|opencollective", re.I)
# Pictures that do not show the product: logos, sponsors, people.
NOT_PRODUCT = re.compile(r"logo|banner|mascot|icons?\b|sponsor|backer|avatar|githubusercontent\.com/u/|stand ?with|browserstack"
                         r"|\b(?:build|status|version|coverage|downloads|license)\b", re.I)
THANKS_TITLE = re.compile(r"\b(?:sponsors?|backers?|supporters?|contributors?|thanks|credits|authors?|browsers?|nhà tài trợ|cảm ơn|đóng góp)\b", re.I)
TAG = re.compile(r"</?[a-zA-Z][^<>]{0,1000}>")
LINK = re.compile(r"https?://[^\s)>\"'\]]+", re.I)
APP_HOST = re.compile(r"\.(?:vercel\.app|netlify\.app|streamlit\.app|onrender\.com|herokuapp\.com|pages\.dev|web\.app|hf\.space)\b"
                      r"|huggingface\.co/spaces|\b(?:mybinder\.org|codepen\.io|jsfiddle\.net|codesandbox\.io|stackblitz\.com)/", re.I)
PAGES_HOST = re.compile(r"\.github\.io\b", re.I)
CODE_HOST = re.compile(r"^https?://(?:www\.|gist\.|raw\.)?(?:github\.com|githubusercontent\.com|npmjs\.com|pypi\.org)/", re.I)
NOT_DEMO = re.compile(r"\.(?:png|jpe?g|gif|svg|webp|js|css|zip)\b(?:[?#]|$)|slack|discord|gitter|/(?:docs?|spec|specs|classes|api|wiki)\b|proposal-", re.I)
DEMO_PATH = re.compile(r"(?<=[^/:])/(?:demos?|playground|examples?|gallery)(?:[/.?#]|$)|//(?:demo|playground)\.|\.gallery(?:/|$)", re.I)
DOCS = re.compile(r"\b(?:docs?|documentation|tài liệu)\b", re.I)
DEMO_WORD = re.compile(r"\b(?:demos?|playground|live (?:demos?|examples?|preview|site|version)|try it|bản chạy thử|dùng thử|xem thử)\b", re.I)
HOME_WORD = re.compile(r"\b(?:home ?page|website|web ?site|trang web|trang chủ)\b", re.I)
SETUP_TITLE = re.compile(r"\b(?:install(?:ation|ing)?|get(?:ting)? started|quick ?start|setup|set up|usage|how to (?:run|use)|running|run locally|"
                         r"cài đặt|cách chạy|chạy thử|chạy lại|chạy dự án|chạy trên máy|chạy local|khởi động|hướng dẫn|sử dụng)\b", re.I)
COMMAND = re.compile(r"^[ \t]*(?:[$>][ \t]*)?(?:sudo |uv |uvx |pip3? |pipx |python3? |conda |npm |npx |pnpm |yarn |bun |docker |docker-compose |git clone|"
                     r"make\b|cargo |go (?:run|install|get|build)|brew |apt(?:-get)? |curl |streamlit |dotnet |mvn |gradle |\./gradlew|composer |gem |bundle )", re.M | re.I)
TEST = re.compile(r"\b(?:pytest|unittest|vitest|jest|playwright test|cypress|(?:npm|pnpm|yarn|bun)(?: run)? test|go test|cargo test|make test|ctest|dotnet test)\b", re.I)
TEST_TITLE = re.compile(r"\b(?:tests?|testing|kiểm tra|kiểm thử)\b", re.I)
STACK_TITLE = re.compile(r"\b(?:tech(?:nology|nologies|nical)?(?: stack)?|stack|built with|công nghệ)\b", re.I)
STACK_NAME = re.compile(r"\b(?:python|javascript|typescript|java|kotlin|swift|golang|rust|php|ruby|c\+\+|react|next\.js|vue|angular|svelte|node(?:\.js)?|express|"
                        r"django|flask|fastapi|spring boot|laravel|streamlit|pandas|scikit-learn|pytorch|tensorflow|postgres(?:ql)?|mysql|sqlite|mongodb|redis|"
                        r"supabase|firebase|docker|kubernetes|tailwind(?:css)?|vite|deepseek|openrouter|openai)(?![\w+])", re.I)
LIMIT_WORD = r"(?:known issues|(?:known |current )?(?:limitations?|limits)|caveats|out of scope|roadmap|giới hạn|hạn chế|chưa hỗ trợ|điểm cần lưu ý)"
LIMITS = re.compile(rf"\b{LIMIT_WORD}\b", re.I)
LIMIT_LINE = re.compile(rf"^[ \t]*(?:[-*+] )?[*_]*{LIMIT_WORD}[*_]*[ \t]*[:.]", re.M | re.I)
LICENSE_TITLE = re.compile(r"\b(?:licen[sc]e|licensing|giấy phép)\b", re.I)
LICENSE = re.compile(r"\blicen[sc]ed (?:under|as)\b|\blicen[sc]e\b[^\n]{0,40}\b(?:MIT|Apache|BSD|A?GPL|LGPL|MPL|ISC|Unlicense|CC)\b"
                     r"|\b(?:MIT|Apache|BSD|A?GPL|LGPL|MPL|ISC)\b[^\n]{0,20}\blicen[sc]e\b|/LICEN[SC]E(?:\.\w+)?\b|\]\(LICEN[SC]E", re.I)
MIN_DESCRIPTION = 40
# Repeats that could span the whole file are bounded, so odd input cannot make a rule slow.


@dataclass(frozen=True)
class Check:
    label: str
    passed: bool
    detail: str             # the line that matched when found (may be empty), the suggested fix when not
    line: int | None = None
    offset: int | None = None


class Readme:
    """The text plus the views the rules need. All views keep the original offsets."""

    def __init__(self, text: str):
        self.text = text.replace("\r\n", "\n")
        no_comments = re.sub(r"<!--.*?(?:-->|\Z)", _blank, self.text, flags=re.S)
        self.code = list(FENCE.finditer(no_comments))
        self.prose = FENCE.sub(_blank, no_comments)
        self.headings = list(HEADING.finditer(self.prose))
        self._heading_starts = [m.start() for m in self.headings]

    def heading(self, pattern: re.Pattern) -> int | None:
        return next((m.start() for m in self.headings if pattern.search(_title(m))), None)

    def section(self, offset: int) -> str:
        """The title of the heading above an offset."""
        index = bisect_right(self._heading_starts, offset) - 1
        return _title(self.headings[index]) if index >= 0 else ""

    def line_at(self, offset: int) -> str:
        """The whole line around an offset."""
        start = self.text.rfind("\n", 0, offset) + 1
        end = self.text.find("\n", offset)
        return self.text[start:end if end != -1 else None].strip()


def _blank(match: re.Match) -> str:
    return re.sub(r"[^\n]", " ", match.group())


def _title(match: re.Match) -> str:
    return next(group for group in match.groups() if group is not None)


def _plain(text: str) -> str:
    """Drop tags, link targets and Markdown marks. Keep the words, and the alt text of images."""
    text = re.sub(r"!\[([^\]]{0,300})\](?:\([^)]{0,1000}\)|\[[^\]]{0,300}\])", r"\1 ", text)
    text = re.sub(r"<img\b[^<>]{0,1000}?\balt\s*=\s*[\"']([^\"'>]*)[^<>]{0,1000}>", r"\1 ", text, flags=re.I)
    text = re.sub(r"\[([^\]]{0,300})\](?:\([^)]{0,1000}\)|\[[^\]]{0,300}\])", r"\1", text)
    text = TAG.sub("", text)
    return re.sub(r"\s+", " ", re.sub(r"[*`]|(?<!\w)_+|_+(?!\w)", "", html.unescape(text))).strip(" |")


# Each rule returns where it found the evidence, or None.

def find_title(readme: Readme) -> int | None:
    """A top-level heading, or a logo with alt text above the first heading."""
    for match in readme.headings:
        if re.match(r"#[ \t]|<h1", match.group(), re.I) or match.group().rstrip().endswith("="):
            if _plain(_title(match)):
                return match.start()
    end = readme.headings[0].start() if readme.headings else len(readme.prose)
    logo = next((m for m in IMAGE_TAG.finditer(readme.prose[:end]) if not BADGE.search(m.group()) and _plain(m.group())), None)
    return logo.start() if logo else None


def find_description(readme: Readme) -> int | None:
    """A sentence near the top: before the third heading, outside lists, tables and badge rows."""
    end = readme.headings[2].start() if len(readme.headings) > 2 else len(readme.prose)
    body = IMAGE_TAG.sub(_blank, HEADING.sub(_blank, readme.prose[:end]))
    for block in re.finditer(r"\S[^\n]*(?:\n[ \t]*\S[^\n]*)*", body):
        if re.match(r"[-*+] |\d+\. |\||> ?\[!", block.group()):
            continue
        if len(LINK.sub("", _plain(block.group()))) < MIN_DESCRIPTION:
            continue
        for line in re.finditer(r"[^\n]+", block.group()):
            if len(_plain(line.group())) >= MIN_DESCRIPTION / 2:
                return block.start() + line.start()
    return None


def _is_product_image(readme: Readme, alt: str, url: str, offset: int) -> bool:
    if BADGE.search(url) or BADGE.search(alt) or NOT_PRODUCT.search(alt) or NOT_PRODUCT.search(url):
        return False
    return not THANKS_TITLE.search(readme.section(offset))


def find_image(readme: Readme) -> int | None:
    """An image that can show the product. Badges, logos, sponsors and portraits are skipped by name and by section."""
    links = {m.group("ref").lower(): m.group("url") for m in REFERENCE.finditer(readme.prose)}
    found = [(m.start(), m.group(), m.group("md") or m.group("html")) for m in IMAGE.finditer(readme.prose)]
    found += [(m.start(), m.group("alt"), links.get((m.group("ref") or m.group("alt")).lower(), ""))
              for m in IMAGE_REFERENCE.finditer(readme.prose)]
    return next((start for start, alt, url in sorted(found) if _is_product_image(readme, alt, url, start)), None)


def find_demo(readme: Readme) -> int | None:
    """A link a visitor can open and use. A page on github.io is often only documentation, so it needs a hint in the text."""
    for match in LINK.finditer(readme.prose):
        url = match.group()
        if BADGE.search(url) or NOT_DEMO.search(url) or CODE_HOST.search(url):
            continue
        before = readme.prose[max(0, match.start() - 200):match.start()].rpartition("\n")[2]
        after = readme.prose[match.end():match.end() + 200].partition("\n")[0]
        if DEMO_WORD.search(before) or DEMO_WORD.search(after) or DEMO_PATH.search(url) or DEMO_WORD.search(readme.section(match.start())):
            return match.start()
        if DOCS.search(before):
            continue
        alone = not (before + after).strip(" \t*_<>()|-")
        if APP_HOST.search(url) or (PAGES_HOST.search(url) and (alone or HOME_WORD.search(before))):
            return match.start()
    return None


def find_setup(readme: Readme) -> int | None:
    return readme.heading(SETUP_TITLE)


def find_command(readme: Readme) -> int | None:
    for block in readme.code:
        command = COMMAND.search(block.group())
        if command:
            return block.start() + command.start()
    return None


def find_tests(readme: Readme) -> int | None:
    match = TEST.search(readme.text)
    return match.start() if match else readme.heading(TEST_TITLE)


def find_stack(readme: Readme) -> int | None:
    heading = readme.heading(STACK_TITLE)
    if heading is not None:
        return heading
    lines, names = {}, set()
    for match in STACK_NAME.finditer(TAG.sub(_blank, LINK.sub(_blank, readme.prose))):
        start = readme.prose.rfind("\n", 0, match.start()) + 1
        lines.setdefault(start, set()).add(match.group().lower())
        names.add(match.group().lower())
    return max(lines, key=lambda start: len(lines[start])) if len(names) >= 2 else None


def find_limits(readme: Readme) -> int | None:
    heading = readme.heading(LIMITS)
    if heading is not None:
        return heading
    match = LIMIT_LINE.search(readme.prose)
    return match.start() if match else None


def find_license(readme: Readme) -> int | None:
    heading = readme.heading(LICENSE_TITLE)
    if heading is not None:
        return heading
    match = LICENSE.search(readme.prose)
    return match.start() if match else None


RULES: list[tuple[str, Callable[[Readme], int | None], str]] = [
    ("Project title", find_title, "Start with a heading that names the project."),
    ("Short description", find_description, "Say in one or two sentences what it does and who it is for, near the top."),
    ("Screenshot or image", find_image, "Add one screenshot of the main screen. Badges are not counted."),
    ("Demo link", find_demo, "Link a running version or a short video."),
    ("Setup section", find_setup, "Add a section on how to install and run it."),
    ("Commands to copy", find_command, "Put the exact commands in a code block."),
    ("Tests", find_tests, "Say how to run the tests, or that there are none yet."),
    ("Tech stack", find_stack, "Name the main language and frameworks."),
    ("Limits", find_limits, "Say what the project does not do yet."),
    ("License", find_license, "State the license so others know what they may do."),
]


def run_checks(text: str) -> list[Check]:
    readme = Readme(text)
    results = []
    for label, find, fix in RULES:
        offset = find(readme)
        if offset is None:
            results.append(Check(label, False, fix))
        else:
            evidence = re.sub(r"^(?:#+|[-*+>]|\d+\.)\s+", "", _plain(readme.line_at(offset)))
            results.append(Check(label, True, textwrap.shorten(evidence, 120, placeholder="…"), readme.text.count("\n", 0, offset) + 1, offset))
    return results
