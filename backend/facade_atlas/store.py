"""Durable Atlas state. Only the worker publishes inference and geometry results."""
import json
import os
import sqlite3
import time
from contextlib import closing, contextmanager
from contextvars import ContextVar
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HOME = ROOT / "work" / "facade_atlas"
PILOT_HOME = ROOT / "work" / "learning-500"
if os.environ.get("SKOPJE_ATLAS_PILOT")=="500":
    HOME = PILOT_HOME
MODEL = ROOT / "yolo26s-sem.pt"
_pilot_request = ContextVar("atlas_pilot", default=False)


@contextmanager
def use_pilot():
    """Keep simultaneous Atlas requests and their workers in separate stores."""
    token = _pilot_request.set(True)
    try:
        yield
    finally:
        _pilot_request.reset(token)


async def pilot_workspace():
    with use_pilot():
        yield


def home():
    return PILOT_HOME if _pilot_request.get() else HOME


def worker_env():
    return {**os.environ, "SKOPJE_ATLAS_PILOT": "500" if home() == PILOT_HOME else ""}


def connect():
    directory = home()
    directory.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(directory / "atlas.sqlite", timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("pragma synchronous=FULL")
    return db


def init():
    with closing(connect()) as db:
        db.executescript("""
            pragma journal_mode=WAL;
            create table if not exists asset_origins(osm text primary key,version text,data text);
            create table if not exists learning_comparisons(
                refit integer,search_version text,results text,primary key(refit,search_version));
            create table if not exists learning_feedback(
                refit integer primary key, verdict text, note text, stamp real);
            create table if not exists teaching_blocks(scene text,label int,primary key(scene,label));
            create table if not exists frozen_blocks(run int,scene text,label int,primary key(run,scene,label));
            create table if not exists origin_edits(osm text primary key,data text);
            create table if not exists merge_tests(
                signature text primary key, summary text);
            create table if not exists consolidation(
                run int primary key, snapshot text, report text);
            create table if not exists learning_runs(
                id integer primary key, job int, version text, state text, phase text, pid int, started real,
                updated real, message text, workers int, device text, total int, done int default 0,
                reused int default 0, failed int default 0, snapshot text, manifest text, stats text default '{}');
            create index if not exists by_survey on learning_runs(job,id);
            create table if not exists vocabularies(
                snapshot text primary key, version text, stamp real, summary text, data blob);
            create table if not exists refits(
                id integer primary key, signature text unique, scene text, label int, version text,
                outcome text, before real, after real, checks int, summary text, payload blob);
            create index if not exists by_refit_scene on refits(scene,label);
            create table if not exists learning_results(
                run int, idx int, refit int, primary key(run,idx));
            create index if not exists by_refit on learning_results(refit);
            create table if not exists learning_wall_results(
                run int, idx int, label int, refit int, primary key(run,idx,label));
            create index if not exists wall_by_refit on learning_wall_results(refit);
            create view if not exists all_learning_results as
                select run,idx,refit from learning_results union all
                select run,idx,refit from learning_wall_results;
            create table if not exists learning_errors(
                run int, phase text, idx int, message text, primary key(run,phase,idx));
            create table if not exists grammar_jobs(
                id integer primary key, job int, version text, state text, pid int, started real,
                queue text, done int default 0, failed int default 0, skipped int default 0,
                message text, device text, workers int);
            create table if not exists discoveries(
                id integer primary key, version text, scene text, label integer, osm text, job int, idx int,
                result blob, fingerprint text, family text, note text, unique(version,scene,label));
            create index if not exists family_matches on discoveries(version,family);
            create table if not exists rule_edits(
                discovery integer primary key, revision integer, stamp real, payload blob);
            create table if not exists architecture(
                version text,scene text,label integer,detector text,payload blob,
                primary key(version,scene,label,detector));
            create table if not exists fit_reviews(
                version text, scene text, label integer, candidate integer, revision integer,
                stamp real, payload blob, primary key(version,scene,label,candidate));
            create table if not exists fit_library(
                id integer primary key, name text, kind text, parent text, scene text, label integer,
                version text, candidate integer, revision integer, stamp real, payload blob);
            create table if not exists jobs(
                id integer primary key, dataset text, scope int, workers int, batch int,
                started real, updated real, pid int, state text, command text, message text,
                info text default '{}', metrics text default '{}');
            create table if not exists events(job int, stamp real, message text);
            create index if not exists by_job on events(job,stamp);
            create table if not exists frames(
                job int, idx int, file text, osm text, stratum text, status text,
                mask_key text, result_key text, error text, primary key(job,idx));
            create table if not exists frame_ticks(
                tick integer primary key autoincrement, job int, idx int, unique(job,idx));
            create index if not exists by_tick on frame_ticks(job,tick);
            create trigger if not exists tick_frame after update of status on frames
                begin insert or replace into frame_ticks(job,idx) values(new.job,new.idx); end;
            create index if not exists by_target on frames(job,osm);
            create index if not exists by_status on frames(job,status);
            create table if not exists masks(key text primary key, png blob, thumb blob);
            create table if not exists relative_depth(key text primary key, png blob);
            create table if not exists foreground_masks(key text primary key, png blob);
            create table if not exists results(key text primary key, overlay blob, wall blob, note text);
            create table if not exists resumes(job int primary key, source int);
            create table if not exists notes(key text primary key, note text, candidate int);
            create table if not exists scenes(
                key text primary key, auto_label int, metadata text, labels blob, depth blob, ownership blob);
            create table if not exists observations(
                key text, label int, osm text, face int, description text, crop blob, valid blob,
                primary key(key,label));
            create index if not exists by_wall on observations(osm,face);
            create table if not exists decisions(
                revision integer primary key, dataset text, idx int, result_key text, action text,
                label int, reason text, stamp real);
            create index if not exists by_frame on decisions(dataset,idx,revision desc);
            create index if not exists by_result on frames(job,result_key);
            create table if not exists adjustments(
                job integer primary key,dataset text,idx int,osm text,mask_key text,
                baseline text,settings text,stamp real);
            create index if not exists by_adjustment on adjustments(dataset,idx,osm,job);
            create table if not exists searches(
                id integer primary key,job int,version text,queue text,pid int,started real,
                state text,message text,done int default 0,failed int default 0,total int);
            create table if not exists drafts(
                version text,key text,label int,result text,primary key(version,key,label));
            create table if not exists shared_edits(
                job int,dataset text,idx int,osm text,mask_key text,baseline text,settings text,stamp real,
                primary key(job,idx,osm));
            create table if not exists camera_edits(job integer primary key,dataset text,idx int,mask_key text,settings text);
            insert or ignore into notes select key,note,wall is not null from results
                where key not in (select key from notes);
        """)


def update(db, job, message, **fields):
    now = time.time()
    fields.update(updated=now, message=message)
    with db:
        db.execute("update jobs set " + ",".join(k+"=?" for k in fields) + " where id=?",
                   (*fields.values(), job))
        db.execute("insert into events values(?,?,?)", (job, now, message))
    print(message, flush=True)


def datasets():
    root = ROOT / "captures"
    return sorted((p.name for p in root.glob("skopje_region_*")
                   if (p / "manifest.csv").is_file() and
                   (ROOT / "cache/capture_plans" / (p.name+".json")).is_file()), reverse=True)


def latest(db, job_id=0):
    job = db.execute("select * from jobs where ?=0 or id=? order by id desc limit 1",(job_id,job_id)).fetchone()
    if not job:
        return None
    data = dict(job)
    for k in ("metrics", "info"):
        data[k] = json.loads(data[k])
    return data
