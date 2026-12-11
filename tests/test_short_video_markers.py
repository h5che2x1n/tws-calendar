import unittest
from calendar_build import build


class ShortVideoMarkerTests(unittest.TestCase):
    def sample(self, title='🎬 TWS｜短视频'):
        return dict(id='clip', title=title, status='confirmed', sequence=3, all_day=False,
                    start='2026-08-01T20:00:00+09:00', end='2026-08-01T20:00:27+09:00',
                    remind_at_start=True, updated_at='2026-08-01T00:00:00Z',
                    source_url='https://www.youtube.com/shorts/abcdefghijk')

    def test_mark_only_summary_and_revision(self):
        event = self.sample()
        normal = build([event]).decode()
        actual = build([event], short_video_markers={'clip': '2026-12-11T12:00:00Z'}).decode()
        expected = normal.replace('SUMMARY:🎬', 'SUMMARY:🎶').replace(
            '20260801T000000Z', '20261211T120000Z').replace('SEQUENCE:3', 'SEQUENCE:4')
        self.assertEqual(actual, expected)

    def test_unlisted_or_already_marked_unchanged(self):
        for title, markers in [
            ('🎬 TWS｜短视频', {'other': '2026-12-11T12:00:00Z'}),
            ('🎶 TWS｜短视频', {'clip': '2026-12-11T12:00:00Z'}),
        ]:
            event = self.sample(title)
            self.assertEqual(build([event]), build([event], short_video_markers=markers))
