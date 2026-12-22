from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

SCHEMA = 'krypton.asset-rights.v1'
OPERATIONS = frozenset({'PREVIEW_PRIVATE','GENERATE_DRAFT','TRANSFORM_AUDIO','REMIX_AUDIO','TRANSLATE_LYRICS','SYNC_TO_VIDEO','EXPORT_PRIVATE','DISTRIBUTE_PUBLIC','MONETIZE','ADVERTISE'})
PUBLIC_OPERATIONS = frozenset({'DISTRIBUTE_PUBLIC','MONETIZE','ADVERTISE'})
RIGHTS_BASES = frozenset({'USER_DECLARED_OWNED','LICENSED','PUBLIC_DOMAIN_DOCUMENTED','UNKNOWN'})
ASSET_KINDS = frozenset({'AUDIO','VOICE_RECORDING','MUSIC_MASTER','COMPOSITION','SAMPLE','LYRICS','VIDEO','IMAGE','VOICE_STEM'})
_SHA256 = re.compile(r'^[a-f0-9]{64}$')
_TERRITORY = re.compile(r'^[A-Z]{2}$')


class CreativeRightsError(ValueError):
    """Malformed or ambiguous asset-rights input."""


def _obj(value: Any, label: str, keys: set[str]) -> dict:
    if not isinstance(value, dict) or set(value) != keys:
        missing = sorted(keys - set(value)) if isinstance(value, dict) else sorted(keys)
        unknown = sorted(set(value) - keys) if isinstance(value, dict) else []
        raise CreativeRightsError(f'{label} fields mismatch; missing={missing}, unknown={unknown}')
    return value


def _time(value: Any, label: str) -> datetime:
    if not isinstance(value, str):
        raise CreativeRightsError(f'{label} must be RFC3339')
    try:
        result = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError as exc:
        raise CreativeRightsError(f'{label} must be RFC3339') from exc
    if result.tzinfo is None or result.utcoffset() is None:
        raise CreativeRightsError(f'{label} must include a timezone')
    return result.astimezone(timezone.utc)


def _window(start: Any, end: Any, now: datetime, label: str) -> str:
    start_at = _time(start, f'{label}.valid_from')
    end_at = None if end is None else _time(end, f'{label}.valid_until')
    if end_at is not None and end_at <= start_at:
        raise CreativeRightsError(f'{label}.valid_until must be later than valid_from')
    if now < start_at:
        return 'NOT_YET_VALID'
    if end_at is not None and now >= end_at:
        return 'EXPIRED'
    return 'ACTIVE'


def _list(value: Any, label: str, allowed: frozenset[str] | None = None) -> list[str]:
    if not isinstance(value, list) or not value:
        raise CreativeRightsError(f'{label} must be a non-empty list')
    if any(not isinstance(x, str) or not x or x != x.strip() for x in value) or len(set(value)) != len(value):
        raise CreativeRightsError(f'{label} must contain unique non-empty strings')
    if allowed is not None and not set(value).issubset(allowed):
        raise CreativeRightsError(f'{label} contains an unsupported value')
    return value


def _territories(value: Any, label: str) -> list[str]:
    result = _list(value, label)
    if any(x not in {'*', 'WORLDWIDE'} and not _TERRITORY.fullmatch(x) for x in result):
        raise CreativeRightsError(f'{label} contains an invalid territory')
    return result


def _scope(record: dict, operation: str, territory: str) -> bool:
    ops = _list(record['permitted_operations'], 'permitted_operations', OPERATIONS)
    countries = _territories(record['permitted_territories'], 'permitted_territories')
    return operation in ops and (territory in countries or '*' in countries or 'WORLDWIDE' in countries)


def evaluate_asset_rights(asset_rights: Any, requested_operation: str, *, territory: str, checked_at: str | datetime | None = None) -> dict[str, Any]:
    """Return a structural preflight, never a legal or dispatch authorization."""
    keys = {'schema','asset_id','asset_sha256','asset_kind','rights_basis','permitted_operations','permitted_territories','valid_from','valid_until','owner_declaration','evidence','contains_identifiable_voice','performer_consents'}
    asset = _obj(asset_rights, 'asset_rights', keys)
    if asset['schema'] != SCHEMA:
        raise CreativeRightsError('unsupported asset-rights schema')
    if not isinstance(asset['asset_id'], str) or not asset['asset_id'].strip():
        raise CreativeRightsError('asset_id is required')
    if not isinstance(asset['asset_sha256'], str) or not _SHA256.fullmatch(asset['asset_sha256']):
        raise CreativeRightsError('asset_sha256 must be lowercase SHA-256')
    if asset['asset_kind'] not in ASSET_KINDS or asset['rights_basis'] not in RIGHTS_BASES:
        raise CreativeRightsError('unsupported asset_kind or rights_basis')
    if type(asset['contains_identifiable_voice']) is not bool:
        raise CreativeRightsError('contains_identifiable_voice must be boolean')
    if requested_operation not in OPERATIONS:
        raise CreativeRightsError('unsupported requested_operation')
    if not isinstance(territory, str) or not _TERRITORY.fullmatch(territory):
        raise CreativeRightsError('territory must be a two-letter uppercase country code')
    if checked_at is None:
        now = datetime.now(timezone.utc)
    elif isinstance(checked_at, datetime):
        if checked_at.tzinfo is None or checked_at.utcoffset() is None:
            raise CreativeRightsError('checked_at must include a timezone')
        now = checked_at.astimezone(timezone.utc)
    else:
        now = _time(checked_at, 'checked_at')
    reasons: list[str] = []
    evidence_refs: list[str] = []
    consent_refs: list[str] = []
    blocked: set[str] = set()
    state = _window(asset['valid_from'], asset['valid_until'], now, 'asset_rights')
    if state != 'ACTIVE':
        reasons.append(f'ASSET_RIGHTS_{state}')
        blocked.add(reasons[-1])
    ops = _list(asset['permitted_operations'], 'permitted_operations', OPERATIONS)
    if requested_operation not in ops:
        reasons.append('OPERATION_NOT_DECLARED')
        blocked.add(reasons[-1])
    countries = _territories(asset['permitted_territories'], 'permitted_territories')
    if territory not in countries and '*' not in countries and 'WORLDWIDE' not in countries:
        reasons.append('TERRITORY_NOT_DECLARED')
        blocked.add(reasons[-1])
    owner_ok = False
    if asset['owner_declaration'] is not None:
        owner = _obj(asset['owner_declaration'], 'owner_declaration', {'status','declaration_ref','declared_at'})
        if owner['status'] not in {'CONFIRMED','REVOKED','NOT_PROVIDED'} or not isinstance(owner['declaration_ref'], str) or not owner['declaration_ref'].strip():
            raise CreativeRightsError('invalid owner declaration')
        _time(owner['declared_at'], 'owner_declaration.declared_at')
        owner_ok = owner['status'] == 'CONFIRMED'
    if asset['rights_basis'] == 'USER_DECLARED_OWNED' and not owner_ok:
        reasons.append('OWNER_DECLARATION_MISSING_OR_REVOKED')
        blocked.add(reasons[-1])
    evidence = asset['evidence']
    if not isinstance(evidence, list):
        raise CreativeRightsError('evidence must be a list')
    evidence_mismatch = False
    for index, item in enumerate(evidence):
        item = _obj(item, f'evidence[{index}]', {'evidence_id','evidence_sha256','review_status','valid_from','valid_until','permitted_operations','permitted_territories'})
        if not isinstance(item['evidence_id'], str) or not item['evidence_id'].strip() or not isinstance(item['evidence_sha256'], str) or not _SHA256.fullmatch(item['evidence_sha256']):
            raise CreativeRightsError('invalid rights evidence identity/hash')
        if item['review_status'] not in {'PENDING','VERIFIED','REJECTED'}:
            raise CreativeRightsError('unsupported evidence review_status')
        if item['review_status'] == 'VERIFIED' and _window(item['valid_from'], item['valid_until'], now, f'evidence[{index}]') == 'ACTIVE':
            if _scope(item, requested_operation, territory):
                evidence_refs.append(item['evidence_id'])
            else:
                evidence_mismatch = True
    consents = asset['performer_consents']
    if not isinstance(consents, list):
        raise CreativeRightsError('performer_consents must be a list')
    consent_mismatch = False
    for index, item in enumerate(consents):
        item = _obj(item, f'performer_consents[{index}]', {'consent_id','consent_sha256','status','valid_from','valid_until','permitted_operations','permitted_territories'})
        if not isinstance(item['consent_id'], str) or not item['consent_id'].strip() or not isinstance(item['consent_sha256'], str) or not _SHA256.fullmatch(item['consent_sha256']):
            raise CreativeRightsError('invalid performer consent identity/hash')
        if item['status'] not in {'PENDING','VERIFIED','REVOKED'}:
            raise CreativeRightsError('unsupported performer consent status')
        if item['status'] == 'VERIFIED' and _window(item['valid_from'], item['valid_until'], now, f'performer_consents[{index}]') == 'ACTIVE':
            if _scope(item, requested_operation, territory):
                consent_refs.append(item['consent_id'])
            else:
                consent_mismatch = True
    if asset['contains_identifiable_voice'] and not consent_refs:
        reason = 'PERFORMER_CONSENT_SCOPE_MISMATCH' if consent_mismatch else 'PERFORMER_CONSENT_MISSING_OR_INVALID'
        reasons.append(reason)
        blocked.add(reason)
    if asset['rights_basis'] in {'LICENSED','PUBLIC_DOMAIN_DOCUMENTED'} and not evidence_refs:
        reason = 'RIGHTS_EVIDENCE_SCOPE_MISMATCH' if evidence_mismatch else 'RIGHTS_EVIDENCE_MISSING_OR_UNVERIFIED'
        reasons.append(reason)
        blocked.add(reason)
    elif asset['rights_basis'] == 'UNKNOWN':
        reasons.append('RIGHTS_BASIS_UNKNOWN')
        blocked.add('RIGHTS_BASIS_UNKNOWN')
    if any(reason in blocked for reason in reasons):
        decision = 'BLOCKED'
    elif asset['rights_basis'] == 'USER_DECLARED_OWNED' and not evidence_refs:
        if requested_operation in PUBLIC_OPERATIONS:
            decision = 'REVIEW_REQUIRED'
            reasons.append('PUBLIC_USE_REQUIRES_INDEPENDENT_RIGHTS_EVIDENCE')
        else:
            decision = 'DRAFT_ONLY'
            reasons.append('OWNER_DECLARATION_ONLY')
    else:
        decision = 'EVIDENCE_PRESENT'
    return {
        'schema': 'krypton.asset-rights-preflight-result.v1',
        'asset_id': asset['asset_id'], 'asset_sha256': asset['asset_sha256'],
        'requested_operation': requested_operation, 'territory': territory,
        'decision': decision, 'reason_codes': reasons,
        'evidence_refs': evidence_refs, 'performer_consent_refs': consent_refs,
        'checked_at': now.isoformat().replace('+00:00','Z'),
        'authorization': False, 'legal_rights_verified': False,
        'dispatch_allowed': False, 'miniature_review_required': True,
    }
