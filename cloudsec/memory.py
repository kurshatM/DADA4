"""The agent's memory of past cases that a person has confirmed, and its connection to Supabase."""
import json
import uuid

from langchain.tools import ToolRuntime, tool
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.store.postgres import PostgresStore
from psycopg_pool import ConnectionPool

from cloudsec import config


def save_case(store, record):
    """Save a confirmed case."""
    store.put(config.PAST_CASES, str(uuid.uuid4()), record)


@tool
def find_past_cases(runtime: ToolRuntime) -> str:
    """Read the past cases that a person has confirmed."""
    records = runtime.store.search(config.PAST_CASES, limit=30)
    if not records:
        return "No past cases."
    blocks = []
    for record in records:
        rows = [f"{key}: {val}" for key, val in record.value.items()]
        blocks.append("\n".join(rows))
    return "\n\n".join(blocks)


def load_past_cases(store):
    """Save the cases in past_cases.json, skipping any that are already there. Given."""
    saved = {item.value.get("id") for item in store.search(config.PAST_CASES, limit=100)}
    with open(config.PAST_CASES_FILE) as f:
        for record in json.load(f):
            if record["id"] not in saved:
                save_case(store, record)


def open_database(url):
    """Connect to Supabase. Returns the pool, and a checkpointer and a store that share it."""
    conn_opts = {"autocommit": True, "prepare_threshold": 0}
    conn_pool = ConnectionPool(conninfo=url, kwargs=conn_opts, open=True)
    conn_pool.wait(timeout=10)

    saver = PostgresSaver(conn_pool)
    kv_store = PostgresStore(conn_pool)
    saver.setup()
    kv_store.setup()

    return conn_pool, saver, kv_store
