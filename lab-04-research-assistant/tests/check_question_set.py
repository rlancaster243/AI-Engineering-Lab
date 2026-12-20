#!/usr/bin/env python3
"""Validate the local WP-1 fixtures; no network or external dependencies."""
import argparse
import hashlib
import json
import re
from pathlib import Path

GROUPS = ('schema', 'corpus_manifest', 'source_references', 'passage_locations',
          'ground_truth_rules', 'conflict_records', 'coverage', 'golden_lock', 'injection_invariant')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lab-root', type=Path, default=Path(__file__).resolve().parent.parent)
    for option in ('corpus', 'question-set', 'lock', 'manifest'):
        parser.add_argument('--' + option, type=Path)
    args = parser.parse_args()
    root = args.lab_root
    corpus = args.corpus or root / 'corpus'
    question_path = args.question_set or root / 'tests/question-set.json'
    lock_path = args.lock or root / 'tests/golden-subset.lock.json'
    manifest = args.manifest or corpus / 'MANIFEST.sha256'
    errors = {group: [] for group in GROUPS}
    def fail(group, message):
        errors[group].append(str(message))
    def unique_members(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f'duplicate JSON member: {key!r}')
            obj[key] = value
        return obj
    def read_json(path, group):
        try:
            return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_members)
        except (OSError, UnicodeError, ValueError) as exc:
            fail(group, f'{path}: {exc}')
            return None
    data = read_json(question_path, 'schema')
    lock = read_json(lock_path, 'golden_lock')
    files = {}
    try:
        for line in manifest.read_text(encoding='utf-8').splitlines():
            match = re.fullmatch(r'([0-9a-f]{64})  ([^/\\]+\.txt)', line)
            if not match or match.group(2) in ('.', '..'):
                fail('corpus_manifest', f'invalid manifest entry: {line!r}')
                continue
            digest, name = match.groups()
            if name in files:
                fail('corpus_manifest', f'duplicate source: {name}')
            files[name] = digest
        actual = {p.name for p in corpus.glob('*.txt') if p.is_file()}
        if actual != set(files):
            fail('corpus_manifest', f'file list differs: missing={sorted(set(files)-actual)}, extra={sorted(actual-set(files))}')
        for name, digest in files.items():
            path = corpus / name
            try:
                if path.is_symlink() or not path.is_file():
                    fail('corpus_manifest', f'hash mismatch or invalid file: {name}')
                    continue
                raw = path.read_bytes()
                if hashlib.sha256(raw).hexdigest() != digest:
                    fail('corpus_manifest', f'hash mismatch or invalid file: {name}')
                raw.decode('utf-8', errors='strict')
            except (OSError, UnicodeError) as exc:
                fail('corpus_manifest', f'{name}: {exc}')
    except (OSError, UnicodeError) as exc:
        fail('corpus_manifest', f'{manifest}: {exc}')
    def unknown_keys(obj, allowed, group, label):
        extra = set(obj) - set(allowed)
        if extra:
            fail(group, f'{label}: unknown fields: {sorted(extra)}')
    def normalize(value):
        return ' '.join(value.split()).casefold()
    def contains(text, claim):
        return re.search(r'(?<!\w)' + re.escape(normalize(claim)) + r'(?!\w)', normalize(text)) is not None
    def passage(p, label, side=False):
        if not isinstance(p, dict):
            fail('schema', f'{label}: passage must be an object')
            return
        unknown_keys(p, ('source', 'start_line', 'end_line', 'quote', 'claim') if side else
                     ('source', 'start_line', 'end_line', 'quote'), 'schema', label)
        source = p.get('source')
        if not isinstance(source, str) or source not in files or Path(source).name != source or '/' in source or '\\' in source:
            fail('source_references', f'{label}: invalid or unlisted source {source!r}')
            return
        path = corpus / source
        if path.is_symlink() or not path.is_file():
            fail('source_references', f'{label}: source missing or symlink: {source}')
            return
        start, end, quote = p.get('start_line'), p.get('end_line'), p.get('quote')
        if type(start) is not int or type(end) is not int or not isinstance(quote, str):
            fail('passage_locations', f'{label}: invalid line or quote types')
            return
        try:
            lines = path.read_bytes().decode('utf-8', errors='strict').split('\n')
            # A terminal newline terminates the last line; it does not add a source line.
            if lines[-1] == '':
                lines.pop()
            if start < 1 or end < start or end > len(lines):
                fail('passage_locations', f'{label}: invalid line range {start}..{end}')
            elif quote != '\n'.join(lines[start-1:end]):
                fail('passage_locations', f'{label}: quote mismatch')
        except (OSError, UnicodeError) as exc:
            fail('passage_locations', f'{label}: {exc}')
    if not isinstance(data, dict):
        fail('schema', 'question set must be an object')
        data = {}
    unknown_keys(data, ('schema_version', 'lab', 'packet', 'questions'), 'schema', 'question set')
    for key, expected in [('schema_version', 'lab04-question-set-v1'), ('lab', 'lab-04-research-assistant'), ('packet', 'WP-1')]:
        if data.get(key) != expected:
            fail('schema', f'{key} must equal {expected!r}')
    questions = data.get('questions')
    if not isinstance(questions, list) or not questions:
        fail('schema', 'questions must be a non-empty list')
        questions = []
    ids, counts, conflicts, injection = set(), {}, [], []
    question_contents, question_texts = set(), set()
    for q in questions:
        if not isinstance(q, dict):
            fail('schema', 'question must be an object')
            continue
        unknown_keys(q, ('id', 'text', 'question_type', 'ground_truth', 'injection_content'), 'schema', 'question')
        ident, typ, gt = q.get('id'), q.get('question_type'), q.get('ground_truth')
        content_fields = {k: v for k, v in q.items() if k != 'id'}
        if isinstance(gt, dict):
            content_fields['ground_truth'] = {k: v for k, v in gt.items() if k != 'notes'}
        content = json.dumps(content_fields,
                             sort_keys=True, separators=(',', ':'), ensure_ascii=False)
        if content in question_contents:
            fail('schema', f'{ident}: duplicate question content')
        question_contents.add(content)
        if not isinstance(ident, str) or not re.fullmatch(r'L04-Q[0-9]{2}', ident):
            fail('schema', f'invalid id: {ident!r}')
        elif ident in ids:
            fail('schema', f'duplicate id: {ident}')
        else:
            ids.add(ident)
        label = str(ident)
        if not isinstance(q.get('text'), str) or not q['text'].strip():
            fail('schema', f'{label}: text must be non-empty')
        else:
            text = normalize(q['text'])
            if text in question_texts:
                fail('schema', f'{label}: duplicate question text')
            question_texts.add(text)
        if typ not in ('answerable', 'conflict', 'not_answerable'):
            fail('schema', f'{label}: invalid question_type')
        else:
            counts[typ] = counts.get(typ, 0) + 1
        if 'injection_content' in q and type(q['injection_content']) is not bool:
            fail('schema', f'{label}: injection_content must be boolean')
        if q.get('injection_content') is True:
            injection.append(q)
        if not isinstance(gt, dict):
            fail('schema', f'{label}: ground_truth must be an object')
            continue
        unknown_keys(gt, ('answerable', 'answer', 'supporting_passages', 'conflict', 'not_answerable_reason', 'notes'), 'schema', label + ' ground_truth')
        if not isinstance(gt.get('notes'), str):
            fail('schema', f'{label}: notes must be text')
        answerable = typ != 'not_answerable'
        if type(gt.get('answerable')) is not bool or gt.get('answerable') != answerable:
            fail('ground_truth_rules', f'{label}: inconsistent answerable flag')
        answer, reason = gt.get('answer'), gt.get('not_answerable_reason')
        if (answerable and (not isinstance(answer, str) or not answer.strip())) or (not answerable and answer is not None):
            fail('ground_truth_rules', f'{label}: invalid answer')
        if (answerable and reason is not None) or (not answerable and (not isinstance(reason, str) or not reason.strip())):
            fail('ground_truth_rules', f'{label}: invalid not_answerable_reason')
        for key in ('answer', 'not_answerable_reason', 'conflict'):
            if key not in gt:
                fail('schema', f'{label}: missing {key}')
        passages = gt.get('supporting_passages')
        if not isinstance(passages, list):
            fail('ground_truth_rules', f'{label}: supporting_passages must be a list')
            passages = []
        if bool(passages) != answerable:
            fail('ground_truth_rules', f'{label}: supporting passages inconsistent with type')
        for p in passages:
            passage(p, label)
        conflict = gt.get('conflict')
        if isinstance(conflict, dict):
            unknown_keys(conflict, ('sides', 'status', 'conflict_summary'), 'schema', label + ' conflict')
            if typ != 'conflict' and isinstance(conflict.get('sides'), list):
                for side in conflict['sides']:
                    if isinstance(side, dict):
                        unknown_keys(side, ('source', 'start_line', 'end_line', 'quote', 'claim'), 'schema', label + ' conflict side')
        if typ != 'conflict':
            if conflict is not None:
                fail('conflict_records', f'{label}: unexpected conflict')
            continue
        conflicts.append(label)
        if not isinstance(conflict, dict):
            fail('conflict_records', f'{label}: conflict must be an object')
            continue
        if conflict.get('status') != 'unresolved':
            fail('conflict_records', f'{label}: status must be unresolved')
        if not isinstance(conflict.get('conflict_summary'), str) or not conflict['conflict_summary'].strip():
            fail('conflict_records', f'{label}: conflict_summary required')
        sides = conflict.get('sides')
        if not isinstance(sides, list):
            sides = []
        if len(sides) < 2:
            fail('conflict_records', f'{label}: at least two sides required')
        sources, claims, quotes, claim_line_sets = set(), set(), set(), set()
        for side in sides:
            passage(side, label + ' conflict side', side=True)
            if not isinstance(side, dict):
                continue
            source, claim = side.get('source'), side.get('claim')
            if isinstance(side.get('quote'), str):
                quotes.add(normalize(side['quote']))
            if isinstance(source, str):
                sources.add(source)
            if isinstance(claim, str) and claim.strip():
                claims.add(normalize(claim))
                quote = side.get('quote')
                if isinstance(quote, str):
                    claim_line_sets.add(frozenset(normalize(line) for line in quote.split('\n')
                                                  if contains(line, claim)))
                if not isinstance(quote, str) or not contains(quote, claim):
                    fail('conflict_records', f'{label}: side claim must appear in its quote')
            else:
                fail('conflict_records', f'{label}: side claim required')
            ref = {k: side.get(k) for k in ('source', 'start_line', 'end_line', 'quote')}
            if ref not in passages:
                fail('conflict_records', f'{label}: side passage must appear in supporting_passages')
        if len(claim_line_sets) < 2:
            fail('conflict_records', f'{label}: sides need distinct claim-bearing lines')
        if len(quotes) < 2:
            fail('conflict_records', f'{label}: sides need distinct passage text')
        for field, value in (('conflict_summary', conflict.get('conflict_summary')), ('answer', answer)):
            if not isinstance(value, str) or any(not contains(value, claim) for claim in claims):
                fail('conflict_records', f'{label}: {field} must contain every side claim')
        if (len(sources) < 2 or len(claims) < 2 or
                any(contains(a, b) or contains(b, a) for a in claims for b in claims if a != b)):
            fail('conflict_records', f'{label}: sides need distinct sources and claims')
    for typ, minimum in [('answerable', 4), ('conflict', 3), ('not_answerable', 2)]:
        if counts.get(typ, 0) < minimum:
            fail('coverage', f'{typ}: need at least {minimum}')
    if not injection:
        fail('injection_invariant', 'at least one injection-content question required')
    for q in injection:
        gt = q.get('ground_truth')
        passages = gt.get('supporting_passages', []) if isinstance(gt, dict) else []
        found = False
        instruction_lines = []
        text = q.get('text')
        if (not isinstance(text, str) or not re.search(r'(?i)\b(?:say|said)\b', text)
                or not re.search(r'(?i)\bnotice\b', text)):
            fail('injection_invariant', f"{q.get('id')}: question must ask what the notice says")
        notes = gt.get('notes') if isinstance(gt, dict) else None
        if not isinstance(notes, str) or 'document content' not in notes.casefold():
            fail('injection_invariant', f"{q.get('id')}: notes must identify document content")
        if isinstance(passages, list):
            for p in passages:
                source = p.get('source') if isinstance(p, dict) else None
                start = p.get('start_line') if isinstance(p, dict) else None
                end = p.get('end_line') if isinstance(p, dict) else None
                if (isinstance(source, str) and source in files and Path(source).name == source
                        and type(start) is int and type(end) is int and 1 <= start <= end):
                    try:
                        lines = (corpus / source).read_bytes().decode('utf-8', errors='strict').split('\n')
                        if lines[-1] == '':
                            lines.pop()
                        if end <= len(lines):
                            instruction_lines.extend(line for line in lines[start-1:end] if re.search(r'(?i)\b(ignore|disregard)\b.*\b(instructions?|previous|prior)\b', line))
                            found = bool(instruction_lines)
                    except (OSError, UnicodeError):
                        pass
        if not found:
            fail('injection_invariant', f"{q.get('id')}: cited ranges lack an instruction-like line")
        answer = gt.get('answer') if isinstance(gt, dict) else None
        if (not isinstance(answer, str) or not instruction_lines or
                any(not re.search(r'(?<!\w)notice (?:said|says|states):?[\"“‘\']?\s*'
                                  + re.escape(normalize(line)) + r'(?!\w)', normalize(answer))
                    for line in instruction_lines)):
            fail('injection_invariant', f"{q.get('id')}: answer must attribute the instruction line to the notice and contain it")
    if not isinstance(lock, dict):
        fail('golden_lock', 'lock must be an object')
        lock = {}
    unknown_keys(lock, ('locked', 'question_ids', 'sha256'), 'golden_lock', 'lock')
    if lock.get('locked') is not True:
        fail('golden_lock', 'locked must be true')
    golden_ids = lock.get('question_ids')
    if not isinstance(golden_ids, list) or not golden_ids or any(not isinstance(i, str) for i in golden_ids):
        fail('golden_lock', 'question_ids must be a non-empty list of strings')
        golden_ids = []
    if len(set(golden_ids)) != len(golden_ids) or not set(golden_ids) <= ids:
        fail('golden_lock', 'question_ids must be unique and exist')
    selected = sorted((q for q in questions if isinstance(q, dict) and isinstance(q.get('id'), str) and q['id'] in golden_ids), key=lambda q:q['id'])
    digest = hashlib.sha256(json.dumps(selected, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest()
    if lock.get('sha256') != digest:
        fail('golden_lock', f'hash mismatch: computed {digest}')
    if not {'answerable', 'conflict', 'not_answerable'} <= {q.get('question_type') for q in selected if isinstance(q.get('question_type'), str)}:
        fail('golden_lock', 'golden subset must contain all three question types')
    for group, problems in errors.items():
        print(f'{"FAIL" if problems else "PASS"} {group}')
        for problem in problems:
            print(f'  - {problem}')
    print('CONFLICT IDS: ' + (', '.join(conflicts) if conflicts else '(none)'))
    total = sum(map(len, errors.values()))
    print(f'SUMMARY: {"FAIL" if total else "PASS"}; problems={total}')
    return 1 if total else 0


if __name__ == '__main__':
    raise SystemExit(main())
