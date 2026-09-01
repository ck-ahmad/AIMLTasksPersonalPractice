-- ============================================================
-- Full schema (Phases 0-7)
-- ============================================================

CREATE TABLE IF NOT EXISTS projects (
    project_id      TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    description     TEXT,
    goals           TEXT,
    status          TEXT DEFAULT 'active',
    current_phase   TEXT,
    repo_path       TEXT,
    created_at      TEXT DEFAULT (datetime('now')),
    updated_at      TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_projects_status ON projects(status);

CREATE TABLE IF NOT EXISTS tech_stack (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      TEXT REFERENCES projects(project_id),
    category        TEXT,
    name            TEXT,
    version         TEXT,
    notes           TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS conversations (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      TEXT REFERENCES projects(project_id),
    provider        TEXT,
    title           TEXT,
    raw_text        TEXT,
    token_count_est INTEGER,
    started_at      TEXT,
    ended_at        TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS messages (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER REFERENCES conversations(id),
    role            TEXT,
    content         TEXT,
    seq             INTEGER,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS memories (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      TEXT REFERENCES projects(project_id),
    type            TEXT,
    content         TEXT,
    summary         TEXT,
    importance      INTEGER DEFAULT 3,
    source_conversation_id INTEGER REFERENCES conversations(id),
    superseded_by   INTEGER REFERENCES memories(id),
    status          TEXT DEFAULT 'active',
    created_at      TEXT DEFAULT (datetime('now')),
    updated_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS decisions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      TEXT REFERENCES projects(project_id),
    decision        TEXT NOT NULL,
    reason          TEXT,
    alternatives_considered TEXT,
    topic           TEXT,
    source_conversation_id INTEGER REFERENCES conversations(id),
    superseded_by   INTEGER REFERENCES decisions(id),
    status          TEXT DEFAULT 'active',
    decided_at      TEXT DEFAULT (datetime('now')),
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS requirements (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      TEXT REFERENCES projects(project_id),
    kind            TEXT,
    content         TEXT NOT NULL,
    priority        TEXT DEFAULT 'medium',
    status          TEXT DEFAULT 'proposed',
    source_conversation_id INTEGER REFERENCES conversations(id),
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS tasks (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      TEXT REFERENCES projects(project_id),
    title           TEXT NOT NULL,
    description     TEXT,
    status          TEXT DEFAULT 'pending',
    blocked_reason  TEXT,
    priority        INTEGER DEFAULT 3,
    linked_files    TEXT,
    linked_decision_id INTEGER REFERENCES decisions(id),
    source_conversation_id INTEGER REFERENCES conversations(id),
    created_at      TEXT DEFAULT (datetime('now')),
    updated_at      TEXT DEFAULT (datetime('now')),
    completed_at    TEXT
);

CREATE TABLE IF NOT EXISTS bugs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      TEXT REFERENCES projects(project_id),
    title           TEXT NOT NULL,
    description     TEXT,
    status          TEXT DEFAULT 'open',
    severity        TEXT DEFAULT 'medium',
    linked_files    TEXT,
    source_conversation_id INTEGER REFERENCES conversations(id),
    created_at      TEXT DEFAULT (datetime('now')),
    resolved_at     TEXT
);

CREATE TABLE IF NOT EXISTS files (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      TEXT REFERENCES projects(project_id),
    relative_path   TEXT NOT NULL,
    language        TEXT,
    last_indexed_at TEXT,
    last_modified_at TEXT,
    size_bytes      INTEGER,
    summary         TEXT,
    UNIQUE(project_id, relative_path)
);

CREATE TABLE IF NOT EXISTS code_entities (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id         INTEGER REFERENCES files(id),
    entity_type     TEXT,
    name            TEXT,
    signature       TEXT,
    start_line      INTEGER,
    end_line        INTEGER,
    docstring       TEXT
);

CREATE TABLE IF NOT EXISTS file_dependencies (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id         INTEGER REFERENCES files(id),
    depends_on_path TEXT
);

CREATE TABLE IF NOT EXISTS timeline_events (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      TEXT REFERENCES projects(project_id),
    event_type      TEXT,
    title           TEXT NOT NULL,
    description     TEXT,
    related_id      INTEGER,
    related_table   TEXT,
    occurred_at     TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS context_snapshots (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      TEXT REFERENCES projects(project_id),
    request_text    TEXT,
    provider        TEXT,
    generated_context TEXT,
    included_item_ids TEXT,
    full_memory_token_est INTEGER,
    optimized_token_est   INTEGER,
    tokens_saved_est      INTEGER,
    reduction_pct         REAL,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS token_analytics (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      TEXT REFERENCES projects(project_id),
    period_start    TEXT,
    period_end      TEXT,
    total_snapshots INTEGER,
    avg_full_tokens INTEGER,
    avg_optimized_tokens INTEGER,
    avg_reduction_pct REAL,
    total_tokens_saved_est INTEGER
);

CREATE TABLE IF NOT EXISTS conflicts (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id      TEXT REFERENCES projects(project_id),
    entity_table    TEXT,
    existing_id     INTEGER,
    proposed_content TEXT,
    proposed_source_conversation_id INTEGER REFERENCES conversations(id),
    status          TEXT DEFAULT 'pending',
    created_at      TEXT DEFAULT (datetime('now')),
    resolved_at     TEXT
);

-- Sidecar embeddings table (Phase 6). Kept generic: any entity from any
-- table can have a vector. `vector` is stored as a JSON array of floats.
CREATE TABLE IF NOT EXISTS embeddings (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_table    TEXT NOT NULL,
    entity_id       INTEGER NOT NULL,
    model_name      TEXT NOT NULL,
    vector          TEXT NOT NULL,
    text_hash       TEXT,
    created_at      TEXT DEFAULT (datetime('now')),
    UNIQUE(entity_table, entity_id, model_name)
);

CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(
    content, summary, type, content='memories', content_rowid='id'
);
CREATE VIRTUAL TABLE IF NOT EXISTS decisions_fts USING fts5(
    decision, reason, topic, content='decisions', content_rowid='id'
);
CREATE VIRTUAL TABLE IF NOT EXISTS tasks_fts USING fts5(
    title, description, content='tasks', content_rowid='id'
);
CREATE VIRTUAL TABLE IF NOT EXISTS bugs_fts USING fts5(
    title, description, content='bugs', content_rowid='id'
);
CREATE VIRTUAL TABLE IF NOT EXISTS requirements_fts USING fts5(
    content, content='requirements', content_rowid='id'
);
CREATE VIRTUAL TABLE IF NOT EXISTS files_fts USING fts5(
    relative_path, summary, content='files', content_rowid='id'
);

-- Triggers to keep FTS shadow tables in sync.
CREATE TRIGGER IF NOT EXISTS memories_ai AFTER INSERT ON memories BEGIN
    INSERT INTO memory_fts(rowid, content, summary, type) VALUES (new.id, new.content, new.summary, new.type);
END;
CREATE TRIGGER IF NOT EXISTS memories_ad AFTER DELETE ON memories BEGIN
    INSERT INTO memory_fts(memory_fts, rowid, content, summary, type) VALUES('delete', old.id, old.content, old.summary, old.type);
END;
CREATE TRIGGER IF NOT EXISTS memories_au AFTER UPDATE ON memories BEGIN
    INSERT INTO memory_fts(memory_fts, rowid, content, summary, type) VALUES('delete', old.id, old.content, old.summary, old.type);
    INSERT INTO memory_fts(rowid, content, summary, type) VALUES (new.id, new.content, new.summary, new.type);
END;

CREATE TRIGGER IF NOT EXISTS decisions_ai AFTER INSERT ON decisions BEGIN
    INSERT INTO decisions_fts(rowid, decision, reason, topic) VALUES (new.id, new.decision, new.reason, new.topic);
END;
CREATE TRIGGER IF NOT EXISTS decisions_ad AFTER DELETE ON decisions BEGIN
    INSERT INTO decisions_fts(decisions_fts, rowid, decision, reason, topic) VALUES('delete', old.id, old.decision, old.reason, old.topic);
END;
CREATE TRIGGER IF NOT EXISTS decisions_au AFTER UPDATE ON decisions BEGIN
    INSERT INTO decisions_fts(decisions_fts, rowid, decision, reason, topic) VALUES('delete', old.id, old.decision, old.reason, old.topic);
    INSERT INTO decisions_fts(rowid, decision, reason, topic) VALUES (new.id, new.decision, new.reason, new.topic);
END;

CREATE TRIGGER IF NOT EXISTS tasks_ai AFTER INSERT ON tasks BEGIN
    INSERT INTO tasks_fts(rowid, title, description) VALUES (new.id, new.title, new.description);
END;
CREATE TRIGGER IF NOT EXISTS tasks_ad AFTER DELETE ON tasks BEGIN
    INSERT INTO tasks_fts(tasks_fts, rowid, title, description) VALUES('delete', old.id, old.title, old.description);
END;
CREATE TRIGGER IF NOT EXISTS tasks_au AFTER UPDATE ON tasks BEGIN
    INSERT INTO tasks_fts(tasks_fts, rowid, title, description) VALUES('delete', old.id, old.title, old.description);
    INSERT INTO tasks_fts(rowid, title, description) VALUES (new.id, new.title, new.description);
END;

CREATE TRIGGER IF NOT EXISTS bugs_ai AFTER INSERT ON bugs BEGIN
    INSERT INTO bugs_fts(rowid, title, description) VALUES (new.id, new.title, new.description);
END;
CREATE TRIGGER IF NOT EXISTS bugs_ad AFTER DELETE ON bugs BEGIN
    INSERT INTO bugs_fts(bugs_fts, rowid, title, description) VALUES('delete', old.id, old.title, old.description);
END;
CREATE TRIGGER IF NOT EXISTS bugs_au AFTER UPDATE ON bugs BEGIN
    INSERT INTO bugs_fts(bugs_fts, rowid, title, description) VALUES('delete', old.id, old.title, old.description);
    INSERT INTO bugs_fts(rowid, title, description) VALUES (new.id, new.title, new.description);
END;

CREATE TRIGGER IF NOT EXISTS requirements_ai AFTER INSERT ON requirements BEGIN
    INSERT INTO requirements_fts(rowid, content) VALUES (new.id, new.content);
END;
CREATE TRIGGER IF NOT EXISTS requirements_ad AFTER DELETE ON requirements BEGIN
    INSERT INTO requirements_fts(requirements_fts, rowid, content) VALUES('delete', old.id, old.content);
END;
CREATE TRIGGER IF NOT EXISTS requirements_au AFTER UPDATE ON requirements BEGIN
    INSERT INTO requirements_fts(requirements_fts, rowid, content) VALUES('delete', old.id, old.content);
    INSERT INTO requirements_fts(rowid, content) VALUES (new.id, new.content);
END;

CREATE TRIGGER IF NOT EXISTS files_ai AFTER INSERT ON files BEGIN
    INSERT INTO files_fts(rowid, relative_path, summary) VALUES (new.id, new.relative_path, new.summary);
END;
CREATE TRIGGER IF NOT EXISTS files_ad AFTER DELETE ON files BEGIN
    INSERT INTO files_fts(files_fts, rowid, relative_path, summary) VALUES('delete', old.id, old.relative_path, old.summary);
END;
CREATE TRIGGER IF NOT EXISTS files_au AFTER UPDATE ON files BEGIN
    INSERT INTO files_fts(files_fts, rowid, relative_path, summary) VALUES('delete', old.id, old.relative_path, old.summary);
    INSERT INTO files_fts(rowid, relative_path, summary) VALUES (new.id, new.relative_path, new.summary);
END;
