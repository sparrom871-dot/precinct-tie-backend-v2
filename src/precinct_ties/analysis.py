"""Read one contest and test for a local excess of exact ties."""

import csv
import io
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

import numpy as np

COLUMNS = {"district", "precinct", "candidate", "votes"}
NEIGHBORS = tuple(range(-10, 0, 2)) + tuple(range(2, 11, 2))
MAX_ROWS = 100_000
MAX_PRECINCTS = 5_000
MAX_SIMULATIONS = 20_000


@dataclass
class Contest:
    precincts: dict[tuple[str, str], dict[str, int]]
    candidates: tuple[str, ...]


def parse_csv(data: bytes) -> Contest:
    """Read UTF-8 long-form data for a single election contest."""
    try:
        source = io.StringIO(data.decode("utf-8-sig"), newline="")
    except UnicodeDecodeError as error:
        raise ValueError("請使用 UTF-8 編碼的 CSV。") from error
    reader = csv.DictReader(source, strict=True)
    precincts = defaultdict(dict)
    try:
        if (
            not reader.fieldnames
            or len(reader.fieldnames) != len(set(reader.fieldnames))
            or not COLUMNS.issubset(reader.fieldnames)
        ):
            raise ValueError("CSV 必須含有 district、precinct、candidate、votes 欄位。")
        for index, row in enumerate(reader, 1):
            if index > MAX_ROWS:
                raise ValueError("CSV 超出可分析的資料列數。")
            if None in row or any(row[field] is None for field in reader.fieldnames):
                raise ValueError(f"第 {reader.line_num} 行欄位數錯誤。")
            district, precinct, candidate, votes = (
                row[field].strip() for field in ("district", "precinct", "candidate", "votes")
            )
            if not district or not precinct or not candidate:
                raise ValueError(f"第 {reader.line_num} 行行政區、所編號與候選人必填。")
            if not re.fullmatch(r"[0-9]{1,7}", votes):
                raise ValueError(f"第 {reader.line_num} 行得票數須為非負整數（最多 7 位數）。")
            entries = precincts[district, precinct]
            if candidate in entries:
                raise ValueError(f"第 {reader.line_num} 行的投開票所與候選人紀錄重複。")
            entries[candidate] = int(votes)
    except csv.Error as error:
        raise ValueError(f"CSV 格式錯誤：{error}") from error
    if not precincts or len(precincts) > MAX_PRECINCTS:
        raise ValueError("投開票所數量須介於 1 到 5,000。")
    candidates = set(next(iter(precincts.values())))
    if len(candidates) < 2 or any(candidates != set(entries) for entries in precincts.values()):
        raise ValueError("各所須有相同的候選人名單，至少兩位。候選人零票請明確填 0。")
    return Contest(dict(precincts), tuple(sorted(candidates)))


def _draw_local_statistics(groups, simulations, seed):
    """Use sequential hypergeometric draws to preserve both fixed margins."""
    rng = np.random.default_rng(seed)
    scores = np.zeros(simulations, dtype=np.int64)
    for precincts in groups.values():
        a_remaining = np.full(simulations, sum(a for a, _ in precincts), dtype=np.int64)
        total_remaining = sum(a + b for a, b in precincts)
        if total_remaining >= 1_000_000_000:
            raise ValueError("單一行政區的兩人合計得票超出模擬支援範圍。")
        for index, (a, b) in enumerate(precincts):
            total = a + b
            if index == len(precincts) - 1:
                a_draw = a_remaining
            else:
                a_draw = rng.hypergeometric(a_remaining, total_remaining - a_remaining, total)
            if total % 2 == 0:
                difference = 2 * a_draw - total
                scores += 10 * (difference == 0) - ((difference != 0) & (abs(difference) <= 10))
            a_remaining = a_remaining - a_draw
            total_remaining -= total
    return scores


def analyze(contest: Contest, candidate_a: str, candidate_b: str, *,
            simulations: int = 10_000, seed: int = 20261206) -> dict:
    if candidate_a == candidate_b or not {candidate_a, candidate_b} <= set(contest.candidates):
        raise ValueError("請選擇兩位不同的候選人。")
    if not 1 <= simulations <= MAX_SIMULATIONS or not 0 <= seed < 2**32:
        raise ValueError("模擬次數須介於 1 到 20,000，種子須為 32 位元非負整數。")
    counts = Counter()
    ties, zero_zero = [], []
    groups = defaultdict(list)
    for (district, precinct), entries in sorted(contest.precincts.items()):
        a, b = entries[candidate_a], entries[candidate_b]
        record = {"district": district, "precinct": precinct, "a": a, "b": b}
        if a + b == 0:
            zero_zero.append(record)
            continue
        groups[district].append((a, b))
        counts[a - b] += 1
        if a == b:
            ties.append(record)
    analyzed = counts.total()
    if not analyzed:
        raise ValueError("兩位候選人合計票數在所有投開票所都為 0。")
    neighbor_total = sum(counts[d] for d in NEIGHBORS)
    score = 10 * len(ties) - neighbor_total
    draws = _draw_local_statistics(groups, simulations, seed)
    exceedances = int(np.count_nonzero(draws >= score))
    p_value = (exceedances + 1) / (simulations + 1)
    low, right_tail, high = np.quantile(draws, [0.025, 0.95, 0.975], method="inverted_cdf") / 10
    return {
        "candidate_a": candidate_a, "candidate_b": candidate_b,
        "total_precincts": len(contest.precincts), "analyzed_precincts": analyzed,
        "ties": ties, "zero_zero": zero_zero, "tie_rate": len(ties) / analyzed,
        "histogram": [{"difference": d, "count": counts[d]} for d in sorted(counts)],
        "neighbors": [{"difference": d, "count": counts[d]} for d in NEIGHBORS],
        "neighbor_mean": neighbor_total / 10,
        "local_excess": score / 10, "p_value": p_value,
        "right_tail_reference": float(right_tail),
        "reference_interval": [float(low), float(high)],
        "simulations": simulations, "seed": seed, "exceedances": exceedances,
        "simulation_histogram": [
            {"excess": int(value) / 10, "count": count}
            for value, count in sorted(Counter(draws.tolist()).items())
        ],
    }


def analyze_csv(data, candidate_a: str, candidate_b: str) -> dict:
    """Read a CSV path, file object, or UTF-8 bytes; independent of HTTP/UI."""
    if isinstance(data, (str, Path)):
        data = Path(data).read_bytes()
    elif hasattr(data, "read"):
        data = data.read()
    if isinstance(data, str):
        data = data.encode("utf-8")
    if not isinstance(data, bytes):
        raise ValueError("CSV must be a path, file object, or bytes.")
    return analyze(parse_csv(data), candidate_a, candidate_b)
