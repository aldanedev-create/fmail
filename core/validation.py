def clean(data, key, limit):
    return str((data or {}).get(key, "")).strip()[:limit]
