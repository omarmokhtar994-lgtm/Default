# © 2026 Omar Mokhtar. All rights reserved.
"""Users and runs, kept in one SQLite file (stdlib only).

Passwords are stored only as salted scrypt hashes (Werkzeug). Five wrong
passwords lock the account for 15 minutes; a successful login clears it.
"""
from __future__ import annotations

import json
import re
import secrets
import sqlite3
import threading
import time
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from werkzeug.security import check_password_hash, generate_password_hash

LOCK_AFTER_FAILURES = 5
TEMP_PASSWORD_DAYS = 7
PASSWORD_MAX_DAYS = 30   # owner, 2026-11-11: a password older than this must be changed before anything else
PASSWORD_WARN_DAYS = 7   # ... and from this many days before, every page says how many days are left
LOCK_SECONDS = 15 * 60

SCHEMA = """
create table if not exists users (
    id integer primary key,
    username text unique not null,
    display_name text not null,
    password_hash text not null,
    is_admin integer not null default 0,
    active integer not null default 1,
    must_change integer not null default 1,
    failed integer not null default 0,
    locked_until real not null default 0,
    created real not null,
    is_supervisor integer not null default 0,
    all_programs integer not null default 0,
    is_associate integer not null default 0,
    roster_name text not null default ''
);
create table if not exists programs (
    id integer primary key autoincrement,
    name text unique not null,
    key text unique not null,
    start_day integer not null default 0,
    run_mode text not null default 'QUICK',
    options text not null default '',
    created real not null
);
create table if not exists lobs (
    id integer primary key autoincrement,
    program_id integer not null,
    name text not null,
    key text unique not null,
    created real not null,
    unique (program_id, name)
);
create table if not exists aux_departments (
    id integer primary key autoincrement,
    program_id integer not null,
    name text not null,
    created real not null
);
create table if not exists aux_people (
    id integer primary key autoincrement,
    department_id integer not null,
    name text not null,
    created real not null
);
create table if not exists associate_channels (
    program_id integer not null,
    name text not null collate nocase,
    channels text not null,
    user_id integer,
    updated real not null,
    primary key (program_id, name)
);
create table if not exists channel_moves (
    id integer primary key autoincrement,
    program text not null,
    shift_date text not null,
    associate text not null,
    start integer not null,
    end_min integer not null,
    channel text not null,
    user_id integer,
    at real not null
);
create table if not exists interval_targets (
    program text not null,
    week_start text not null,
    target integer not null,
    user_id integer,
    at real not null,
    primary key (program, week_start)
);
create table if not exists operating_days (
    program text primary key,
    start integer not null,
    user_id integer,
    at real not null
);
create table if not exists leave_requests (
    id integer primary key autoincrement,
    program text not null,
    associate text not null,
    user_id integer not null,
    kind text not null,
    first_day text not null,
    last_day text not null,
    note text not null default '',
    status text not null default 'waiting_tm',
    asked real not null,
    tm_id integer,
    tm_at real,
    rta_id integer,
    rta_at real,
    reason text not null default '',
    outcome text not null default ''
);
create table if not exists change_requests (
    id integer primary key autoincrement,
    kind text not null,
    program text not null,
    shift_date text not null,
    names text not null default '[]',
    requester_id integer not null,
    requester_name text not null default '',
    detail text not null default '{}',
    why text not null default '',
    status text not null default 'waiting',
    asked real not null,
    decided_by integer,
    decided_at real,
    decision text not null default '',
    outcome text not null default ''
);
create table if not exists swap_requests (
    id integer primary key autoincrement,
    program text not null,
    day text not null,
    asker text not null,
    asker_user integer not null,
    other text not null,
    asker_cell text not null,
    other_cell text not null,
    note text not null default '',
    status text not null default 'waiting_other',
    asked real not null,
    answered_at real,
    decided_by integer,
    decided_at real,
    reason text not null default '',
    outcome text not null default ''
);
create table if not exists leave_balances (
    program text not null,
    associate text not null,
    year integer not null,
    days real not null,
    user_id integer,
    at real not null,
    primary key (program, associate, year)
);
create table if not exists shrinkage_maps (
    program text primary key,
    mapping text not null,
    user_id integer,
    at real not null
);
create table if not exists volume_actuals (
    program text not null,
    channel text not null,
    day text not null,
    minute integer not null,
    offered real not null,
    aht real,
    primary key (program, channel, day, minute)
);
create table if not exists volume_forecasts (
    program text not null,
    channel text not null,
    week_start text not null,
    total integer not null,
    days text not null default '{}',
    grid text not null default '',
    basis text not null default '',
    user_id integer,
    at real not null,
    primary key (program, channel, week_start)
);
create table if not exists volume_drivers (
    program text primary key,
    drivers text not null,
    user_id integer,
    at real not null
);
create table if not exists volume_settings (
    program text primary key,
    settings text not null,
    user_id integer,
    at real not null
);
create table if not exists channel_drafts (
    schedule_id integer not null,
    day text not null,
    plan text not null,
    user_id integer,
    updated real not null,
    primary key (schedule_id, day)
);
create table if not exists break_drafts (
    schedule_id integer not null,
    day text not null,
    rows text not null,
    user_id integer,
    updated real not null,
    primary key (schedule_id, day)
);
create table if not exists user_programs (
    user_id integer not null,
    program_id integer not null,
    primary key (user_id, program_id)
);
create table if not exists runs (
    id text primary key,
    user_id integer not null references users(id),
    workbook text not null,
    mode text not null,
    status text not null,
    message text not null default '',
    exit_code integer,
    verdict text not null default '',
    created real not null,
    started real,
    finished real,
    resume integer not null default 0,
    options text not null default '',
    program text not null default '',
    week_start text not null default '',
    metrics text not null default '',
    engine_outcome text not null default ''
);
create table if not exists schedules (
    id integer primary key autoincrement,
    run_id text not null,
    program text not null default '',
    week_start text not null default '',
    kind text not null,
    number integer not null,
    label text not null,
    base_id integer,
    user_id integer,
    created real not null,
    updated real not null,
    in_use integer not null default 0,
    file text not null,
    week text not null default '',
    checks text not null default ''
);
create table if not exists schedule_changes (
    id integer primary key autoincrement,
    schedule_id integer not null,
    user_id integer not null,
    at real not null,
    associate text not null,
    day text not null,
    old text not null,
    new text not null,
    reason text not null default '',
    severity text not null default '',
    problems text not null default ''
);
create table if not exists attendance (
    program text not null,
    shift_date text not null,
    associate text not null,
    status text not null,
    from_min integer,
    to_min integer,
    billable integer not null default 0,
    user_id integer not null,
    at real not null,
    primary key (program, shift_date, associate)
);
create table if not exists actual_breaks (
    program text not null,
    shift_date text not null,
    associate text not null,
    idx integer not null,
    kind text not null,
    start integer not null,
    user_id integer not null,
    at real not null,
    primary key (program, shift_date, associate, idx)
);
create table if not exists events (
    id integer primary key autoincrement,
    at real not null,
    user_id integer,
    kind text not null,
    program text not null default '',
    week_start text not null default '',
    run_id text not null default '',
    schedule_id integer,
    subject text not null default '',
    detail text not null default ''
);
create index if not exists events_at on events (at);
create table if not exists activities (
    id integer primary key autoincrement,
    program text not null,
    shift_date text not null,
    associate text not null,
    kind text not null,
    start integer not null,
    end_min integer not null,
    billable integer not null default 0,
    note text not null default '',
    user_id integer not null,
    at real not null
);
create table if not exists role_permissions (
    role text not null,
    key text not null,
    allowed integer not null,
    primary key (role, key)
);
create table if not exists outside_cover (
    id integer primary key autoincrement,
    program text not null,
    shift_date text not null,
    associate text not null,
    role text not null,
    start integer not null,
    end_min integer not null,
    channel text not null default '',
    language text not null default '',
    user_id integer not null,
    at real not null
);
create table if not exists revoked_sessions (
    user_id integer not null,
    at real not null,
    revoked real not null,
    primary key (user_id, at)
);
create table if not exists app_settings (
    key text primary key,
    value text not null
);
create table if not exists incidents (
    id integer primary key autoincrement,
    program text not null,
    shift_date text not null,
    associate text not null,
    kind text not null,
    idx integer not null default 0,
    minutes integer not null default 0,
    note text not null default '',
    user_id integer not null,
    at real not null
);
create table if not exists day_log (
    id integer primary key autoincrement,
    program text not null,
    shift_date text not null,
    associate text not null,
    what text not null,
    user_id integer not null,
    at real not null
);
create table if not exists day_actions (
    id integer primary key autoincrement,
    program text not null,
    shift_date text not null,
    user_id integer not null,
    at real not null,
    label text not null default '',
    kind text not null default 'single',
    changes text not null default '[]',
    log_ids text not null default '[]',
    undo_of integer,
    undone_at real,
    undone_by integer,
    sent_at real,
    sends integer not null default 0
);
create index if not exists day_actions_day on day_actions (program, shift_date);
create table if not exists notify_settings (
    unit text primary key,
    link text not null default '',
    service text not null default '',
    mode text not null default 'off',
    kinds text not null default '',
    hold integer not null default 120,
    morning text not null default '',
    morning_day text not null default 'same',
    site text not null default '',
    saved_by integer,
    saved_at real
);
create table if not exists notify_items (
    id integer primary key autoincrement,
    log_id integer,
    unit text not null,
    shift_date text not null,
    associate text not null,
    kind text not null,
    text text not null,
    ref text not null default '',
    before text not null default '',
    after text not null default '',
    by_name text not null default '',
    at real not null,
    status text not null,
    reason text not null default '',
    post_id integer
);
create index if not exists notify_items_unit on notify_items (unit, shift_date, status);
create table if not exists hc_moves (
    program text not null,
    week_start text not null,
    associate text not null,
    kind text not null,
    reason text not null,
    note text not null default '',
    user_id integer,
    at real not null,
    primary key (program, week_start, associate, kind)
);
create table if not exists notify_posts (
    id integer primary key autoincrement,
    unit text not null,
    shift_date text not null,
    what text not null,
    service text not null default '',
    count integer not null default 0,
    status text not null,
    tries integer not null default 0,
    next_at real,
    sent_at real,
    reason text not null default '',
    body text not null default '',
    made_at real not null
);
"""


_PASTE_JUNK = " \t\r\n\x0b\x0c\u00a0\u200b\u200c\u200d\u2060\ufeff"


def clean_password(password: str) -> str:
    """Phase AU: a password without what a paste or a chat app adds around it: spaces, line breaks, a non-breaking space,
    zero-width characters at either end. What is inside is untouched."""
    return (password or "").strip(_PASTE_JUNK)


MIN_PASSWORD_LENGTH = 10  # the floor for every stored password, checked where the hash is made (the pages check too, to say it in words)


def hash_password(password: str) -> str:
    """The hash of exactly what a person will type: the cleaned password. The floor is checked on that same string, so padding cannot reach it
    (the pages' own check and this one agree because they use one cleaning)."""
    cleaned = clean_password(password)
    if len(cleaned) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"A password needs at least {MIN_PASSWORD_LENGTH} characters, not counting spaces and invisible characters at its ends.")
    return generate_password_hash(cleaned, method="scrypt")


_DUMMY_HASH = generate_password_hash("Dummy-never-matches-1!", method="scrypt")


_GENERATIONS: Dict[str, int] = {}  # Phase AV
_WRITE = re.compile(r"\s*(?:insert\s+(?:or\s+\w+\s+)?into|update(?:\s+or\s+\w+)?|delete\s+from)\s+\"?(\w+)", re.I)
# Tables no kept day is built from: sign-ins and sessions, the event record, group posts, requests and their answers, the
# journal, run status, incidents and site settings. Every other table (and any new one) clears the kept days when written.
QUIET_TABLES = frozenset({"users", "events", "notify_items", "notify_posts", "notify_settings", "change_requests",
                          "swap_requests", "leave_requests", "day_actions", "runs", "incidents", "app_settings",
                          "role_permissions", "leave_balances", "revoked_sessions",
                          "volume_actuals", "volume_forecasts", "volume_settings", "volume_drivers",
                          "hc_moves"})  # Phase BI: no day is built from volumes
_GENERATION_LOCK = threading.Lock()


class Store:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._connection = ContextVar(f"store-{id(self)}", default=None)
        self._gen_key = str(self.path.resolve())  # Phase AV: one count per database file, whichever Store wrote
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.executescript(SCHEMA)
            # Databases created before Phase J have no options column: add it.
            columns = {row["name"] for row in db.execute("pragma table_info(runs)")}
            # Databases from earlier versions lack the later columns: add them.
            # Phase AF: "tz", the zone the schedule's times are in ('' for runs from before: Egypt time)
            for name in ("options", "program", "week_start", "metrics", "engine_outcome", "tz"):
                if name not in columns:
                    db.execute(f"alter table runs add column {name} text not null default ''")
            # Phase Q: roles and program access. People from before keep every program (nobody is locked out
            # by the update); people added from now on get the programs chosen for them.
            people = {row["name"] for row in db.execute("pragma table_info(users)")}
            if "is_supervisor" not in people:
                db.execute("alter table users add column is_supervisor integer not null default 0")
            if "all_programs" not in people:
                db.execute("alter table users add column all_programs integer not null default 0")
                db.execute("update users set all_programs = 1")
            # Phase AG: associates sign in to see their own week; linked to their name on the schedule.
            if "is_associate" not in people:
                db.execute("alter table users add column is_associate integer not null default 0")
            if "roster_name" not in people:
                db.execute("alter table users add column roster_name text not null default ''")
            # Phase AS: how the program counts billable time against the intervals: '' or 'interval' (billable aux stays on
            # the floor, the default), 'sl' (service level) or 'volume' (volume weighted): billable time counts there
            # Phase BJ: a saved forecast keeps its grid and the basis it was made on (databases made by Phase BI have neither)
            have_vf = {row["name"] for row in db.execute("pragma table_info(volume_forecasts)")}
            for name in ("grid", "basis"):
                if name not in have_vf:
                    db.execute(f"alter table volume_forecasts add column {name} text not null default ''")
            have = {row["name"] for row in db.execute("pragma table_info(programs)")}
            if "measure" not in have:
                db.execute("alter table programs add column measure text not null default ''")
            # Phase AU: the program's defaults for its RTA pages as JSON: target, operating day start, shrinkage mapping
            if "rta" not in have:
                db.execute("alter table programs add column rta text not null default ''")
            # Phase AU: the program's rules for associate break change requests, as JSON ('' = the defaults)
            if "requests" not in have:
                db.execute("alter table programs add column requests text not null default ''")
            # Phase AU: whether the person who asked has looked at the answer to a break change or coaching request
            have_cr = {row["name"] for row in db.execute("pragma table_info(change_requests)")}
            if "seen" not in have_cr:
                db.execute("alter table change_requests add column seen integer not null default 0")
                # the answers to requests join the group posts of every LOB that already posts break changes (once;
                # an admin may untick them on Notifications)
                db.execute("update notify_settings set kinds = kinds || ',request' where (',' || kinds || ',') like"
                           " '%,break,%' and (',' || kinds || ',') not like '%,request,%'")
            # Phase AR: a deleted person's account is closed and hidden; the row stays so the history still names them
            # Phase AU: whether the asker has looked at the answer to a leave request or a swap
            for table in ("leave_requests", "swap_requests"):
                if "seen" not in {row["name"] for row in db.execute(f"pragma table_info({table})")}:
                    db.execute(f"alter table {table} add column seen integer not null default 0")
            # Phase AU: when the person last looked at the changes made to their breaks
            if "day_seen_at" not in people:
                db.execute("alter table users add column day_seen_at real not null default 0")
            # Owner, 2026-11-11: when the password was last set. Accounts that exist when this arrives start their PASSWORD_MAX_DAYS then.
            if "pw_changed" not in people:
                db.execute("alter table users add column pw_changed real not null default 0")
                db.execute("update users set pw_changed = ?", (time.time(),))
            # Phase AU: a temporary password is good for TEMP_PASSWORD_DAYS (0 = no end: one the person chose themselves)
            if "temp_until" not in people:
                db.execute("alter table users add column temp_until real not null default 0")
            # Phase AU: "sign out other devices": a session started before this time is no longer good
            if "sessions_from" not in people:
                db.execute("alter table users add column sessions_from real not null default 0")
            if "deleted" not in people:
                db.execute("alter table users add column deleted integer not null default 0")
            # Phase AK: team managers, and the team manager an associate belongs to (none for everyone from before)
            if "is_team_manager" not in people:
                db.execute("alter table users add column is_team_manager integer not null default 0")
            if "team_manager_id" not in people:
                db.execute("alter table users add column team_manager_id integer")
            # Phase AD: a group-post item knows the journal entry it came from (bulk changes wait for Send).
            have = {row["name"] for row in db.execute("pragma table_info(notify_items)")}
            if "action_id" not in have:
                db.execute("alter table notify_items add column action_id integer")
            # Phase AD: a break the RTA cancelled keeps the reason; rows from before were never cancelled.
            have = {row["name"] for row in db.execute("pragma table_info(actual_breaks)")}
            if "cancelled" not in have:
                db.execute("alter table actual_breaks add column cancelled integer not null default 0")
            if "why" not in have:
                db.execute("alter table actual_breaks add column why text not null default ''")
            # Phase AK: each side of a swap is approved by its own team manager (who approved, per side)
            have = {row["name"] for row in db.execute("pragma table_info(swap_requests)")}
            for name in ("tm_a_id", "tm_b_id"):
                if name not in have:
                    db.execute(f"alter table swap_requests add column {name} integer")
            # Phase AO: a swap sent with its rule warnings keeps them for the approvers; a full-week swap says so and
            # keeps each day's cells (scope 'week', detail as JSON); rows from before are one-day swaps with none.
            for name, ddl in (("warnings", "text not null default ''"), ("scope", "text not null default 'day'"),
                              ("detail", "text not null default ''")):
                if name not in have:
                    db.execute(f"alter table swap_requests add column {name} {ddl}")
            # Phase AJ: a cover from outside the roster says its language; covers kept before have none.
            have = {row["name"] for row in db.execute("pragma table_info(outside_cover)")}
            if "language" not in have:
                db.execute("alter table outside_cover add column language text not null default ''")
            # Phase AV: people booked together share a session, so some of them can be moved or removed together later.
            have = {row["name"] for row in db.execute("pragma table_info(activities)")}
            if "session" not in have:
                db.execute("alter table activities add column session text not null default ''")
            # Phase T: an aux says who it is with and why; rows from before keep both empty.
            for table in ("attendance", "activities"):
                have = {row["name"] for row in db.execute(f"pragma table_info({table})")}
                for name in ("with_whom", "why", "with_dept"):  # with_dept: Phase U
                    if name not in have:
                        db.execute(f"alter table {table} add column {name} text not null default ''")
            # Phase AY: how a late login was booked: 'allowance' (taken from the 2 hours, 2 times a month), 'incident' (kept as an incident,
            # not from the allowance); '' for every record from before, which the allowance never counts
            have = {row["name"] for row in db.execute("pragma table_info(attendance)")}
            if "late_kind" not in have:
                db.execute("alter table attendance add column late_kind text not null default ''")

    @property
    def generation(self) -> int:
        """Phase AV: how many committed writes this database file has seen in this process, so a kept copy of a day knows
        when it is out of date (another process's writes are caught by the copy's own expiry)."""
        return _GENERATIONS.get(self._gen_key, 0)

    @contextmanager
    def _db(self):
        current = self._connection.get()
        if current is not None:
            yield current
            return
        db = sqlite3.connect(self.path, timeout=30)
        db.row_factory = sqlite3.Row
        touched = []

        def bump() -> None:
            with _GENERATION_LOCK:
                _GENERATIONS[self._gen_key] = _GENERATIONS.get(self._gen_key, 0) + 1

        def watch(statement: str) -> None:  # a write to a table a kept day may be built from
            found = _WRITE.match(statement)
            if found and found.group(1).lower() not in QUIET_TABLES:
                if not touched:
                    bump()  # at once: a day kept before this write is out of date before it is even committed ...
                touched.append(1)
        db.set_trace_callback(watch)
        try:
            try:
                yield db
            except BaseException:
                db.rollback()
                if touched:
                    bump()
                raise
            else:
                db.commit()
                if touched:
                    bump()  # ... and again the moment it is committed, for a day built in between
        finally:
            db.close()

    @contextmanager
    def transaction(self):
        """All nested Store operations commit together, or all roll back."""
        if self._connection.get() is not None:
            yield
            return
        with self._db() as db:
            db.execute("begin immediate")
            token = self._connection.set(db)
            try:
                yield
            finally:
                self._connection.reset(token)

    # ------------------------------------------------------------------ users
    def add_user(self, username: str, display_name: str, password: str, is_admin: bool = False,
                 must_change: bool = True) -> int:
        username = username.strip().lower()
        if not username or not password:
            raise ValueError("username and password are required")
        with self._db() as db:
            cur = db.execute(
                "insert into users (username, display_name, password_hash, is_admin, must_change, created, temp_until, pw_changed)"
                " values (?, ?, ?, ?, ?, ?, ?, ?)",
                (username, display_name.strip() or username, hash_password(password), int(is_admin),
                 int(must_change), time.time(), time.time() + TEMP_PASSWORD_DAYS * 86400 if must_change else 0, time.time()))
            return int(cur.lastrowid)

    PERSON_FIELDS = ("display_name", "is_admin", "is_supervisor", "all_programs", "is_associate", "roster_name",
                     "is_team_manager", "team_manager_id")

    def update_user(self, user_id: int, **fields: Any) -> None:
        unknown = set(fields) - set(self.PERSON_FIELDS)
        if unknown:
            raise ValueError(f"Not a person's detail: {', '.join(sorted(unknown))}.")
        if fields:
            names = ", ".join(f"{k} = ?" for k in fields)
            with self._db() as db:
                db.execute(f"update users set {names} where id = ?", (*fields.values(), user_id))

    def set_user_programs(self, user_id: int, program_ids: List[int]) -> None:
        with self._db() as db:
            db.execute("delete from user_programs where user_id = ?", (user_id,))
            db.executemany("insert into user_programs (user_id, program_id) values (?, ?)",
                           [(user_id, pid) for pid in sorted(set(program_ids))])

    def user_program_ids(self, user_id: int) -> List[int]:
        with self._db() as db:
            return [r[0] for r in db.execute("select program_id from user_programs where user_id = ?"
                                             " order by program_id", (user_id,))]

    # ------------------------------------------------------------- programs and LOBs (the registry)
    def add_program_row(self, name: str, key: str) -> int:
        with self._db() as db:
            return int(db.execute("insert into programs (name, key, created) values (?, ?, ?)",
                                  (name, key, time.time())).lastrowid)

    def list_programs(self) -> List[Dict[str, Any]]:
        with self._db() as db:
            return [dict(r) for r in db.execute("select * from programs order by name collate nocase")]

    def update_program(self, program_id: int, **fields: Any) -> None:
        unknown = set(fields) - {"name", "start_day", "run_mode", "options", "measure", "requests", "rta"}
        if unknown:
            raise ValueError(f"Not a program detail: {', '.join(sorted(unknown))}.")
        if fields:
            names = ", ".join(f"{k} = ?" for k in fields)
            with self._db() as db:
                db.execute(f"update programs set {names} where id = ?", (*fields.values(), program_id))

    def add_lob_row(self, program_id: int, name: str, key: str) -> int:
        with self._db() as db:
            return int(db.execute("insert into lobs (program_id, name, key, created) values (?, ?, ?, ?)",
                                  (program_id, name, key, time.time())).lastrowid)

    def list_lobs(self) -> List[Dict[str, Any]]:
        with self._db() as db:
            return [dict(r) for r in db.execute("select * from lobs order by name collate nocase")]

    def rename_lob(self, lob_id: int, name: str) -> None:
        with self._db() as db:
            db.execute("update lobs set name = ? where id = ?", (name, lob_id))

    def fold_program(self, program_id: int, into: int) -> None:
        """A program row without LOBs folded into another program: its people get that program."""
        with self._db() as db:
            db.execute("insert or ignore into user_programs (user_id, program_id) select user_id, ?"
                       " from user_programs where program_id = ?", (into, program_id))
            db.execute("delete from user_programs where program_id = ?", (program_id,))
            self._fold_aux(db, program_id, into)
            db.execute("delete from programs where id = ?", (program_id,))

    @staticmethod
    def _fold_aux(db: sqlite3.Connection, program_id: int, into: int) -> None:
        """Its departments and people move into the other program; a department both have is merged."""
        theirs = {r["name"].casefold(): r["id"] for r in db.execute(
            "select id, name from aux_departments where program_id = ?", (into,))}
        for dept in db.execute("select id, name from aux_departments where program_id = ?", (program_id,)).fetchall():
            target = theirs.get(dept["name"].casefold())
            if target is None:
                db.execute("update aux_departments set program_id = ? where id = ?", (into, dept["id"]))
                continue
            have = {r["name"].casefold() for r in db.execute("select name from aux_people where department_id = ?",
                                                             (target,))}
            for person in db.execute("select id, name from aux_people where department_id = ?",
                                     (dept["id"],)).fetchall():
                if person["name"].casefold() in have:
                    db.execute("delete from aux_people where id = ?", (person["id"],))
                else:
                    db.execute("update aux_people set department_id = ? where id = ?", (target, person["id"]))
            db.execute("delete from aux_departments where id = ?", (dept["id"],))

    # ------------------------------------------------------------- a week's breaks being planned (Phase R)
    def set_break_draft(self, schedule_id: int, day: str, rows: Dict[str, List[Optional[int]]], user_id: int) -> None:
        with self._db() as db:
            db.execute("insert into break_drafts (schedule_id, day, rows, user_id, updated) values (?, ?, ?, ?, ?)"
                       " on conflict (schedule_id, day) do update set rows = excluded.rows,"
                       " user_id = excluded.user_id, updated = excluded.updated",
                       (schedule_id, day, json.dumps(rows), user_id, time.time()))

    def get_break_draft(self, schedule_id: int) -> Dict[str, Dict[str, List[Optional[int]]]]:
        with self._db() as db:
            return {r["day"]: json.loads(r["rows"]) for r in db.execute(
                "select day, rows from break_drafts where schedule_id = ? order by day", (schedule_id,))}

    def clear_break_draft(self, schedule_id: int) -> None:
        with self._db() as db:
            db.execute("delete from break_drafts where schedule_id = ?", (schedule_id,))

    # ------------------------------------------------------------- channels changed on the day (Phase V)
    def add_channel_move(self, **fields: Any) -> int:
        fields.setdefault("at", time.time())
        names = ", ".join(fields)
        marks = ", ".join("?" for _ in fields)
        with self._db() as db:
            return int(db.execute(f"insert into channel_moves ({names}) values ({marks})",
                                  tuple(fields.values())).lastrowid)

    def get_channel_move(self, move_id: int) -> Optional[Dict[str, Any]]:
        with self._db() as db:
            row = db.execute("select * from channel_moves where id = ?", (move_id,)).fetchone()
        return dict(row) if row else None

    def delete_channel_move(self, move_id: int) -> None:
        with self._db() as db:
            db.execute("delete from channel_moves where id = ?", (move_id,))

    def list_channel_moves(self, program: str, dates: List[str]) -> List[Dict[str, Any]]:
        marks = ", ".join("?" for _ in dates)
        with self._db() as db:
            return [dict(r) for r in db.execute(
                f"select * from channel_moves where program = ? and shift_date in ({marks}) order by start, id",
                (program, *dates))]

    def channel_moves_between(self, start: str, end: str, program: Optional[str] = None,
                              user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        return self._between("select channel_moves.*, coalesce(users.display_name, '') as by_name from channel_moves"
                             " left join users on users.id = channel_moves.user_id where shift_date between ? and ?",
                             [start, end], program, user_id, "channel_moves", "shift_date, program, associate, start")

    # ------------------------------------------------------------- a week's channels being planned (Phase V)
    def set_channel_draft(self, schedule_id: int, day: str, plan: Dict[str, Any], user_id: int) -> None:
        with self._db() as db:
            db.execute("insert into channel_drafts (schedule_id, day, plan, user_id, updated) values (?, ?, ?, ?, ?)"
                       " on conflict (schedule_id, day) do update set plan = excluded.plan,"
                       " user_id = excluded.user_id, updated = excluded.updated",
                       (schedule_id, day, json.dumps(plan), user_id, time.time()))

    def get_channel_draft(self, schedule_id: int) -> Dict[str, Dict[str, Any]]:
        with self._db() as db:
            return {r["day"]: json.loads(r["plan"]) for r in db.execute(
                "select day, plan from channel_drafts where schedule_id = ? order by day", (schedule_id,))}

    def clear_channel_draft(self, schedule_id: int) -> None:
        with self._db() as db:
            db.execute("delete from channel_drafts where schedule_id = ?", (schedule_id,))

    # ------------------------------------------------------------- who can work which channel (Phase V)
    def list_associate_channels(self, program_id: int) -> List[Dict[str, Any]]:
        with self._db() as db:
            return [dict(r) for r in db.execute("select * from associate_channels where program_id = ? order by name",
                                                (program_id,))]

    def set_associate_channels(self, program_id: int, rows: Dict[str, Optional[str]], user_id: int) -> None:
        """name -> letters, or None to take the person off the list; in one transaction."""
        now = time.time()
        with self._db() as db:
            for name, letters in rows.items():
                if letters is None:
                    db.execute("delete from associate_channels where program_id = ? and name = ?", (program_id, name))
                else:
                    db.execute("insert into associate_channels (program_id, name, channels, user_id, updated) values"
                               " (?, ?, ?, ?, ?) on conflict (program_id, name) do update set name = excluded.name,"
                               " channels = excluded.channels, user_id = excluded.user_id, updated = excluded.updated",
                               (program_id, name, letters, user_id, now))

    # ------------------------------------------------------------- who an aux is with (Phase U)
    def list_aux_departments(self, program_id: int) -> List[Dict[str, Any]]:
        with self._db() as db:
            return [dict(r) for r in db.execute("select * from aux_departments where program_id = ? order by name "
                                                "collate nocase", (program_id,))]

    def list_aux_people(self, program_id: int) -> List[Dict[str, Any]]:
        with self._db() as db:
            return [dict(r) for r in db.execute(
                "select aux_people.*, aux_departments.program_id from aux_people join aux_departments on "
                "aux_departments.id = aux_people.department_id where aux_departments.program_id = ? "
                "order by aux_people.name collate nocase", (program_id,))]

    def add_aux_entries(self, program_id: int, entries: List[Tuple[str, str]]) -> None:
        """(department, name or "") pairs, in one transaction: a department is made when it is new."""
        now = time.time()
        with self._db() as db:
            for dept, name in entries:
                row = db.execute("select id from aux_departments where program_id = ? and name = ?",
                                 (program_id, dept)).fetchone()
                dept_id = row["id"] if row else db.execute(
                    "insert into aux_departments (program_id, name, created) values (?, ?, ?)",
                    (program_id, dept, now)).lastrowid
                if name:
                    db.execute("insert into aux_people (department_id, name, created) values (?, ?, ?)",
                               (dept_id, name, now))

    def get_aux_department(self, department_id: int) -> Optional[Dict[str, Any]]:
        with self._db() as db:
            row = db.execute("select * from aux_departments where id = ?", (department_id,)).fetchone()
        return dict(row) if row else None

    def get_aux_person(self, person_id: int) -> Optional[Dict[str, Any]]:
        with self._db() as db:
            row = db.execute("select aux_people.*, aux_departments.program_id, aux_departments.name as department "
                             "from aux_people join aux_departments on aux_departments.id = aux_people.department_id "
                             "where aux_people.id = ?", (person_id,)).fetchone()
        return dict(row) if row else None

    def delete_aux_person(self, person_id: int) -> None:
        with self._db() as db:
            db.execute("delete from aux_people where id = ?", (person_id,))

    def delete_aux_department(self, department_id: int) -> None:
        with self._db() as db:
            db.execute("delete from aux_people where department_id = ?", (department_id,))
            db.execute("delete from aux_departments where id = ?", (department_id,))

    def delete_program_row(self, program_id: int) -> None:
        """A program row, who was assigned to it and its departments and people (its LOBs are deleted first, by
        the caller)."""
        with self._db() as db:
            db.execute("delete from user_programs where program_id = ?", (program_id,))
            db.execute("delete from aux_people where department_id in (select id from aux_departments where "
                       "program_id = ?)", (program_id,))
            db.execute("delete from aux_departments where program_id = ?", (program_id,))
            db.execute("delete from associate_channels where program_id = ?", (program_id,))
            db.execute("delete from programs where id = ?", (program_id,))

    def delete_lob_row(self, lob_id: int) -> None:
        with self._db() as db:
            db.execute("delete from lobs where id = ?", (lob_id,))

    def key_usage(self, key: str) -> Dict[str, int]:
        """What is stored under a program key: runs, schedule versions and day records per table."""
        with self._db() as db:
            found = {name: db.execute(f"select count(*) from {table} where program = ?", (key,)).fetchone()[0]
                     for name, table in (("runs", "runs"), ("versions", "schedules"), *self.DAY_TABLES)}
        return found

    def latest_weeks(self) -> Dict[str, str]:
        """Each program key's latest schedule start date (from its kept versions)."""
        with self._db() as db:
            return {r[0]: r[1] for r in db.execute("select program, max(week_start) from schedules"
                                                   " where program != '' and week_start != '' group by program")}

    def run_programs(self) -> List[str]:
        """Every program key a run was made under."""
        with self._db() as db:
            return [r[0] for r in db.execute("select distinct program from runs where program != ''"
                                             " order by program")]

    def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        with self._db() as db:
            row = db.execute("select * from users where id = ?", (user_id,)).fetchone()
        return dict(row) if row else None

    def list_users(self) -> List[Dict[str, Any]]:
        """Everyone with an account (a deleted person is not listed; ``get_user`` still finds them for the history)."""
        with self._db() as db:
            return [dict(r) for r in db.execute("select * from users where deleted = 0 order by username")]

    def delete_user(self, user_id: int) -> None:
        """Phase AR: close a person's account. Sign-in, role, programs, roster link and team link go and the username is
        free again; the row and the display name stay, because the history of what they did names them."""
        with self._db() as db:
            db.execute("update users set deleted = 1, active = 0, username = ?, password_hash = ?, must_change = 0,"
                       " is_admin = 0, is_supervisor = 0, is_team_manager = 0, is_associate = 0, all_programs = 0,"
                       " roster_name = '', team_manager_id = null, failed = 0, locked_until = 0 where id = ?",
                       (f"deleted-{user_id}", hash_password(secrets.token_urlsafe(24)), user_id))
            db.execute("delete from user_programs where user_id = ?", (user_id,))
            db.execute("update users set team_manager_id = null where team_manager_id = ?", (user_id,))
        self.cancel_open_requests(user_id)

    def end_other_sessions(self, user_id: int, at: float) -> None:
        with self._db() as db:
            db.execute("update users set sessions_from = ? where id = ?", (at, user_id))

    def get_user_by_name(self, username: str) -> Optional[Dict[str, Any]]:
        with self._db() as db:
            row = db.execute("select * from users where username = ?", ((username or "").strip().lower(),)).fetchone()
        return dict(row) if row else None

    def authenticate(self, username: str, password: str) -> Tuple[Optional[Dict[str, Any]], str]:
        """(user, "ok") or (None, "bad" | "locked" | "disabled")."""
        username = (username or "").strip().lower()
        now = time.time()
        with self._db() as db:
            row = db.execute("select * from users where username = ?", (username,)).fetchone()
            typed = password or ""  # as typed first (a password set before Phase AU may carry a space), then cleaned
            cleaned = clean_password(typed)
            # Audit 2026-11-11: every answer costs the same two hashes (the typed form and the cleaned form, against the dummy hash for an unknown or
            # locked name), so the time does not say which usernames exist or which are locked, with or without padding on the password.
            if row is None:
                check_password_hash(_DUMMY_HASH, typed)
                check_password_hash(_DUMMY_HASH, cleaned)
                return None, "bad"
            if row["locked_until"] > now:
                check_password_hash(_DUMMY_HASH, typed)
                check_password_hash(_DUMMY_HASH, cleaned)
                return None, "locked"
            right_typed = check_password_hash(row["password_hash"], typed)
            right_cleaned = check_password_hash(row["password_hash"], cleaned)
            if not (right_typed or right_cleaned):
                # One atomic update, so guesses made at the same moment each count (the count was read before the slow hash and written after it).
                # An account another guess has just locked keeps that lock.
                db.execute("update users set"
                           " failed = case when locked_until > ? then failed when failed + 1 >= ? then 0 else failed + 1 end,"
                           " locked_until = case when locked_until > ? then locked_until when failed + 1 >= ? then ? else locked_until end"
                           " where id = ?", (now, LOCK_AFTER_FAILURES, now, LOCK_AFTER_FAILURES, now + LOCK_SECONDS, row["id"]))
                after = db.execute("select locked_until from users where id = ?", (row["id"],)).fetchone()
                return None, "locked" if after["locked_until"] > now else "bad"
            if not row["active"]:
                return None, "disabled"  # said only to someone who knows the password (BF: it named closed accounts to anyone)
            if row["must_change"] and row["temp_until"] and row["temp_until"] < now:
                return None, "expired"  # the right temporary password, too late: not a wrong try
            # A guess that was already past the lock check when the account got locked does not sign in, even with the right password.
            cleared = db.execute("update users set failed = 0, locked_until = 0 where id = ? and locked_until <= ?", (row["id"], now))
            if cleared.rowcount == 0:
                return None, "locked"
            return dict(row), "ok"

    @staticmethod
    def password_days_left(user: Dict[str, Any], now: Optional[float] = None) -> Optional[int]:
        """Whole days (rounded up) until the password must be changed: 0 when it is already due; None when the age is not known."""
        since = user.get("pw_changed") or 0
        if not since:
            return None
        left = since + PASSWORD_MAX_DAYS * 86400 - (now if now is not None else time.time())
        return 0 if left <= 0 else int(-(-left // 86400))

    @classmethod
    def password_expired(cls, user: Dict[str, Any], now: Optional[float] = None) -> bool:
        return cls.password_days_left(user, now) == 0

    def unlock_user(self, user_id: int) -> bool:
        """Lift the lock after too many wrong passwords, and start the count of wrong tries again. False when the account was not locked.
        The password is not touched."""
        with self._db() as db:
            row = db.execute("select locked_until from users where id = ?", (user_id,)).fetchone()
            if row is None or row["locked_until"] <= time.time():
                return False
            db.execute("update users set failed = 0, locked_until = 0 where id = ?", (user_id,))
            return True

    def check_password(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        return self.authenticate(username, password)[0]

    def set_password(self, user_id: int, password: str, must_change: bool = False) -> None:
        with self._db() as db:
            db.execute("update users set password_hash = ?, must_change = ?, failed = 0, locked_until = 0, temp_until = ?, pw_changed = ?"
                       " where id = ?", (hash_password(password), int(must_change),
                                         time.time() + TEMP_PASSWORD_DAYS * 86400 if must_change else 0, time.time(), user_id))

    def set_active(self, user_id: int, active: bool) -> None:
        with self._db() as db:
            db.execute("update users set active = ? where id = ?", (int(active), user_id))
        if not active:
            self.cancel_open_requests(user_id)

    def cancel_open_requests(self, user_id: int) -> None:
        """Phase AU: a person switched off or deleted has nothing left waiting for the RTA or their team manager: their
        open break, coaching, leave and swap requests are cancelled. An answer already given stays; switching them on
        again does not revive anything."""
        now = time.time()
        said = "Cancelled: the account was switched off or closed."
        with self._db() as db:
            db.execute("update change_requests set status = 'cancelled', decided_at = ?, outcome = ?"
                       " where requester_id = ? and status = 'waiting'", (now, said, user_id))
            db.execute("update leave_requests set status = 'cancelled', outcome = ?"
                       " where user_id = ? and status in ('waiting_tm', 'waiting_rta')", (said, user_id))
            db.execute("update swap_requests set status = 'cancelled', outcome = ?"
                       " where asker_user = ? and status in ('waiting_other', 'waiting_tm')", (said, user_id))

    # ------------------------------------------------------------------- runs
    def add_run(self, run_id: str, user_id: int, workbook: str, mode: str, status: str, message: str = "",
                options: str = "", program: str = "", week_start: str = "") -> None:
        with self._db() as db:
            db.execute("insert into runs (id, user_id, workbook, mode, status, message, created, options,"
                       " program, week_start) values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (run_id, user_id, workbook, mode, status, message, time.time(), options, program, week_start))

    # ------------------------------------------------------------- schedule versions
    def add_schedule(self, **fields: Any) -> int:
        fields.setdefault("created", time.time())
        fields.setdefault("updated", fields["created"])
        names = ", ".join(fields)
        marks = ", ".join("?" for _ in fields)
        with self._db() as db:
            return int(db.execute(f"insert into schedules ({names}) values ({marks})", tuple(fields.values())).lastrowid)

    def get_schedule(self, schedule_id: int) -> Optional[Dict[str, Any]]:
        with self._db() as db:
            row = db.execute("select schedules.*, users.display_name as by_name from schedules left join users"
                             " on users.id = schedules.user_id where schedules.id = ?", (schedule_id,)).fetchone()
        return dict(row) if row else None

    def set_interval_target(self, program: str, week_start: str, target: int, user_id: Optional[int]) -> None:
        """The interval target (a whole percent) for a program and week (Phase W)."""
        with self._db() as db:
            db.execute("insert or replace into interval_targets (program, week_start, target, user_id, at)"
                       " values (?, ?, ?, ?, ?)", (program, week_start, int(target), user_id, time.time()))

    def set_shrinkage_map(self, program: str, mapping: Dict[str, List[str]], user_id: Optional[int]) -> None:
        """What counts as shrinkage in and out of office for a program (Phase AF, E1)."""
        with self._db() as db:
            db.execute("insert or replace into shrinkage_maps (program, mapping, user_id, at) values (?, ?, ?, ?)",
                       (program, json.dumps(mapping, sort_keys=True), user_id, time.time()))

    # ------------------------------------------------------------------ volumes (Phase BI)
    def replace_volume_rows(self, program: str, channel: str, rows: List[tuple], user_id: Optional[int]) -> Dict[str, int]:
        """Actual volume rows ``(day, minute of the day, offered, aht or None)`` for a program and channel. Every day that appears replaces that
        day as a whole; all of it in one transaction, so a bad row changes nothing."""
        days = sorted({r[0] for r in rows})
        with self._db() as db:
            replaced = 0
            for day in days:
                replaced += 1 if db.execute("select 1 from volume_actuals where program = ? and channel = ? and day = ? limit 1",
                                            (program, channel, day)).fetchone() else 0
                db.execute("delete from volume_actuals where program = ? and channel = ? and day = ?", (program, channel, day))
            for day, minute, offered, aht in rows:
                db.execute("insert into volume_actuals (program, channel, day, minute, offered, aht) values (?, ?, ?, ?, ?, ?)",
                           (program, channel, str(day), int(minute), float(offered), None if aht is None else float(aht)))
        return {"rows": len(rows), "days": len(days), "replaced_days": replaced}

    def upsert_volume_cells(self, program: str, channel: str, rows: List[tuple], user_id: Optional[int]) -> Dict[str, int]:
        """Like ``replace_volume_rows``, but each ``(day, minute, offered, aht)`` replaces only its own interval: the rest of its day stays. For rows that were moved
        from another time zone, whose first and last days hold only part of a day. ``replaced_days`` counts the days that already had any of the cells."""
        days = sorted({r[0] for r in rows})
        with self._db() as db:
            replaced = set()
            for day, minute, offered, aht in rows:
                if db.execute("select 1 from volume_actuals where program = ? and channel = ? and day = ? and minute = ?",
                              (program, channel, str(day), int(minute))).fetchone():
                    replaced.add(day)
                db.execute("delete from volume_actuals where program = ? and channel = ? and day = ? and minute = ?", (program, channel, str(day), int(minute)))
                db.execute("insert into volume_actuals (program, channel, day, minute, offered, aht) values (?, ?, ?, ?, ?, ?)",
                           (program, channel, str(day), int(minute), float(offered), None if aht is None else float(aht)))
        return {"rows": len(rows), "days": len(days), "replaced_days": len(replaced)}

    def volume_rows(self, program: str, channel: str, first: str, last: str) -> List[Dict[str, Any]]:
        with self._db() as db:
            return [dict(r) for r in db.execute(
                "select day, minute, offered, aht from volume_actuals where program = ? and channel = ? and day between ? and ?"
                " order by day, minute", (program, channel, first, last))]

    def volume_days(self, program: str, channel: str) -> List[str]:
        with self._db() as db:
            return [r[0] for r in db.execute("select distinct day from volume_actuals where program = ? and channel = ? order by day",
                                             (program, channel))]

    def delete_volume_days(self, program: str, channel: str, first: str, last: str) -> int:
        with self._db() as db:
            return db.execute("delete from volume_actuals where program = ? and channel = ? and day between ? and ?",
                              (program, channel, first, last)).rowcount

    def purge_volumes_before(self, day: str) -> int:
        with self._db() as db:
            return db.execute("delete from volume_actuals where day < ?", (day,)).rowcount

    def volume_settings(self, program: str) -> Optional[Dict[str, Any]]:
        with self._db() as db:
            row = db.execute("select settings from volume_settings where program = ?", (program,)).fetchone()
        try:
            return json.loads(row[0]) if row else None
        except ValueError:
            return None

    def set_volume_settings(self, program: str, settings: Dict[str, Any], user_id: Optional[int]) -> None:
        with self._db() as db:
            db.execute("insert or replace into volume_settings (program, settings, user_id, at) values (?, ?, ?, ?)",
                       (program, json.dumps(settings, sort_keys=True), user_id, time.time()))

    def volume_drivers(self, program: str) -> Optional[Dict[str, Any]]:
        with self._db() as db:
            row = db.execute("select drivers from volume_drivers where program = ?", (program,)).fetchone()
        try:
            return json.loads(row[0]) if row else None
        except ValueError:
            return None

    def set_volume_drivers(self, program: str, drivers: Dict[str, Any], user_id: Optional[int]) -> None:
        with self._db() as db:
            db.execute("insert or replace into volume_drivers (program, drivers, user_id, at) values (?, ?, ?, ?)",
                       (program, json.dumps(drivers, sort_keys=True), user_id, time.time()))

    def set_volume_forecast(self, program: str, channel: str, week_start: str, total: int, days: Dict[str, int], user_id: Optional[int],
                            grid: Optional[List[List[int]]] = None, basis: Optional[Dict[str, Any]] = None) -> None:
        with self._db() as db:
            db.execute("insert or replace into volume_forecasts (program, channel, week_start, total, days, grid, basis, user_id, at)"
                       " values (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                       (program, channel, week_start, int(total), json.dumps(days, sort_keys=True), json.dumps(grid) if grid else "",
                        json.dumps(basis, sort_keys=True) if basis else "", user_id, time.time()))

    def _forecast_row(self, row: Any) -> Dict[str, Any]:
        found = dict(row)
        for name, empty in (("days", {}), ("grid", None), ("basis", {})):
            try:
                found[name] = json.loads(found[name]) if found.get(name) else empty
            except ValueError:
                found[name] = empty
        return found

    def volume_forecast(self, program: str, channel: str, week_start: str) -> Optional[Dict[str, Any]]:
        with self._db() as db:
            row = db.execute("select * from volume_forecasts where program = ? and channel = ? and week_start = ?",
                             (program, channel, week_start)).fetchone()
        return self._forecast_row(row) if row else None

    def volume_forecasts(self, program: str, week_start: str) -> List[Dict[str, Any]]:
        with self._db() as db:
            return [self._forecast_row(r) for r in db.execute(
                "select * from volume_forecasts where program = ? and week_start = ? order by channel", (program, week_start))]

    def delete_volume_forecast(self, program: str, channel: str, week_start: str) -> None:
        with self._db() as db:
            db.execute("delete from volume_forecasts where program = ? and channel = ? and week_start = ?",
                       (program, channel, week_start))

    def set_day_start(self, program: str, start: int, user_id: Optional[int]) -> None:
        """When a program's operating day starts, in minutes of its schedule's time (Phase AF, A4)."""
        with self._db() as db:
            db.execute("insert or replace into operating_days (program, start, user_id, at) values (?, ?, ?, ?)",
                       (program, int(start), user_id, time.time()))

    def _day_start_own(self, program: str) -> Optional[int]:
        with self._db() as db:
            row = db.execute("select start from operating_days where program = ?", (program,)).fetchone()
        return int(row["start"]) if row else None

    def get_day_start(self, program: str) -> Optional[int]:
        """The LOB's own operating day start, else its program's default (Phase AU), else None (the calendar day)."""
        own = self._day_start_own(program)
        return own if own is not None else self.rta_default(program, "day_start")

    def clear_day_start(self, program: str) -> None:
        with self._db() as db:
            db.execute("delete from operating_days where program = ?", (program,))

    def clear_shrinkage_map(self, program: str) -> None:
        with self._db() as db:
            db.execute("delete from shrinkage_maps where program = ?", (program,))

    def rta_default(self, unit: str, field: str) -> Any:
        """Phase AU: a program's default (``target``, ``day_start`` or ``shrinkage``) for the program or LOB ``unit``;
        None when it has none."""
        with self._db() as db:
            row = db.execute("select programs.rta from lobs join programs on programs.id = lobs.program_id"
                             " where lobs.key = ?", (unit,)).fetchone() or db.execute(
                "select rta from programs where key = ?", (unit,)).fetchone()
        try:
            return json.loads((row["rta"] if row else "") or "{}").get(field)
        except ValueError:
            return None

    # ------------------------------------------------------------------ leave (Phase AG)
    # ------------------------------------------------------------- break changes and coaching requests (Phase AS)
    def add_change_request(self, **fields: Any) -> int:
        fields.setdefault("asked", time.time())
        with self._db() as db:
            cur = db.execute(f"insert into change_requests ({', '.join(fields)}) values ({', '.join('?' for _ in fields)})",
                             tuple(fields.values()))
            return int(cur.lastrowid)

    def get_change_request(self, request_id: int) -> Optional[Dict[str, Any]]:
        with self._db() as db:
            row = db.execute("select * from change_requests where id = ?", (request_id,)).fetchone()
        return dict(row) if row else None

    def list_change_requests(self, program: Optional[str] = None, statuses: Optional[List[str]] = None,
                     requester_id: Optional[int] = None, kind: Optional[str] = None) -> List[Dict[str, Any]]:
        where, args = [], []
        for column, value in (("program", program), ("requester_id", requester_id), ("kind", kind)):
            if value is not None:
                where.append(f"{column} = ?")
                args.append(value)
        if statuses:
            where.append(f"status in ({', '.join('?' for _ in statuses)})")
            args += statuses
        with self._db() as db:
            return [dict(r) for r in db.execute("select * from change_requests"
                                                + (" where " + " and ".join(where) if where else "")
                                                + " order by asked, id", args)]

    def unseen_answers(self, user_id: int) -> List[Dict[str, Any]]:
        """Phase AU: requests this person asked that someone else has answered and they have not looked at yet."""
        with self._db() as db:
            return [dict(r) for r in db.execute(
                "select * from change_requests where requester_id = ? and seen = 0"
                " and ((decided_by is not null and decided_by != requester_id and status in"
                " ('approved', 'rejected', 'refused')) or status = 'expired') order by decided_at", (user_id,))]

    def break_changes_for(self, program: str, name: str, user_id: int, since: float) -> List[Dict[str, Any]]:
        """Phase AU: moves, cancellations and returns to plan of ``name``'s breaks that someone else made after ``since``
        (not the ones made for their own request, which they hear about as an answer)."""
        with self._db() as db:
            return [dict(r) for r in db.execute(
                "select * from day_log where program = ? and associate = ? and at > ? and user_id != ?"
                " and (what like 'Break%' or what like 'Lunch%') and what not like '%(asked by%' order by at",
                (program, name, since, user_id))]

    def mark_day_seen(self, user_id: int, at: float) -> None:
        with self._db() as db:
            db.execute("update users set day_seen_at = ? where id = ?", (at, user_id))

    def unseen_leave_swap(self, user_id: int) -> Dict[str, List[Dict[str, Any]]]:
        """Phase AU: final answers to this person's leave requests and swaps that they have not looked at yet."""
        with self._db() as db:
            leave = [dict(r) for r in db.execute(
                "select * from leave_requests where user_id = ? and seen = 0 and status in ('approved', 'refused')"
                " order by asked", (user_id,))]
            swaps = [dict(r) for r in db.execute(
                "select * from swap_requests where asker_user = ? and seen = 0 and status in ('approved', 'refused',"
                " 'declined') order by asked", (user_id,))]
        return {"leave": leave, "swaps": swaps}

    def mark_leave_swap_seen(self, leave_ids: List[int], swap_ids: List[int]) -> None:
        with self._db() as db:
            for table, ids in (("leave_requests", leave_ids), ("swap_requests", swap_ids)):
                if ids:
                    db.execute(f"update {table} set seen = 1 where id in ({', '.join('?' for _ in ids)})", ids)

    def mark_answers_seen(self, ids: List[int]) -> None:
        if ids:
            with self._db() as db:
                db.execute(f"update change_requests set seen = 1 where id in ({', '.join('?' for _ in ids)})", ids)

    def update_change_request(self, request_id: int, **fields: Any) -> None:
        if fields:
            with self._db() as db:
                db.execute(f"update change_requests set {', '.join(f'{k} = ?' for k in fields)} where id = ?",
                           (*fields.values(), request_id))

    def add_leave(self, **fields: Any) -> int:
        fields.setdefault("asked", time.time())
        names = ", ".join(fields)
        with self._db() as db:
            cur = db.execute(f"insert into leave_requests ({names}) values ({', '.join('?' for _ in fields)})",
                             tuple(fields.values()))
            return int(cur.lastrowid)

    def get_leave(self, request_id: int) -> Optional[Dict[str, Any]]:
        with self._db() as db:
            row = db.execute("select * from leave_requests where id = ?", (request_id,)).fetchone()
        return dict(row) if row else None

    def list_leave(self, program: Optional[str] = None, associate: Optional[str] = None,
                   statuses: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        where, args = [], []
        for column, value in (("program", program), ("associate", associate)):
            if value is not None:
                where.append(f"{column} = ?")
                args.append(value)
        if statuses:
            where.append(f"status in ({', '.join('?' for _ in statuses)})")
            args += statuses
        with self._db() as db:
            return [dict(r) for r in db.execute(
                "select * from leave_requests" + (" where " + " and ".join(where) if where else "")
                + " order by first_day, id", args)]

    def leave_between(self, start: str, end: str, program: Any = None) -> List[Dict[str, Any]]:
        """Phase AO (Exports): leave requests touching ``start`` to ``end`` (ISO dates), with who decided."""
        extra, more = self._program_filter("leave_requests.program", program)
        with self._db() as db:
            return [dict(r) for r in db.execute(
                "select leave_requests.*, coalesce(tm.display_name, '') as tm_name,"
                " coalesce(rta.display_name, '') as rta_name from leave_requests"
                " left join users tm on tm.id = leave_requests.tm_id left join users rta on rta.id = leave_requests.rta_id"
                " where first_day <= ? and last_day >= ?" + extra + " order by first_day, program, associate, id",
                [end, start] + more)]

    LEAVE_FIELDS = ("status", "tm_id", "tm_at", "rta_id", "rta_at", "reason", "outcome")

    def move_leave(self, request_id: int, was: str, **fields: Any) -> bool:
        """Change a request only while its status is still ``was`` (two people deciding at once: one wins)."""
        if set(fields) - set(self.LEAVE_FIELDS):
            raise ValueError("Not a leave request's detail.")
        names = ", ".join(f"{k} = ?" for k in fields)
        with self._db() as db:
            return db.execute(f"update leave_requests set {names} where id = ? and status = ?",
                              (*fields.values(), request_id, was)).rowcount == 1

    def add_swap(self, **fields: Any) -> int:
        fields.setdefault("asked", time.time())
        with self._db() as db:
            cur = db.execute(f"insert into swap_requests ({', '.join(fields)}) values ({', '.join('?' for _ in fields)})",
                             tuple(fields.values()))
            return int(cur.lastrowid)

    def get_swap(self, swap_id: int) -> Optional[Dict[str, Any]]:
        with self._db() as db:
            row = db.execute("select * from swap_requests where id = ?", (swap_id,)).fetchone()
        return dict(row) if row else None

    def list_swaps(self, program: Optional[str] = None, statuses: Optional[List[str]] = None,
                   day: Optional[str] = None) -> List[Dict[str, Any]]:
        where, args = [], []
        for column, value in (("program", program), ("day", day)):
            if value is not None:
                where.append(f"{column} = ?")
                args.append(value)
        if statuses:
            where.append(f"status in ({', '.join('?' for _ in statuses)})")
            args += statuses
        with self._db() as db:
            return [dict(r) for r in db.execute(
                "select * from swap_requests" + (" where " + " and ".join(where) if where else "") + " order by day, id",
                args)]

    SWAP_FIELDS = ("status", "answered_at", "decided_by", "decided_at", "reason", "outcome", "tm_a_id", "tm_b_id")

    def move_swap(self, swap_id: int, was: str, **fields: Any) -> bool:
        """Change a swap only while its status is still ``was``."""
        if set(fields) - set(self.SWAP_FIELDS):
            raise ValueError("Not a swap's detail.")
        names = ", ".join(f"{k} = ?" for k in fields)
        with self._db() as db:
            return db.execute(f"update swap_requests set {names} where id = ? and status = ?",
                              (*fields.values(), swap_id, was)).rowcount == 1

    def set_leave_balance(self, program: str, associate: str, year: int, days: float, user_id: Optional[int]) -> None:
        with self._db() as db:
            db.execute("insert or replace into leave_balances (program, associate, year, days, user_id, at)"
                       " values (?, ?, ?, ?, ?, ?)", (program, associate, year, days, user_id, time.time()))

    def get_leave_balance(self, program: str, associate: str, year: int) -> Optional[float]:
        with self._db() as db:
            row = db.execute("select days from leave_balances where program = ? and associate = ? and year = ?",
                             (program, associate, year)).fetchone()
        return row[0] if row else None

    def get_shrinkage_map(self, program: str) -> Optional[Dict[str, Any]]:
        """The LOB's own mapping, else its program's default (Phase AU), else None (the standard)."""
        with self._db() as db:
            row = db.execute("select * from shrinkage_maps where program = ?", (program,)).fetchone()
        if row:
            return dict(row)
        inherited = self.rta_default(program, "shrinkage")
        return {"program": program, "mapping": json.dumps(inherited, sort_keys=True), "user_id": None, "at": 0} \
            if inherited else None

    def get_interval_target(self, program: str, week_start: str) -> Optional[Dict[str, Any]]:
        with self._db() as db:
            row = db.execute("select interval_targets.*, users.display_name as by_name from interval_targets"
                             " left join users on users.id = interval_targets.user_id"
                             " where program = ? and week_start = ?", (program, week_start)).fetchone()
        return dict(row) if row else None

    def in_use_runs(self) -> Dict[Tuple[str, str], str]:
        """(program, week start) -> the run whose version is in use that week (Phase W)."""
        with self._db() as db:
            return {(r[0], r[1]): r[2] for r in db.execute(
                "select program, week_start, run_id from schedules where in_use = 1 and program != ''"
                " and week_start != ''")}

    def schedule_weeks(self) -> List[Tuple[str, str]]:
        """Every (program, week start) that has a kept schedule (Phase W: the Week page lists uploaded ones too)."""
        with self._db() as db:
            return [(r[0], r[1]) for r in db.execute(
                "select distinct program, week_start from schedules where program != '' and week_start != ''")]

    def list_schedules(self, run_id: Optional[str] = None, program: Optional[str] = None,
                       week_start: Optional[str] = None, covering: Optional[str] = None) -> List[Dict[str, Any]]:
        """Versions by run, program and start date; ``covering`` (a YYYY-MM-DD date) keeps those whose
        seven days hold that date."""
        where, args = [], []
        for column, value in (("run_id", run_id), ("program", program), ("week_start", week_start)):
            if value is not None:
                where.append(f"schedules.{column} = ?")
                args.append(value)
        if covering is not None:
            first = (date.fromisoformat(covering) - timedelta(days=6)).isoformat()
            where.append("schedules.week_start between ? and ?")
            args += [first, covering]
        sql = ("select schedules.*, users.display_name as by_name from schedules left join users"
               " on users.id = schedules.user_id" + (" where " + " and ".join(where) if where else "")
               + " order by schedules.number")
        with self._db() as db:
            return [dict(r) for r in db.execute(sql, args)]

    def update_schedule(self, schedule_id: int, **fields: Any) -> None:
        if not fields:
            return
        names = ", ".join(f"{k} = ?" for k in fields)
        with self._db() as db:
            db.execute(f"update schedules set {names} where id = ?", (*fields.values(), schedule_id))

    def delete_run(self, run_id: str) -> int:
        """A run and what belongs only to it (Phase AA): its schedule versions, their changes and their drafts.
        Events and every record of the days (attendance, moved breaks, activities, channel moves, day log, interval
        targets) stay. Returns how many versions were deleted."""
        with self._db() as db:
            ids = [(r[0],) for r in db.execute("select id from schedules where run_id = ?", (run_id,))]
            for table in ("schedule_changes", "break_drafts", "channel_drafts"):
                db.executemany(f"delete from {table} where schedule_id = ?", ids)
            db.execute("delete from schedules where run_id = ?", (run_id,))
            db.execute("delete from runs where id = ?", (run_id,))
        return len(ids)

    def delete_schedule(self, schedule_id: int) -> None:
        with self._db() as db:
            db.execute("delete from schedule_changes where schedule_id = ?", (schedule_id,))
            db.execute("delete from schedules where id = ?", (schedule_id,))

    def add_change(self, **fields: Any) -> int:
        fields.setdefault("at", time.time())
        names = ", ".join(fields)
        marks = ", ".join("?" for _ in fields)
        with self._db() as db:
            return int(db.execute(f"insert into schedule_changes ({names}) values ({marks})",
                                  tuple(fields.values())).lastrowid)

    def list_changes(self, schedule_id: int) -> List[Dict[str, Any]]:
        with self._db() as db:
            return [dict(r) for r in db.execute(
                "select schedule_changes.*, users.display_name as by_name from schedule_changes join users"
                " on users.id = schedule_changes.user_id where schedule_id = ? order by schedule_changes.id",
                (schedule_id,))]

    # ------------------------------------------------------------- the day (attendance, actual breaks)
    def set_attendance(self, **fields: Any) -> None:
        fields.setdefault("at", time.time())
        names = ", ".join(fields)
        marks = ", ".join("?" for _ in fields)
        with self._db() as db:
            db.execute(f"insert or replace into attendance ({names}) values ({marks})", tuple(fields.values()))

    def list_attendance(self, program: str, dates: List[str]) -> List[Dict[str, Any]]:
        marks = ", ".join("?" for _ in dates)
        with self._db() as db:
            return [dict(r) for r in db.execute(
                f"select * from attendance where program = ? and shift_date in ({marks})", (program, *dates))]

    def set_actual_break(self, **fields: Any) -> None:
        fields.setdefault("at", time.time())
        names = ", ".join(fields)
        marks = ", ".join("?" for _ in fields)
        with self._db() as db:
            db.execute(f"insert or replace into actual_breaks ({names}) values ({marks})", tuple(fields.values()))

    def clear_actual_break(self, program: str, shift_date: str, associate: str, idx: int) -> None:
        with self._db() as db:
            db.execute("delete from actual_breaks where program = ? and shift_date = ? and associate = ? and idx = ?",
                       (program, shift_date, associate, idx))

    def list_actual_breaks(self, program: str, dates: List[str]) -> List[Dict[str, Any]]:
        marks = ", ".join("?" for _ in dates)
        with self._db() as db:
            return [dict(r) for r in db.execute(
                f"select * from actual_breaks where program = ? and shift_date in ({marks})", (program, *dates))]

    def add_activity(self, **fields: Any) -> int:
        fields.setdefault("at", time.time())
        names = ", ".join(fields)
        marks = ", ".join("?" for _ in fields)
        with self._db() as db:
            return int(db.execute(f"insert into activities ({names}) values ({marks})", tuple(fields.values())).lastrowid)

    def get_activity(self, activity_id: int) -> Optional[Dict[str, Any]]:
        with self._db() as db:
            row = db.execute("select * from activities where id = ?", (activity_id,)).fetchone()
        return dict(row) if row else None

    def update_activity(self, activity_id: int, **fields: Any) -> None:
        sets = ", ".join(f"{name} = ?" for name in fields)
        with self._db() as db:
            db.execute(f"update activities set {sets} where id = ?", (*fields.values(), activity_id))

    def delete_late_incidents(self, program: str, shift_date: str, associate: str) -> None:
        """Phase AY: a late login kept as an incident goes when that shift's status is booked again."""
        with self._db() as db:
            db.execute("delete from incidents where program = ? and shift_date = ? and associate = ? and kind = 'late_login'",
                       (program, shift_date, associate))

    def vto_activities(self) -> List[Dict[str, Any]]:
        """Phase AY: every VTO still recorded, any program and date (they are converted to Early leaves at start-up)."""
        with self._db() as db:
            return [dict(r) for r in db.execute("select * from activities where kind = 'VTO' order by program, shift_date, id")]

    def delete_activity(self, activity_id: int) -> None:
        with self._db() as db:
            db.execute("delete from activities where id = ?", (activity_id,))

    def list_activities(self, program: str, dates: List[str]) -> List[Dict[str, Any]]:
        marks = ", ".join("?" for _ in dates)
        with self._db() as db:
            return [dict(r) for r in db.execute(
                f"select * from activities where program = ? and shift_date in ({marks}) order by start, id",
                (program, *dates))]

    def activities_between(self, start: str, end: str, program: Optional[str] = None,
                           user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        return self._between("select activities.*, coalesce(users.display_name, '') as by_name from activities"
                             " left join users on users.id = activities.user_id where shift_date between ? and ?",
                             [start, end], program, user_id, "activities", "shift_date, program, associate, start")

    # ------------------------------------------------------------- what each role may do (Phase AK)
    def role_permissions(self) -> Dict[Tuple[str, str], bool]:
        with self._db() as db:
            return {(r["role"], r["key"]): bool(r["allowed"]) for r in db.execute("select * from role_permissions")}

    def set_role_permissions(self, rows: Dict[Tuple[str, str], bool]) -> None:
        """Replace every kept setting with ``rows`` in one transaction."""
        with self._db() as db:
            db.execute("delete from role_permissions")
            db.executemany("insert into role_permissions (role, key, allowed) values (?, ?, ?)",
                           [(role, key, int(value)) for (role, key), value in rows.items()])

    # ------------------------------------------------------------- cover from outside the roster (Phase AJ)
    def add_cover(self, **fields: Any) -> int:
        fields.setdefault("at", time.time())
        names = ", ".join(fields)
        marks = ", ".join("?" for _ in fields)
        with self._db() as db:
            return int(db.execute(f"insert into outside_cover ({names}) values ({marks})",
                                  tuple(fields.values())).lastrowid)

    def get_cover(self, cover_id: int) -> Optional[Dict[str, Any]]:
        with self._db() as db:
            row = db.execute("select * from outside_cover where id = ?", (cover_id,)).fetchone()
        return dict(row) if row else None

    def delete_cover(self, cover_id: int) -> None:
        with self._db() as db:
            db.execute("delete from outside_cover where id = ?", (cover_id,))

    def list_cover(self, program: str, dates: List[str]) -> List[Dict[str, Any]]:
        marks = ", ".join("?" for _ in dates)
        with self._db() as db:
            return [dict(r) for r in db.execute(
                f"select * from outside_cover where program = ? and shift_date in ({marks}) order by start, id",
                (program, *dates))]

    def cover_between(self, start: str, end: str, program: Optional[str] = None,
                      user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        return self._between("select outside_cover.*, coalesce(users.display_name, '') as by_name from outside_cover"
                             " left join users on users.id = outside_cover.user_id where shift_date between ? and ?",
                             [start, end], program, user_id, "outside_cover", "shift_date, program, start, associate")

    def add_day_log(self, **fields: Any) -> int:
        fields.setdefault("at", time.time())
        names = ", ".join(fields)
        marks = ", ".join("?" for _ in fields)
        with self._db() as db:
            return int(db.execute(f"insert into day_log ({names}) values ({marks})", tuple(fields.values())).lastrowid)

    @property
    def in_transaction(self) -> bool:
        """Phase AV: inside a ``transaction()``: its writes are visible to this thread before they are committed, so a kept
        day (built from what is committed) would be out of date for it."""
        return self._connection.get() is not None

    def invalidate_days(self) -> None:
        """Phase AV: something a day is built from changed outside the database (a workbook file added, replaced or
        deleted): every kept copy of a day is out of date."""
        with _GENERATION_LOCK:
            _GENERATIONS[self._gen_key] = _GENERATIONS.get(self._gen_key, 0) + 1

    SESSION_KEEP_SECONDS = 30 * 86400  # an ended session is remembered this long (a session lasts one idle hour)

    def revoke_session(self, user_id: int, at: float, now: Optional[float] = None) -> None:
        """Phase AV: the session that began at ``at`` was signed out; its cookie works no more."""
        now = time.time() if now is None else now
        with self._db() as db:
            db.execute("delete from revoked_sessions where revoked < ?", (now - self.SESSION_KEEP_SECONDS,))
            db.execute("insert or replace into revoked_sessions (user_id, at, revoked) values (?, ?, ?)", (user_id, at, now))

    def session_revoked(self, user_id: int, at: float) -> bool:
        with self._db() as db:
            return db.execute("select 1 from revoked_sessions where user_id = ? and at = ?", (user_id, at)).fetchone() is not None

    def set_hc_move(self, **fields: Any) -> None:
        """Phase CC: the reason a person joined or left a program's roster in a week (one per person, week and kind)."""
        fields.setdefault("at", time.time())
        names = ", ".join(fields)
        marks = ", ".join("?" for _ in fields)
        with self._db() as db:
            db.execute(f"insert or replace into hc_moves ({names}) values ({marks})", tuple(fields.values()))

    def list_hc_moves(self, program: str) -> List[Dict[str, Any]]:
        with self._db() as db:
            return [dict(r) for r in db.execute("select * from hc_moves where program = ? order by week_start, associate", (program,))]

    def get_app_setting(self, key: str, default: str = "") -> str:
        """Phase AV: a site-wide setting an admin keeps (text)."""
        with self._db() as db:
            row = db.execute("select value from app_settings where key = ?", (key,)).fetchone()
        return row["value"] if row else default

    def set_app_setting(self, key: str, value: str) -> None:
        with self._db() as db:
            db.execute("insert into app_settings (key, value) values (?, ?) on conflict(key) do update set value = excluded.value",
                       (key, value))

    def add_incident(self, **fields: Any) -> int:
        """Phase AV: keep one incident (a missed break so far) for the analysis."""
        names, marks = ", ".join(fields), ", ".join("?" for _ in fields)
        with self._db() as db:
            return int(db.execute(f"insert into incidents ({names}) values ({marks})",
                                  tuple(fields.values())).lastrowid)

    def incidents_between(self, start: str, end: str, program: Any = None,
                          user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        return self._between("select incidents.*, coalesce(users.display_name, '') as by_name from incidents"
                             " left join users on users.id = incidents.user_id where shift_date between ? and ?",
                             [start, end], program, user_id, "incidents", "shift_date, program, associate, id")

    def requests_between(self, start: str, end: str, program: Any = None) -> List[Dict[str, Any]]:
        """Phase AV: break and coaching change requests for shifts on ``start`` to ``end``, with who decided."""
        extra, more = self._program_filter("change_requests.program", program)
        with self._db() as db:
            return [dict(r) for r in db.execute(
                "select change_requests.*, coalesce(users.display_name, '') as decided_name from change_requests"
                " left join users on users.id = change_requests.decided_by where shift_date between ? and ?" + extra
                + " order by shift_date, program, id", [start, end] + more)]

    def swaps_between(self, start: str, end: str, program: Any = None) -> List[Dict[str, Any]]:
        extra, more = self._program_filter("swap_requests.program", program)
        with self._db() as db:
            return [dict(r) for r in db.execute(
                "select swap_requests.*, coalesce(users.display_name, '') as decided_name from swap_requests"
                " left join users on users.id = swap_requests.decided_by where day between ? and ?" + extra
                + " order by day, program, id", [start, end] + more)]

    def list_incidents(self, program: str, dates: List[str]) -> List[Dict[str, Any]]:
        marks = ", ".join("?" for _ in dates)
        with self._db() as db:
            return [dict(r) for r in db.execute(
                f"select * from incidents where program = ? and shift_date in ({marks}) order by id",
                (program, *dates))]

    def list_day_log(self, program: str, shift_date: str) -> List[Dict[str, Any]]:
        with self._db() as db:
            return [dict(r) for r in db.execute(
                "select day_log.*, users.display_name as by_name from day_log join users on users.id = day_log.user_id"
                " where program = ? and shift_date = ? order by day_log.id", (program, shift_date))]

    # ------------------------------------------------------------- the day's change journal (Phase AD)
    DAY_ROW_KEYS = {"attendance": ("program", "shift_date", "associate"),
                    "actual_breaks": ("program", "shift_date", "associate", "idx"),
                    "activities": ("id",), "channel_moves": ("id",), "outside_cover": ("id",),
                    "incidents": ("id",)}  # Phase AV

    def day_rows(self, program: str, dates: List[str]) -> Dict[str, Dict[Tuple[Any, ...], Dict[str, Any]]]:
        """Every record of ``program`` on ``dates`` in the tables an RTA change writes, keyed by each table's key."""
        marks = ", ".join("?" for _ in dates)
        out: Dict[str, Dict[Tuple[Any, ...], Dict[str, Any]]] = {}
        with self._db() as db:
            for table, key in self.DAY_ROW_KEYS.items():
                rows = db.execute(f"select * from {table} where program = ? and shift_date in ({marks})",
                                  (program, *dates))
                out[table] = {tuple(r[k] for k in key): dict(r) for r in rows}
        return out

    def restore_day_rows(self, changes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Put each change's ``before`` back, in one transaction, but only if every row is still as the change left
        it (its ``after``); otherwise nothing changes and the changes that no longer hold are returned."""
        with self._db() as db:
            stale = []
            for c in changes:
                key = self.DAY_ROW_KEYS[c["table"]]
                where = " and ".join(f"{k} = ?" for k in key)
                row = db.execute(f"select * from {c['table']} where {where}", tuple(c["key"])).fetchone()
                if (dict(row) if row else None) != c["after"]:
                    stale.append(c)
            if stale:
                return stale
            for c in changes:
                key = self.DAY_ROW_KEYS[c["table"]]
                where = " and ".join(f"{k} = ?" for k in key)
                db.execute(f"delete from {c['table']} where {where}", tuple(c["key"]))
                if c["before"] is not None:
                    names = ", ".join(c["before"])
                    db.execute(f"insert into {c['table']} ({names}) values ({', '.join('?' for _ in c['before'])})",
                               tuple(c["before"].values()))
        return []

    def add_day_action(self, **fields: Any) -> int:
        names, marks = ", ".join(fields), ", ".join("?" for _ in fields)
        with self._db() as db:
            return int(db.execute(f"insert into day_actions ({names}) values ({marks})",
                                  tuple(fields.values())).lastrowid)

    def set_day_action(self, action_id: int, **fields: Any) -> None:
        sets = ", ".join(f"{name} = ?" for name in fields)
        with self._db() as db:
            db.execute(f"update day_actions set {sets} where id = ?", (*fields.values(), action_id))

    def delete_day_action(self, action_id: int) -> None:
        with self._db() as db:
            db.execute("delete from day_actions where id = ?", (action_id,))

    def get_day_action(self, action_id: int) -> Optional[Dict[str, Any]]:
        with self._db() as db:
            row = db.execute("select day_actions.*, coalesce(users.display_name, '') as by_name from day_actions"
                             " left join users on users.id = day_actions.user_id where day_actions.id = ?",
                             (action_id,)).fetchone()
        return dict(row) if row else None

    def day_actions(self, program: str, shift_date: str) -> List[Dict[str, Any]]:
        """The day's journal, oldest first."""
        with self._db() as db:
            return [dict(r) for r in db.execute(
                "select day_actions.*, coalesce(users.display_name, '') as by_name from day_actions left join users"
                " on users.id = day_actions.user_id where program = ? and shift_date = ? order by day_actions.id",
                (program, shift_date))]

    def delete_day_before(self, shift_date: str) -> int:
        """Delete attendance, actual breaks and their log for shift dates before the one given."""
        with self._db() as db:
            db.execute("delete from day_actions where shift_date < ?", (shift_date,))  # Phase AD: the journal goes too
            return sum(db.execute(f"delete from {table} where shift_date < ?", (shift_date,)).rowcount
                       for table in ("attendance", "actual_breaks", "activities", "day_log", "notify_items",
                                     "notify_posts", "outside_cover", "incidents"))

    # ------------------------------------------------------------- group posts (Phase AB)
    def get_notify(self, unit: str) -> Optional[Dict[str, Any]]:
        with self._db() as db:
            row = db.execute("select * from notify_settings where unit = ?", (unit,)).fetchone()
        return dict(row) if row else None

    def set_notify(self, unit: str, **fields: Any) -> None:
        with self._db() as db:
            db.execute("insert or ignore into notify_settings (unit) values (?)", (unit,))
            if fields:
                sets = ", ".join(f"{name} = ?" for name in fields)
                db.execute(f"update notify_settings set {sets} where unit = ?", (*fields.values(), unit))

    def list_notify(self) -> List[Dict[str, Any]]:
        with self._db() as db:
            return [dict(r) for r in db.execute("select * from notify_settings order by unit")]

    def notify_overview(self) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, Dict[str, Any]]]:
        """Every LOB's settings and its newest post, keyed by unit, in two queries (Phase AC)."""
        with self._db() as db:
            settings = {r["unit"]: dict(r) for r in db.execute("select * from notify_settings")}
            newest = {r["unit"]: dict(r) for r in db.execute(
                "select * from notify_posts where id in (select max(id) from notify_posts group by unit)")}
        return settings, newest

    def add_notify_item(self, **fields: Any) -> int:
        names, marks = ", ".join(fields), ", ".join("?" for _ in fields)
        with self._db() as db:
            return int(db.execute(f"insert into notify_items ({names}) values ({marks})",
                                  tuple(fields.values())).lastrowid)

    def notify_items(self, unit: Optional[str] = None, shift_date: Optional[str] = None,
                     status: Optional[str] = None, post_id: Optional[int] = None,
                     action_id: Optional[int] = None) -> List[Dict[str, Any]]:
        where = {"unit": unit, "shift_date": shift_date, "status": status, "post_id": post_id, "action_id": action_id}
        where = {k: v for k, v in where.items() if v is not None}
        sql = "select * from notify_items" + (" where " + " and ".join(f"{k} = ?" for k in where) if where else "")
        with self._db() as db:
            return [dict(r) for r in db.execute(sql + " order by id", tuple(where.values()))]

    def set_notify_items(self, ids: List[int], **fields: Any) -> None:
        if not ids or not fields:
            return
        sets = ", ".join(f"{name} = ?" for name in fields)
        with self._db() as db:
            db.execute(f"update notify_items set {sets} where id in ({', '.join('?' for _ in ids)})",
                       (*fields.values(), *ids))

    def add_notify_post(self, **fields: Any) -> int:
        fields.setdefault("made_at", time.time())
        names, marks = ", ".join(fields), ", ".join("?" for _ in fields)
        with self._db() as db:
            return int(db.execute(f"insert into notify_posts ({names}) values ({marks})",
                                  tuple(fields.values())).lastrowid)

    def set_notify_post(self, post_id: int, **fields: Any) -> None:
        sets = ", ".join(f"{name} = ?" for name in fields)
        with self._db() as db:
            db.execute(f"update notify_posts set {sets} where id = ?", (*fields.values(), post_id))

    def notify_posts(self, unit: Optional[str] = None, status: Optional[str] = None, what: Optional[str] = None,
                     shift_date: Optional[str] = None, limit: Optional[int] = None) -> List[Dict[str, Any]]:
        """Newest first."""
        where = {"unit": unit, "status": status, "what": what, "shift_date": shift_date}
        where = {k: v for k, v in where.items() if v is not None}
        sql = "select * from notify_posts" + (" where " + " and ".join(f"{k} = ?" for k in where) if where else "")
        sql += " order by id desc" + (f" limit {int(limit)}" if limit else "")
        with self._db() as db:
            return [dict(r) for r in db.execute(sql, tuple(where.values()))]

    # ------------------------------------------------------------- ranges for exports
    @staticmethod
    def _program_filter(column: str, program: Any) -> Tuple[str, List[Any]]:
        """" and <column> = ?" for one program, "in (...)" for several (none matches nothing), "" for all."""
        if program is None:
            return "", []
        if isinstance(program, str):
            return f" and {column} = ?", [program]
        names = sorted(set(program))
        if not names:
            return " and 0", []
        return f" and {column} in ({', '.join('?' for _ in names)})", names

    def _between(self, sql: str, args: List[Any], program: Any, user_id: Optional[int], table: str,
                 order: str) -> List[Dict[str, Any]]:
        """``program``: one name, several (a list or set), or None for every program."""
        extra, more = self._program_filter(f"{table}.program", program)
        sql += extra
        args.extend(more)
        if user_id is not None:
            sql += f" and {table}.user_id = ?"
            args.append(user_id)
        with self._db() as db:
            return [dict(r) for r in db.execute(sql + " order by " + order, args)]

    def attendance_between(self, start: str, end: str, program: Optional[str] = None,
                           user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        return self._between("select attendance.*, coalesce(users.display_name, '') as by_name from attendance"
                             " left join users on users.id = attendance.user_id where shift_date between ? and ?",
                             [start, end], program, user_id, "attendance", "shift_date, program, associate")

    def latest_record_date(self, program: Any = None) -> Optional[str]:
        """The latest shift date anything was recorded for on the day (attendance, break moves, activities)."""
        found = []
        with self._db() as db:
            for table in ("attendance", "actual_breaks", "activities"):
                extra, args = self._program_filter(f"{table}.program", program)
                row = db.execute(f"select max(shift_date) from {table} where 1 = 1{extra}", args).fetchone()
                if row and row[0]:
                    found.append(row[0])
        return max(found) if found else None

    def actual_breaks_between(self, start: str, end: str, program: Optional[str] = None) -> List[Dict[str, Any]]:
        return self._between("select actual_breaks.*, coalesce(users.display_name, '') as by_name from actual_breaks"
                             " left join users on users.id = actual_breaks.user_id where shift_date between ? and ?",
                             [start, end], program, None, "actual_breaks", "shift_date, program, associate, idx")

    def day_log_between(self, start: str, end: str, program: Optional[str] = None,
                        user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        return self._between("select day_log.*, coalesce(users.display_name, '') as by_name from day_log"
                             " left join users on users.id = day_log.user_id where shift_date between ? and ?",
                             [start, end], program, user_id, "day_log", "day_log.shift_date, day_log.id")

    def changes_between(self, start: float, end: float, program: Optional[str] = None,
                        user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        sql = ("select schedule_changes.*, schedules.program, schedules.week_start, schedules.label,"
               " coalesce(users.display_name, '') as by_name from schedule_changes join schedules"
               " on schedules.id = schedule_changes.schedule_id left join users on users.id = schedule_changes.user_id"
               " where schedule_changes.at >= ? and schedule_changes.at < ?")
        args: List[Any] = [start, end]
        extra, more = self._program_filter("schedules.program", program)
        sql += extra
        args.extend(more)
        if user_id is not None:
            sql += " and schedule_changes.user_id = ?"
            args.append(user_id)
        with self._db() as db:
            return [dict(r) for r in db.execute(sql + " order by schedule_changes.at, schedule_changes.id", args)]

    def runs_between(self, start: float, end: float, program: Optional[str] = None,
                     user_id: Optional[int] = None) -> List[Dict[str, Any]]:
        return self._between("select runs.*, coalesce(users.display_name, '') as by_name from runs left join users"
                             " on users.id = runs.user_id where runs.created >= ? and runs.created < ?",
                             [start, end], program, user_id, "runs", "runs.created")

    # ------------------------------------------------------------- the record (actions not in another log)
    def add_event(self, **fields: Any) -> None:
        fields.setdefault("at", time.time())
        names = ", ".join(fields)
        marks = ", ".join("?" for _ in fields)
        with self._db() as db:
            db.execute(f"insert into events ({names}) values ({marks})", tuple(fields.values()))

    def list_events(self, start: float, end: float, program: Optional[str] = None, user_id: Optional[int] = None,
                    kinds: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Events with ``start <= at < end``, oldest first, with the name of who did them."""
        where, args = ["events.at >= ?", "events.at < ?"], [start, end]
        extra, more = self._program_filter("events.program", program)
        if extra:
            where.append(extra[len(" and "):])
            args.extend(more)
        if user_id is not None:
            where.append("events.user_id = ?")
            args.append(user_id)
        if kinds:
            where.append(f"events.kind in ({', '.join('?' for _ in kinds)})")
            args.extend(kinds)
        with self._db() as db:
            return [dict(r) for r in db.execute(
                "select events.*, coalesce(users.display_name, '') as by_name from events left join users"
                " on users.id = events.user_id where " + " and ".join(where) + " order by events.at, events.id", args)]

    def delete_events_before(self, at: float) -> int:
        with self._db() as db:
            return db.execute("delete from events where at < ?", (at,)).rowcount

    def update_run(self, run_id: str, **fields: Any) -> None:
        if not fields:
            return
        names = ", ".join(f"{k} = ?" for k in fields)
        with self._db() as db:
            db.execute(f"update runs set {names} where id = ?", (*fields.values(), run_id))

    RUN_DETAILS = ("program", "week_start", "user_id", "workbook")

    def move_run(self, run_id: str, fields: Dict[str, Any], stop_in_use: List[int]) -> None:
        """Change a run's details in one transaction: its versions take its program and week, and the
        versions in ``stop_in_use`` stop being in use."""
        unknown = set(fields) - set(self.RUN_DETAILS)
        if unknown:
            raise ValueError(f"Not a run detail: {', '.join(sorted(unknown))}.")
        with self._db() as db:
            if fields:
                names = ", ".join(f"{k} = ?" for k in fields)
                db.execute(f"update runs set {names} where id = ?", (*fields.values(), run_id))
            moved = {k: v for k, v in fields.items() if k in ("program", "week_start")}
            if moved:
                names = ", ".join(f"{k} = ?" for k in moved)
                db.execute(f"update schedules set {names} where run_id = ?", (*moved.values(), run_id))
            for schedule_id in stop_in_use:
                db.execute("update schedules set in_use = 0 where id = ?", (schedule_id,))

    def day_record_counts(self, program: str, start: str, end: str) -> Dict[str, int]:
        """How many day records a program holds for shift dates ``start`` to ``end``."""
        counts = {}
        with self._db() as db:
            for key, table in self.DAY_TABLES:
                counts[key] = db.execute(f"select count(*) from {table} where program = ?"
                                         " and shift_date between ? and ?", (program, start, end)).fetchone()[0]
        return counts

    DAY_TABLES = (("attendance", "attendance"), ("breaks", "actual_breaks"), ("activities", "activities"),
                  ("log", "day_log"), ("channels", "channel_moves"),  # channels: Phase V
                  ("cover", "outside_cover"),  # Phase AJ
                  ("incidents", "incidents"))  # Phase AV

    def rename_program(self, old: str, new: str, stop_in_use: List[int]) -> Dict[str, int]:
        """Move everything kept under program ``old`` to ``new`` in one transaction (runs, versions and day
        records; past events keep the name they had). Rows moved per table."""
        moved = {}
        with self._db() as db:
            for schedule_id in stop_in_use:
                db.execute("update schedules set in_use = 0 where id = ?", (schedule_id,))
            for key, table in (("runs", "runs"), ("versions", "schedules"), *self.DAY_TABLES):
                moved[key] = db.execute(f"update {table} set program = ? where program = ?", (new, old)).rowcount
            # interval targets (Phase W) go with the name; a week the new name has a target for keeps its own
            db.execute("update or ignore interval_targets set program = ? where program = ?", (new, old))
            db.execute("delete from interval_targets where program = ?", (old,))
            # what counts as shrinkage (Phase AF) goes with the name; a name with its own mapping keeps it
            db.execute("update or ignore shrinkage_maps set program = ? where program = ?", (new, old))
            db.execute("delete from shrinkage_maps where program = ?", (old,))
            for table in ("volume_actuals", "volume_forecasts", "volume_settings", "volume_drivers"):  # Phase BI: volumes go with the name too
                db.execute(f"update or ignore {table} set program = ? where program = ?", (new, old))
                db.execute(f"delete from {table} where program = ?", (old,))
            db.execute("update or ignore operating_days set program = ? where program = ?", (new, old))
            db.execute("delete from operating_days where program = ?", (old,))
            # Phase AG: leave requests and balances go with the name
            db.execute("update change_requests set program = ? where program = ?", (new, old))  # Phase AU
            db.execute("update leave_requests set program = ? where program = ?", (new, old))
            db.execute("update swap_requests set program = ? where program = ?", (new, old))
            db.execute("update or ignore leave_balances set program = ? where program = ?", (new, old))
            db.execute("delete from leave_balances where program = ?", (old,))
            # group posts (Phase AB) go with the name too; a name that has its own settings keeps them
            db.execute("update or ignore notify_settings set unit = ? where unit = ?", (new, old))
            db.execute("delete from notify_settings where unit = ?", (old,))
            for table in ("notify_items", "notify_posts"):
                db.execute(f"update {table} set unit = ? where unit = ?", (new, old))
            db.execute("update day_actions set program = ? where program = ?", (new, old))  # Phase AD: the journal
        return moved

    def program_clashes(self, old: str, new: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Attendance and moved breaks kept under both names for the same person, day (and break)."""
        with self._db() as db:
            found = [dict(r, what="attendance") for r in db.execute(
                "select a.shift_date, a.associate from attendance a join attendance b on b.program = ?"
                " and b.shift_date = a.shift_date and b.associate = a.associate where a.program = ?"
                " order by a.shift_date, a.associate limit ?", (new, old, limit))]
            found += [dict(r, what="break") for r in db.execute(
                "select a.shift_date, a.associate, a.kind from actual_breaks a join actual_breaks b on b.program = ?"
                " and b.shift_date = a.shift_date and b.associate = a.associate and b.idx = a.idx"
                " where a.program = ? order by a.shift_date, a.associate limit ?", (new, old, limit))]
        return found[:limit]

    def get_run(self, run_id: str) -> Optional[Dict[str, Any]]:
        with self._db() as db:
            row = db.execute("select runs.*, users.display_name as by_name from runs join users"
                             " on users.id = runs.user_id where runs.id = ?", (run_id,)).fetchone()
        return dict(row) if row else None

    def list_runs(self, limit: int = 200) -> List[Dict[str, Any]]:
        with self._db() as db:
            return [dict(r) for r in db.execute(
                "select runs.*, users.display_name as by_name from runs join users on users.id = runs.user_id"
                " order by runs.created desc limit ?", (limit,))]

    def runs_with_status(self, *statuses: str) -> List[Dict[str, Any]]:
        marks = ", ".join("?" for _ in statuses)
        with self._db() as db:
            return [dict(r) for r in db.execute(
                f"select * from runs where status in ({marks}) order by created", statuses)]
