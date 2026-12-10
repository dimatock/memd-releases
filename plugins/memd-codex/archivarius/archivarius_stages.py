"""Ordered audit stages and their result handoff, independent of adapter permissions."""

import re


def stage_plan(configured, defaults, adapters):
    stages = defaults if configured is None else configured
    if not isinstance(stages, list) or not stages:
        raise ValueError('stages must be a nonempty ordered list')
    result, known = [], set()
    for row in stages:
        if not isinstance(row, dict) or set(row) - {'id', 'adapter', 'inputs'}:
            raise ValueError('stage accepts only id, adapter, inputs')
        name, adapter, inputs = row.get('id'), row.get('adapter', ''), row.get('inputs', [])
        if not isinstance(name, str) or (not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', name)
                                        and not (configured is None and name == '')) or name in known:
            raise ValueError('stage id must be unique and contain only letters, digits, underscores or hyphens')
        if not isinstance(adapter, str) or adapter not in adapters:
            raise ValueError('unknown stage adapter')
        if (not isinstance(inputs, list) or any(not isinstance(item, str) for item in inputs)
                or len(inputs) != len(set(inputs)) or not set(inputs).issubset(known)):
            raise ValueError('stage inputs must name distinct earlier stages')
        result.append({'id': name, 'adapter': adapter, 'inputs': list(inputs)})
        known.add(name)
    return result


def stage_context(results, inputs, merge_pending):
    if not inputs:
        return None
    pending, resolved, reports, complete = [], [], [], True
    for name in inputs:
        result = results.get(name)
        if result is None:
            complete = False
            continue
        pending = merge_pending(pending, result['pending'], result['resolved'])
        resolved = merge_pending(resolved, result['resolved'], result['pending'])
        reports.append(result['report'])
        complete = complete and result.get('complete', True)
    return {'report': '\n'.join(reports), 'pending': pending, 'resolved': resolved,
            'complete': complete, 'stages': list(inputs)}


def save_stage_result(results, name, path, report, pending, resolved, complete, fingerprint, save, dependencies=None):
    snapshot = {'report': str(report), 'pending': pending, 'resolved': resolved, 'complete': complete}
    if dependencies is not None:
        snapshot['dependencies'] = dependencies
    # A partial result is useful context, never a successful queue checkpoint.
    save(path, {'fingerprint': fingerprint if complete else '', **snapshot})
    results[name] = snapshot
    return snapshot
