"""One apostrophe in Uzbek text: U+02BB (oʻ, gʻ, taʻlim). fix(text) returns the text with the look-alikes (U+2018, U+2019, U+02BC,
backtick, acute accent) replaced INSIDE a word, and a straight ' only where it is plainly an Uzbek letter mark (after o, g, a, e, i, u:
o'zbek, ta'lim), so English "don't" / "McDonald's" inside an Uzbek text stay as they are. The address part of a [label](url) link is
never touched."""
import re

LINK = re.compile(r"(\]\([^)]*\))")
LOOK_ALIKES = "‘’ʼ`´"
WORD_CHAR = r"[^\W\d_]"  # a letter, any alphabet


def _fix_part(part: str) -> str:
    part = re.sub(r"(?<=%s)[%s](?=%s)" % (WORD_CHAR, LOOK_ALIKES, WORD_CHAR), "ʻ", part)
    # a straight apostrophe: after o g a e i u (and capitals), before a letter, and not an English 's / 't / 're / 've / 'll / 'd
    part = re.sub(r"(?<=[oOgGaAeEiIuU])'(?=%s)(?!(?:s|t|re|ve|ll|d|m)\b)" % WORD_CHAR, "ʻ", part)
    # a look-alike at the end of a word before a letter-less boundary is a tutuq too: "iMentorʼ" is rare, so only the in-word cases above
    return part


def fix(text: str) -> str:
    pieces = LINK.split(text)
    return "".join(piece if LINK.fullmatch(piece) else _fix_part(piece) for piece in pieces)
