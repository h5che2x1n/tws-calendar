from datetime import date, timedelta
import json
from pathlib import Path
import unittest

from calendar_build import build, original_events
from calendar_milestones import apply_milestones


class CalendarMilestonesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = Path(__file__).resolve().parents[1] / 'data'
        cls.config = json.loads((cls.data / 'calendar_milestones.json').read_text())
        cls.original = (cls.data / 'original.ics').read_text()
        cls.events = sum([json.loads((cls.data / (f + '.json')).read_text())
                          for f in ('events', 'history', 'auto_events')], [])
        cls.rows, cls.excluded = apply_milestones(cls.events, original_events(cls.original), cls.config)
        cls.export = build(cls.rows, cls.original, excluded_ids=cls.excluded).decode()

    def test_birthdays_are_unique_and_bounded(self):
        birthdays = [r for r in self.rows if r['title'].endswith('生日') and r['details'] == '成员生日。']
        self.assertEqual(len(birthdays), 48)
        self.assertEqual(len({(r['title'], r['start']) for r in birthdays}), 48)
        for name, mmdd in (('申惟','11-07'),('金道勋','01-30'),('崔英宰','05-31'),
                           ('韩振','01-05'),('韩志薰','03-28'),('李炅潣','10-02')):
            self.assertEqual({r['start'] for r in birthdays if r['title'] == f'🎂 {name}生日'},
                             {f'{year}-{mmdd}' for year in range(2024, 2032)})
        for r in birthdays:
            self.assertTrue(r['all_day'])
            self.assertEqual(date.fromisoformat(r['end']) - date.fromisoformat(r['start']), timedelta(days=1))
        self.assertNotIn('RRULE:FREQ=YEARLY', self.export)

    def test_anniversaries_and_day_one_count(self):
        days = {r['id']: r['start'] for r in self.rows if r['id'].startswith('tws-debut-')}
        self.assertEqual(days, {**{f'tws-debut-anniversary-{n}': f'{2024+n}-01-22' for n in range(1,8)},
                                'tws-debut-day-1000': '2026-10-17', 'tws-debut-day-2000': '2029-07-13'})

    def test_retired_aliases_not_exported_but_real_cancellations_remain(self):
        self.assertIn('history-20250104-golden-disc', self.excluded)
        for uid in self.excluded:
            self.assertNotIn(f'UID:{uid}@tws-calendar\r\n', self.export)
        for row in self.events:
            if row['status'] == 'cancelled' and row['id'] not in self.excluded:
                self.assertIn(f"UID:{row['id']}@tws-calendar\r\n", self.export)
