"""Parsers for openfootball's Football.TXT files (https://github.com/openfootball, CC0).

Two formats are used:

* England "full" league files: each match has a date line, a score line, an optional scorer block,
  both line-ups with substitutions, and card lines. Gives goals by player, minutes and line-up changes.
* Champions League files: stage headers, date lines and one line per match. Gives the European fixtures.

Every parser raises ValueError when what it reads does not add up (scorers vs score, eleven starters),
rather than returning partial data quietly.
"""
import re
from dataclasses import dataclass, field
from datetime import date

MONTHS = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), start=1)}
DAY = r"(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)"
MON = r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
MINUTE = r"(\d+)(?:\+(\d+))?'"


def season_date(month, day, start_year):
    """Dates in these files often omit the year. July to December is the first year of the season."""
    return date(start_year if month >= 7 else start_year + 1, month, day)


def parse_minute(text):
    """"45+3'" -> (45, 3). Added time is kept separately so minutes played stay on a 0 to 90 scale."""
    m = re.fullmatch(MINUTE, text.strip())
    if not m:
        raise ValueError(f"not a minute: {text!r}")
    return int(m.group(1)), int(m.group(2) or 0)


def tidy_name(name):
    """openfootball capitalises some surnames ("Bukayo SAKA"). Title-case everything for display."""
    name = re.sub(r"\s*\[c\]", "", name).strip()
    return " ".join(w if any(c.islower() for c in w) else w.title() for w in name.split())


# --- Goals ---------------------------------------------------------------------------------------

def parse_goal_list(text):
    """"A B 34', 56', C D 90+5'(p)" -> [(name, minute, added, kind)], kind in {"", "p", "og"}."""
    goals, current = [], None
    for piece in [p.strip() for p in text.split(",") if p.strip()]:
        m = re.fullmatch(r"(.*?)\s*" + MINUTE + r"(?:\((p|og)\))?", piece)
        if not m:
            raise ValueError(f"cannot read goal {piece!r}")
        name, minute, added, kind = m.group(1), int(m.group(2)), int(m.group(3) or 0), m.group(4) or ""
        if name:
            current = tidy_name(name)
        if current is None:
            raise ValueError(f"goal minute with no scorer: {text!r}")
        goals.append((current, minute, added, kind))
    return goals


def split_goals(block, home_goals, away_goals):
    """Split a scorer block into home and away lists. A side with no goals is simply left out of the
    block (no semicolon), so the score decides which side a single list belongs to."""
    inner = block.strip()
    if not (inner.startswith("(") and inner.endswith(")")):
        raise ValueError(f"scorer block not in brackets: {block!r}")
    inner = inner[1:-1]
    if ";" in inner:
        h, a = inner.split(";", 1)
        home, away = parse_goal_list(h), parse_goal_list(a)
    elif home_goals and away_goals:
        raise ValueError(f"both sides scored but no ';' in {block!r}")
    elif home_goals:
        home, away = parse_goal_list(inner), []
    else:
        home, away = [], parse_goal_list(inner)
    if (len(home), len(away)) != (home_goals, away_goals):
        raise ValueError(f"scorers {len(home)}-{len(away)} do not match score {home_goals}-{away_goals}: {block!r}")
    return home, away


# --- Line-ups ------------------------------------------------------------------------------------

def _top_level_tokens(text):
    """Split a line-up on ',' and ' - ' outside brackets."""
    tokens, depth, buf, i = [], 0, "", 0
    while i < len(text):
        ch = text[i]
        depth += ch == "("
        depth -= ch == ")"
        if depth == 0 and (ch == "," or text.startswith(" - ", i)):
            tokens.append(buf)
            buf = ""
            i += 3 if ch == " " else 1
            continue
        buf += ch
        i += 1
    tokens.append(buf)
    return [t.strip() for t in tokens if t.strip()]


def parse_lineup(text, reds=None, full_time=90):
    """One team's line-up -> list of dicts with player, started, on, off, minutes, captain.

    Substitution chains read "A (60' B (80' C))": A plays 0 to 60, B 60 to 80, C 80 to 90.
    reds maps player -> minute sent off, which ends their time on the pitch.
    """
    reds = reds or {}
    rows = []
    for tok in _top_level_tokens(text):
        first = tok.split("(", 1)[0]
        chain = [(0, first)] + [(int(m), n) for m, _, n in re.findall(r"\((\d+)(?:\+(\d+))?'\s+([^()]+)", tok)]
        for k, (on, raw) in enumerate(chain):
            name = tidy_name(raw)
            off = chain[k + 1][0] if k + 1 < len(chain) else full_time
            off = min(off, reds.get(name, full_time))
            rows.append({"player": name, "started": k == 0, "on": on, "off": off,
                         "minutes": max(off - on, 0), "captain": "[c]" in raw})
    starters = sum(r["started"] for r in rows)
    if starters != 11:
        raise ValueError(f"expected 11 starters, found {starters}: {text!r}")
    return rows


def parse_cards(text):
    """"A 42', B 90+1'" -> {player: minute}."""
    out = {}
    for piece in [p.strip() for p in text.split(",") if p.strip()]:
        m = re.fullmatch(r"(.*?)\s*" + MINUTE, piece)
        if not m:
            raise ValueError(f"cannot read card {piece!r}")
        out[tidy_name(m.group(1))] = int(m.group(2))
    return out


# --- League file ---------------------------------------------------------------------------------

@dataclass
class LeagueSeason:
    matches: list = field(default_factory=list)      # dicts: match_no, date, home, away, hg, ag, ht_hg, ht_ag
    goals: list = field(default_factory=list)        # dicts: match_no, team, player, minute, added, kind
    appearances: list = field(default_factory=list)  # dicts: match_no, team, player, started, on, off, minutes, captain
    cards: list = field(default_factory=list)        # dicts: match_no, team, player, card, minute


DATE_LINE = re.compile(rf"^{DAY} {MON} (\d{{1,2}})(?: (\d{{4}}))? \d{{1,2}}:\d{{2}}")
SCORE_LINE = re.compile(r"^  (\S.*?) v (\S.*?)\s{2,}(\d+)-(\d+)(?: \((\d+)-(\d+)\))?\s*$")


def parse_league(text, start_year):
    """Parse an openfootball England "full" league file for the season starting in start_year."""
    season = LeagueSeason()
    lines = text.splitlines()
    i, n = 0, len(lines)
    while i < n:
        d = DATE_LINE.match(lines[i])
        if not d or i + 1 >= n or not SCORE_LINE.match(lines[i + 1]):
            i += 1
            continue
        when = season_date(MONTHS[d.group(1)], int(d.group(2)), start_year)
        s = SCORE_LINE.match(lines[i + 1])
        home, away, hg, ag = s.group(1), s.group(2), int(s.group(3)), int(s.group(4))
        no = len(season.matches)
        season.matches.append({"match_no": no, "date": when, "home": home, "away": away, "hg": hg, "ag": ag,
                               "ht_hg": int(s.group(5) or 0), "ht_ag": int(s.group(6) or 0)})
        i += 2
        # scorer block, possibly wrapped over several lines
        if i < n and lines[i].strip().startswith("("):
            block, depth = "", 0
            while i < n:
                block += " " + lines[i].strip()
                depth += lines[i].count("(") - lines[i].count(")")
                i += 1
                if depth <= 0:
                    break
            h_goals, a_goals = split_goals(block.strip(), hg, ag)
        else:
            if hg or ag:
                raise ValueError(f"{when} {home} v {away}: score {hg}-{ag} but no scorers")
            h_goals, a_goals = [], []
        for team, goals in [(home, h_goals), (away, a_goals)]:
            season.goals += [{"match_no": no, "team": team, "player": p, "minute": m, "added": a, "kind": k}
                             for p, m, a, k in goals]
        # line-ups and cards, until the referee line
        blocks, team, buf, yellows, reds = {}, None, "", {}, {}
        while i < n and not lines[i].startswith("Refs:") and not DATE_LINE.match(lines[i]):
            line = lines[i]
            head = re.match(r"^(\S.*?): (.*)$", line)
            if head and head.group(1) in (home, away):
                team, buf = head.group(1), head.group(2)
                blocks[team] = buf
            elif line.strip().startswith("Yellow:") and team:
                yellows[team] = parse_cards(line.split(":", 1)[1])
            elif line.strip().startswith("Red:") and team:
                reds[team] = parse_cards(line.split(":", 1)[1])
            elif line.startswith("      ") and team:
                blocks[team] += " " + line.strip()
            i += 1
        if set(blocks) != {home, away}:
            raise ValueError(f"{when} {home} v {away}: line-ups missing for {set((home, away)) - set(blocks)}")
        for team, lineup in blocks.items():
            for row in parse_lineup(lineup, reds.get(team)):
                season.appearances.append({"match_no": no, "team": team, **row})
            for card, found in [("Yellow", yellows.get(team, {})), ("Red", reds.get(team, {}))]:
                season.cards += [{"match_no": no, "team": team, "player": p, "card": card, "minute": m}
                                 for p, m in found.items()]
    return season


# --- Champions League file -----------------------------------------------------------------------

STAGE_LINE = re.compile(r"^▪\s*(.+?),\s*(.+?)\s*$")
CL_DATE_LINE = re.compile(rf"^\s+{DAY} {MON} (\d{{1,2}})(?: (\d{{4}}))?\s*$")
CL_MATCH_LINE = re.compile(r"^\s+(?:\d{1,2}:\d{2}\s+)?(\S.*?)\s+v\s+(\S.*?)\s{2,}(\d+-\d+.*?)\s*$")


def clean_team(name):
    """"Arsenal FC (ENG)" -> "Arsenal FC"."""
    return re.sub(r"\s*\([A-Z]{3}\)$", "", name).strip()


def parse_cl_score(text):
    """Score text -> dict with hg, ag (after extra time if played), ht_hg, ht_ag, aet, pens_h, pens_a."""
    pens = re.search(r"(\d+)-(\d+) pen\.", text)
    aet = re.search(r"(\d+)-(\d+) a\.e\.t\.", text)
    brackets = re.search(r"\(([^)]*)\)", text)
    plain = re.match(r"(\d+)-(\d+)", text if not pens else text[pens.end():].strip())
    final = aet or plain
    if not final:
        raise ValueError(f"cannot read score {text!r}")
    ht = re.findall(r"(\d+)-(\d+)", brackets.group(1))[-1] if brackets else (None, None)
    return {"hg": int(final.group(1)), "ag": int(final.group(2)), "aet": bool(aet),
            "ht_hg": int(ht[0]) if ht[0] else None, "ht_ag": int(ht[1]) if ht[1] else None,
            "pens_h": int(pens.group(1)) if pens else None, "pens_a": int(pens.group(2)) if pens else None}


def parse_cl(text, start_year):
    """Parse an openfootball Champions League file -> list of match dicts."""
    out, stage, rnd, when = [], None, None, None
    for line in text.splitlines():
        if (m := STAGE_LINE.match(line)):
            stage, rnd = m.group(1), m.group(2)
        elif (m := CL_DATE_LINE.match(line)):
            when = season_date(MONTHS[m.group(1)], int(m.group(2)), start_year)
        elif (m := CL_MATCH_LINE.match(line)):
            if when is None:
                raise ValueError(f"match before any date: {line!r}")
            out.append({"date": when, "stage": stage, "round": rnd, "home": clean_team(m.group(1)),
                        "away": clean_team(m.group(2)), **parse_cl_score(m.group(3))})
    return out


FIXTURE_LINE = re.compile(r"^\s+(?:\d{1,2}:\d{2}\s+)?(\S.*?)\s+v\s+(\S.*?)(?:\s{2,}(\d+)-(\d+)(?:\s*\((\d+)-(\d+)\))?)?\s*$")


def parse_fixtures(text, start_year):
    """A fixture-list file (one line per match, score only once played) -> list of dicts with
    date, matchday, home, away, hg, ag (None until played)."""
    out, rnd, when = [], None, None
    for line in text.splitlines():
        if line.startswith("▪"):
            rnd = line.lstrip("▪ ").strip()
        elif (m := CL_DATE_LINE.match(line)):
            when = season_date(MONTHS[m.group(1)], int(m.group(2)), start_year)
        elif " v " in line and (m := FIXTURE_LINE.match(line)):
            if when is None:
                raise ValueError(f"fixture before any date: {line!r}")
            out.append({"date": when, "matchday": rnd, "home": m.group(1).strip(), "away": m.group(2).strip(),
                        "hg": int(m.group(3)) if m.group(3) else None, "ag": int(m.group(4)) if m.group(4) else None})
    return out


def team_result(gf, ga, pens_f=None, pens_a=None):
    """W, D or L for a team. A tie decided on penalties counts as the shoot-out result."""
    if gf != ga:
        return "W" if gf > ga else "L"
    if pens_f is not None:
        return "W" if pens_f > pens_a else "L"
    return "D"
