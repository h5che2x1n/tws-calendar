"""Export commemorative dates and suppress reviewed duplicate aliases."""
from datetime import date, timedelta


def apply_milestones(events, original_blocks, config):
    existing = {row['id']: row for row in events}
    if len(existing) != len(events):
        raise ValueError('duplicate structured event id')
    legacy = dict(original_blocks)
    retired = config['retired_duplicate_ids']
    if len(retired) != len(set(retired)):
        raise ValueError('duplicate retired id')
    if any(existing.get(uid, {}).get('status') not in (None, 'cancelled') for uid in retired):
        raise ValueError('review a reactivated retired alias before exporting it')
    published = {uid: row for uid, row in existing.items() if uid not in retired}

    def add(uid, day, title, details, source, *, prior=None, sequence=0):
        if uid in published and published[uid] is not prior:
            raise ValueError('milestone uid collides with an existing event')
        published[uid] = {
            'id': uid, 'title': title, 'details': details, 'source_url': source,
            'status': 'confirmed', 'all_day': True, 'start': day.isoformat(),
            'end': (day + timedelta(days=1)).isoformat(), 'sequence': sequence,
            'updated_at': config['updated_at'],
        }

    first, last = config['birthday_years']
    for member in config['members']:
        for year in range(first, last + 1):
            day = date.fromisoformat(f"{year}-{member['month_day']}")
            uid, prior, sequence = f"birthday-{member['key']}-{year}", None, 0
            if year == member['original_year']:
                uid = member['original_id']
                block = legacy[uid + '@tws-calendar']
                if (f'DTSTART;VALUE=DATE:{day:%Y%m%d}' not in block
                        or 'RRULE:FREQ=YEARLY' not in block):
                    raise ValueError('mismatched legacy recurring birthday')
                sequence = 1 + max(int(line.split(':')[1]) for line in block if line.startswith('SEQUENCE:'))
            if year == 2026 and 'legacy_id' in member:
                uid = member['legacy_id']
                prior = existing[uid]
                if not prior['all_day'] or prior['start'] != day.isoformat() or prior['status'] != 'confirmed':
                    raise ValueError('mismatched legacy birthday')
                sequence = prior['sequence'] + 1
            add(uid, day, f"🎂 {member['name']}生日", '成员生日。', config['birthday_source'],
                prior=prior, sequence=sequence)

    debut = date.fromisoformat(config['debut'])
    for i, numeral in enumerate('一二三四五六七'[:config['last_anniversary']], 1):
        add(f'tws-debut-anniversary-{i}', debut.replace(year=debut.year + i),
            f'🎉 TWS｜出道{numeral}周年', 'TWS 出道纪念日。', config['debut_source'])
    cutoff = date.fromisoformat(config['day_milestone_cutoff_exclusive'])
    interval = config['day_milestone_interval']
    if not isinstance(interval, int) or interval < 1:
        raise ValueError('invalid day milestone interval')
    for n in range(interval, (cutoff - debut).days + 1, interval):
        day = debut + timedelta(days=n - 1)
        add(f'tws-debut-day-{n}', day, f'🎉 TWS｜出道{n}日',
            '出道当天记为第 1 日；这是纪念日，不代表已公布纪念活动。',
            config['day_1000_source'] if n == 1000 else config['debut_source'])
    return list(published.values()), retired
