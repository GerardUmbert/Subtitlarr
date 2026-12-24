import pytest

from app.bazarr.schemas import LanguageInfo, MovieDetail, SubtitleInfo, WantedMovie
from app.db import database, repository
from app.engine import poller


class FakeClientWithEnglishSource:
    """A movie is wanted in Spanish and Bazarr already has an English
    subtitle for it — pick_source_language should resolve to 'en'."""

    async def iter_all_wanted_episodes(self):
        return
        yield  # pragma: no cover

    async def iter_all_wanted_movies(self):
        yield WantedMovie(
            title="Fastball",
            missing_subtitles=[LanguageInfo(name="Spanish", code2="es", code3="spa")],
            radarrId=1277,
        )

    async def get_movie_detail(self, radarr_id: int):
        return MovieDetail(
            missing_subtitles=[], monitored=True,
            path="/movies/Fastball/Fastball.mkv", radarrId=radarr_id,
            subtitles=[
                SubtitleInfo(
                    name="English", code2="en", code3="eng", forced=False, hi=False,
                    path="/movies/Fastball/Fastball.en.srt", file_size=1000,
                    embedded_track_id=None,
                )
            ],
            title="Fastball", sceneName=None,
        )

    async def get_episode_detail(self, sonarr_episode_id: int):
        return None


class FakeClientWantingTwoLanguages:
    """A movie is wanted in both English and Portuguese, with an existing
    English subtitle as the only source — used to verify the target
    allowlist filters out unwanted target languages before an item row is
    ever created for them."""

    async def iter_all_wanted_episodes(self):
        return
        yield  # pragma: no cover

    async def iter_all_wanted_movies(self):
        yield WantedMovie(
            title="Two Targets",
            missing_subtitles=[
                LanguageInfo(name="English", code2="en", code3="eng"),
                LanguageInfo(name="Portuguese", code2="pt", code3="por"),
            ],
            radarrId=7,
        )

    async def get_movie_detail(self, radarr_id: int):
        return MovieDetail(
            missing_subtitles=[], monitored=True,
            path="/movies/Two/Two.mkv", radarrId=radarr_id,
            subtitles=[
                SubtitleInfo(
                    name="Spanish", code2="es", code3="spa", forced=False, hi=False,
                    path="/movies/Two/Two.es.srt", file_size=1000,
                    embedded_track_id=None,
                )
            ],
            title="Two Targets", sceneName=None,
        )

    async def get_episode_detail(self, sonarr_episode_id: int):
        return None


class FakeClientWithNoSource:
    """A movie is wanted in Spanish and Bazarr has NO other-language
    subtitle at all — should be marked skipped_no_source immediately."""

    async def iter_all_wanted_episodes(self):
        return
        yield  # pragma: no cover

    async def iter_all_wanted_movies(self):
        yield WantedMovie(
            title="No Source Movie",
            missing_subtitles=[LanguageInfo(name="Spanish", code2="es", code3="spa")],
            radarrId=42,
        )

    async def get_movie_detail(self, radarr_id: int):
        return MovieDetail(
            missing_subtitles=[], monitored=True,
            path="/movies/None/None.mkv", radarrId=radarr_id,
            subtitles=[], title="No Source Movie", sceneName=None,
        )

    async def get_episode_detail(self, sonarr_episode_id: int):
        return None


@pytest.fixture
def conn(tmp_path):
    db_path = str(tmp_path / "test.db")
    c = database.connect(db_path)
    database.apply_migrations(c)
    yield c
    c.close()


@pytest.mark.asyncio
async def test_poll_eagerly_previews_source_language(conn):
    """The Queue UI should show a real source language, not '?', for any
    item Bazarr already has a usable source subtitle for — resolved at
    poll time, before any translation has been attempted."""
    await poller.poll_once(conn, FakeClientWithEnglishSource())

    row = conn.execute(
        "SELECT * FROM items WHERE bazarr_id = 1277 AND target_language = 'es'"
    ).fetchone()
    assert row["status"] == "pending"
    assert row["source_language"] == "en"


@pytest.mark.asyncio
async def test_poll_marks_skipped_no_source_immediately_when_nothing_available(conn):
    await poller.poll_once(conn, FakeClientWithNoSource())

    row = conn.execute(
        "SELECT * FROM items WHERE bazarr_id = 42 AND target_language = 'es'"
    ).fetchone()
    assert row["status"] == "skipped_no_source"
    assert row["source_language"] is None


@pytest.mark.asyncio
async def test_preview_does_not_overwrite_an_already_done_items_source(conn):
    """A previously-completed item's recorded source_language reflects what
    was ACTUALLY used to translate it — a later poll must never overwrite
    that with a fresh preview resolution."""
    await poller.poll_once(conn, FakeClientWithEnglishSource())
    row = conn.execute(
        "SELECT id FROM items WHERE bazarr_id = 1277 AND target_language = 'es'"
    ).fetchone()
    repository.update_item_status(
        conn, row["id"], "done", source_language="fr", mark_completed=True
    )

    await poller.poll_once(conn, FakeClientWithEnglishSource())

    row = conn.execute("SELECT * FROM items WHERE id = ?", (row["id"],)).fetchone()
    assert row["status"] == "done"
    assert row["source_language"] == "fr"  # untouched, not overwritten to 'en'


@pytest.mark.asyncio
async def test_repeated_poll_preserves_first_seen_wanted_for_still_pending_item(conn):
    """Regression test: poll_once used to purge (delete) every non-done
    item unconditionally before re-syncing, including ones Bazarr still
    currently wants — so a still-pending item got deleted and reinserted
    as brand new on every single poll, resetting first_seen_wanted to
    "now" every time. Since first_seen_wanted anchors the age-gate clock
    and nothing else advances it, the scheduled (age-gated) run's queue
    was silently empty every day in production — an item could never
    accumulate a single day of age. A still-wanted pending item's
    first_seen_wanted must survive repeated polls unchanged."""
    await poller.poll_once(conn, FakeClientWithEnglishSource())
    row = conn.execute(
        "SELECT id, first_seen_wanted FROM items WHERE bazarr_id = 1277 AND target_language = 'es'"
    ).fetchone()
    original_id = row["id"]
    original_first_seen = row["first_seen_wanted"]

    await poller.poll_once(conn, FakeClientWithEnglishSource())
    await poller.poll_once(conn, FakeClientWithEnglishSource())

    row = conn.execute(
        "SELECT id, first_seen_wanted, status FROM items WHERE bazarr_id = 1277 AND target_language = 'es'"
    ).fetchone()
    assert row["id"] == original_id  # same row, never deleted-and-reinserted
    assert row["first_seen_wanted"] == original_first_seen
    assert row["status"] == "pending"


@pytest.mark.asyncio
async def test_target_allowlist_filters_unwanted_target_languages(conn):
    """Bazarr's profile can want a language purely as a fallback SOURCE
    (e.g. EN, to guarantee a translatable file exists) without Subtitlarr
    ever creating a job to translate INTO it — the allowlist restricts
    which of Bazarr's wanted targets actually become item rows."""
    repository.set_config(conn, "target_lang_allowlist", ["pt"])

    await poller.poll_once(conn, FakeClientWantingTwoLanguages())

    en_row = conn.execute(
        "SELECT * FROM items WHERE bazarr_id = 7 AND target_language = 'en'"
    ).fetchone()
    assert en_row is None  # never created — 'en' isn't in the allowlist

    pt_row = conn.execute(
        "SELECT * FROM items WHERE bazarr_id = 7 AND target_language = 'pt'"
    ).fetchone()
    assert pt_row is not None
    assert pt_row["status"] == "pending"


@pytest.mark.asyncio
async def test_poll_still_purges_items_bazarr_no_longer_wants(conn):
    """The other half of the fix above: an item must still be purged once
    Bazarr genuinely stops reporting it as wanted (e.g. the language was
    fulfilled another way) — only STILL-wanted items are meant to survive
    a poll untouched."""
    await poller.poll_once(conn, FakeClientWithEnglishSource())
    row = conn.execute(
        "SELECT id FROM items WHERE bazarr_id = 1277 AND target_language = 'es'"
    ).fetchone()
    assert row is not None

    class FakeClientWantingNothing:
        async def iter_all_wanted_episodes(self):
            return
            yield  # pragma: no cover

        async def iter_all_wanted_movies(self):
            return
            yield  # pragma: no cover

        async def get_movie_detail(self, radarr_id: int):
            return None

        async def get_episode_detail(self, sonarr_episode_id: int):
            return None

    await poller.poll_once(conn, FakeClientWantingNothing())

    row = conn.execute(
        "SELECT id FROM items WHERE bazarr_id = 1277 AND target_language = 'es'"
    ).fetchone()
    assert row is None  # purged — Bazarr no longer wants it


@pytest.mark.asyncio
async def test_empty_target_allowlist_restricts_nothing(conn):
    """No config set (or an empty list) is the default 'no restriction'
    state — matches source_priority's existing empty-means-unrestricted
    convention, so upgrading users see no behavior change until they
    explicitly opt in."""
    await poller.poll_once(conn, FakeClientWantingTwoLanguages())

    for lang in ("en", "pt"):
        row = conn.execute(
            "SELECT * FROM items WHERE bazarr_id = 7 AND target_language = ?", (lang,)
        ).fetchone()
        assert row is not None


@pytest.mark.asyncio
async def test_poll_carries_on_when_one_item_cannot_be_read(conn):
    class FakeClientWithOneBrokenMovie(FakeClientWithEnglishSource):
        async def iter_all_wanted_movies(self):
            for radarr_id in (752, 1277):
                yield WantedMovie(
                    title=f"Movie {radarr_id}",
                    missing_subtitles=[LanguageInfo(name="Spanish", code2="es", code3="spa")],
                    radarrId=radarr_id,
                )

        async def get_movie_detail(self, radarr_id: int):
            if radarr_id == 752:
                raise ValueError("unreadable record")
            return await super().get_movie_detail(radarr_id)

    result = await poller.poll_once(conn, FakeClientWithOneBrokenMovie())

    assert result["movies_seen"] == 2
    row = conn.execute("SELECT * FROM items WHERE bazarr_id = 1277").fetchone()
    assert row["source_language"] == "en"
