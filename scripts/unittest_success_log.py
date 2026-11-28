"""Read complete verbose unittest successes without losing warning-split cases.

Receipt parsing only: no test imports/execution and no source/log mutation.
A standalone success belongs only to the one preceding unfinished test.
"""
import hashlib
from pathlib import Path
import re

START = re.compile(r'^(test_\w+) \(([^)]+)\) \.\.\.(.*)$')
SUMMARY = re.compile(r'^Ran (\d+) tests? in [0-9]+(?:\.[0-9]+)?s$')
WARNING = re.compile(r'^.+:\d+: [A-Za-z_]\w*Warning: .+$')
BAD = re.compile(r'^(?:FAIL(?:ED)?|ERROR|skipped\b|expected failure\b|unexpected success\b|Traceback \(most recent call last\))', re.I)
RESOURCE_ADVICE = 'ResourceWarning: Enable tracemalloc to get the object allocation traceback'


def parse_text(text, expected_count, expected_ids=None):
    pending, events, warnings, summary, ended = None, [], [], None, False
    active_warning = None
    full_ids, short_ids = set(), set()

    def complete(line):
        nonlocal pending, active_warning
        if pending is None:
            raise ValueError('Success has no pending test at line ' + str(line))
        events.append(dict(pending, success_line=line))
        pending = None
        active_warning = None

    def diagnostic(value, line):
        nonlocal active_warning
        context = pending['case_id'] if pending is not None else None
        if WARNING.fullmatch(value):
            active_warning = dict(case_id=context, line=line, raw_lines=[value], suite_setup=context is None)
            warnings.append(active_warning)
        elif active_warning is not None and active_warning['case_id'] == context and (
                value[:1].isspace() or (value == RESOURCE_ADVICE and ': ResourceWarning:' in active_warning['raw_lines'][0])):
            active_warning['raw_lines'].append(value)
        else:
            raise ValueError('Unrecognized pending-test diagnostic at line ' + str(line))

    for line, value in enumerate(text.splitlines(), 1):
        if not value.strip():
            continue
        if value[:1].isspace() and START.fullmatch(value.lstrip()):
            raise ValueError('Indented test start cannot be a warning source line')
        start = START.fullmatch(value)
        if start:
            if pending is not None or summary is not None or ended:
                raise ValueError('New test starts before pending success or after summary at line ' + str(line))
            method, full, tail = start.groups()
            if not re.fullmatch(r'[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+', full) or full.rsplit('.', 1)[-1] != method:
                raise ValueError('Start method and full test ID disagree at line ' + str(line))
            short = '.'.join(full.split('.')[-2:])
            if full in full_ids or short in short_ids:
                raise ValueError('Duplicate test ID at line ' + str(line))
            full_ids.add(full)
            short_ids.add(short)
            active_warning = None
            pending = dict(full_id=full, case_id=short, start_line=line)
            tail = tail.lstrip()
            if tail == 'ok':
                complete(line)
            elif tail:
                if BAD.match(tail):
                    raise ValueError('Test is not an ordinary success at line ' + str(line))
                diagnostic(tail, line)
            continue
        if value == 'ok':
            if summary is not None or ended:
                raise ValueError('Success appears after suite summary')
            complete(line)
            continue
        match = SUMMARY.fullmatch(value)
        if match:
            if summary is not None or pending is not None or ended:
                raise ValueError('Duplicate or premature suite summary')
            summary = int(match[1])
            active_warning = None
            if summary != len(events):
                raise ValueError('Summary count differs from completed ordered successes')
            continue
        if value == 'OK':
            if summary is None or ended or pending is not None:
                raise ValueError('Missing summary or repeated suite success')
            ended = True
            continue
        if BAD.match(value.lstrip()) or value.startswith(('OK ', 'Ran ', 'test_')):
            raise ValueError('Failure, skip, malformed start or malformed summary at line ' + str(line))
        if re.fullmatch(r'-{10,}', value):
            if pending is not None or summary is not None or ended:
                raise ValueError('Separator interrupts pending test or follows suite summary')
            active_warning = None
            continue
        if summary is not None or ended:
            raise ValueError('Unexpected output after suite summary at line ' + str(line))
        diagnostic(value, line)
    if pending is not None or not ended or summary != expected_count or len(events) != expected_count:
        raise ValueError('Incomplete/failed/skipped run or unexpected completed count')
    ordered = [event['case_id'] for event in events]
    if expected_ids is not None and (len(expected_ids) != len(set(expected_ids)) or set(ordered) != set(expected_ids)):
        raise ValueError('Missing or unexpected declared test IDs')
    return dict(full_ids=[event['full_id'] for event in events], case_ids=ordered,
                events=events, warnings=warnings, summary_count=summary, suite_OK=True,
                skips=0, failures=0, errors=0)


def parse_path(path, expected_count, expected_ids=None):
    raw = Path(path).read_bytes()
    result = parse_text(raw.decode('utf-8-sig'), expected_count, expected_ids)
    result['raw_log_sha256'] = hashlib.sha256(raw).hexdigest()
    return result


def read_successful_cases(path):
    """Return actual full IDs only after one complete, positive, unskipped run."""
    text = Path(path).read_text(encoding='utf-8-sig')
    summaries = [SUMMARY.fullmatch(line) for line in text.splitlines()]
    counts = [int(match[1]) for match in summaries if match is not None]
    if len(counts) != 1 or counts[0] <= 0:
        raise ValueError('Exactly one positive suite summary required: ' + str(path))
    return parse_text(text, counts[0])['full_ids']
