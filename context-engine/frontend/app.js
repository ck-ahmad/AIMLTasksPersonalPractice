// Context Engine dashboard. Talks to the FastAPI backend mounted at the
// same origin (see backend/main.py). No build step, no framework —
// this is an operator console, not a marketing surface.

const API = ""; // same-origin

const state = {
  projects: [],
  currentProjectId: null,
  tab: "overview",
};

const NAV = [
  ["overview", "Overview"],
  ["decisions", "Decisions"],
  ["tasks", "Tasks"],
  ["bugs", "Bugs"],
  ["requirements", "Requirements"],
  ["timeline", "Timeline"],
  ["conversations", "Conversations"],
  ["conflicts", "Conflicts"],
  ["files", "Codebase"],
  ["generate", "Generate Context"],
  ["analytics", "Analytics"],
  ["export", "Export / Import"],
];

async function api(path, opts = {}) {
  const res = await fetch(API + path, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`${res.status}: ${body}`);
  }
  const text = await res.text();
  return text ? JSON.parse(text) : null;
}

function el(tag, attrs = {}, children = []) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "text") node.textContent = v;
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v);
  }
  for (const c of [].concat(children)) {
    if (c) node.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
  }
  return node;
}

function fmtDate(iso) {
  if (!iso) return "—";
  try { return new Date(iso).toLocaleString(); } catch { return iso; }
}

// ---------- shell ----------

async function loadProjects() {
  state.projects = await api("/projects");
  const select = document.getElementById("project-select");
  select.innerHTML = "";
  if (state.projects.length === 0) {
    select.appendChild(el("option", { text: "No projects yet", value: "" }));
    state.currentProjectId = null;
  } else {
    for (const p of state.projects) {
      select.appendChild(el("option", { value: p.project_id, text: `${p.name} (${p.project_id})` }));
    }
    if (!state.currentProjectId || !state.projects.find(p => p.project_id === state.currentProjectId)) {
      state.currentProjectId = state.projects[0].project_id;
    }
    select.value = state.currentProjectId;
  }
  select.onchange = () => { state.currentProjectId = select.value; renderMain(); };
}

function renderNav() {
  const nav = document.getElementById("nav");
  nav.innerHTML = "";
  for (const [key, label] of NAV) {
    nav.appendChild(el("button", {
      class: "navitem" + (state.tab === key ? " active" : ""),
      text: label,
      onclick: () => { state.tab = key; renderNav(); renderMain(); },
    }));
  }
}

document.getElementById("new-project-btn").onclick = async () => {
  const name = prompt("Project name:");
  if (!name) return;
  const description = prompt("One-line description (optional):") || null;
  const project = await api("/projects", { method: "POST", body: JSON.stringify({ name, description }) });
  await loadProjects();
  state.currentProjectId = project.project_id;
  document.getElementById("project-select").value = project.project_id;
  renderMain();
};

// ---------- views ----------

const views = {};

views.overview = async (root, pid) => {
  const project = await api(`/projects/${pid}`);
  const analytics = await api(`/projects/${pid}/analytics/summary`);
  root.appendChild(el("h1", { text: project.name }));
  root.appendChild(el("p", { class: "subtle", text: project.description || "No description yet." }));

  const stats = el("div", { class: "grid-2" });
  stats.appendChild(statCard(analytics.total_snapshots, "context packages generated"));
  stats.appendChild(statCard(`${analytics.avg_reduction_pct}%`, "avg. token reduction vs. full memory"));
  root.appendChild(stats);

  root.appendChild(el("h2", { text: "Project" }));
  const card = el("div", { class: "card" });
  card.appendChild(kv("Status", project.status));
  card.appendChild(kv("Phase", project.current_phase || "—"));
  card.appendChild(kv("Repo", project.repo_path || "not linked"));
  card.appendChild(kv("Goals", project.goals || "—"));
  card.appendChild(kv("Created", fmtDate(project.created_at)));
  root.appendChild(card);
};

function statCard(num, label) {
  const s = el("div", { class: "stat" });
  s.appendChild(el("div", { class: "num", text: String(num) }));
  s.appendChild(el("div", { class: "lbl", text: label }));
  return s;
}
function kv(k, v) {
  const row = el("div", { class: "row", style: "margin-bottom:6px" });
  row.appendChild(el("span", { class: "meta", text: k + ": " }));
  row.appendChild(el("span", { text: v }));
  return row;
}

views.decisions = async (root, pid) => {
  root.appendChild(el("h1", { text: "Decisions" }));
  root.appendChild(el("p", { class: "subtle", text: "What's been decided, and why — the record that stops an AI session re-arguing a settled choice." }));
  root.appendChild(addForm([
    ["decision", "Decision (e.g. 'Use PostgreSQL')"],
    ["reason", "Reason (optional)"],
    ["alternatives_considered", "Alternatives considered (optional)"],
  ], async (values) => {
    await api(`/projects/${pid}/decisions`, { method: "POST", body: JSON.stringify(values) });
    renderMain();
  }));
  const items = await api(`/projects/${pid}/decisions`);
  root.appendChild(list(items, d => {
    const c = el("div", { class: "card" });
    c.appendChild(el("div", { class: "title", text: d.decision }));
    if (d.reason) c.appendChild(el("div", { class: "meta", text: d.reason }));
    c.appendChild(el("div", { class: "row", style: "margin-top:8px" }, [
      el("span", { class: "pill active", text: d.topic }),
      el("span", { class: "meta", text: fmtDate(d.decided_at) }),
    ]));
    return c;
  }));
};

views.tasks = async (root, pid) => {
  root.appendChild(el("h1", { text: "Tasks" }));
  root.appendChild(addForm([["title", "Task title"], ["description", "Description (optional)"]], async (values) => {
    await api(`/projects/${pid}/tasks`, { method: "POST", body: JSON.stringify(values) });
    renderMain();
  }));
  const items = await api(`/projects/${pid}/tasks`);
  root.appendChild(list(items, t => {
    const c = el("div", { class: "card" });
    c.appendChild(el("div", { class: "title", text: t.title }));
    if (t.description) c.appendChild(el("div", { class: "meta", text: t.description }));
    const row = el("div", { class: "row", style: "margin-top:8px" });
    row.appendChild(el("span", { class: "pill " + t.status, text: t.status }));
    for (const s of ["pending", "in_progress", "blocked", "done"]) {
      if (s === t.status) continue;
      row.appendChild(el("button", {
        class: "secondary", text: `→ ${s}`,
        onclick: async () => { await api(`/projects/${pid}/tasks/${t.id}/status`, { method: "POST", body: JSON.stringify({ status: s }) }); renderMain(); },
      }));
    }
    c.appendChild(row);
    return c;
  }));
};

views.bugs = async (root, pid) => {
  root.appendChild(el("h1", { text: "Bugs" }));
  root.appendChild(addForm([["title", "Bug title"], ["description", "Description (optional)"]], async (values) => {
    await api(`/projects/${pid}/bugs`, { method: "POST", body: JSON.stringify(values) });
    renderMain();
  }));
  const items = await api(`/projects/${pid}/bugs`);
  root.appendChild(list(items, b => {
    const c = el("div", { class: "card" });
    c.appendChild(el("div", { class: "title", text: b.title }));
    if (b.description) c.appendChild(el("div", { class: "meta", text: b.description }));
    const row = el("div", { class: "row", style: "margin-top:8px" }, [
      el("span", { class: "pill " + b.severity, text: b.severity }),
      el("span", { class: "pill " + b.status, text: b.status }),
    ]);
    if (b.status !== "fixed") {
      row.appendChild(el("button", {
        class: "secondary", text: "Mark fixed",
        onclick: async () => { await api(`/projects/${pid}/bugs/${b.id}/resolve?status=fixed`, { method: "POST" }); renderMain(); },
      }));
    }
    c.appendChild(row);
    return c;
  }));
};

views.requirements = async (root, pid) => {
  root.appendChild(el("h1", { text: "Requirements" }));
  root.appendChild(addForm([["content", "Requirement"]], async (values) => {
    await api(`/projects/${pid}/requirements`, { method: "POST", body: JSON.stringify(values) });
    renderMain();
  }));
  const items = await api(`/projects/${pid}/requirements`);
  root.appendChild(list(items, r => {
    const c = el("div", { class: "card" });
    c.appendChild(el("div", { class: "title", text: r.content }));
    c.appendChild(el("div", { class: "row", style: "margin-top:8px" }, [
      el("span", { class: "pill", text: r.kind }),
      el("span", { class: "pill", text: r.priority }),
      el("span", { class: "pill " + r.status, text: r.status }),
    ]));
    return c;
  }));
};

views.timeline = async (root, pid) => {
  root.appendChild(el("h1", { text: "Timeline" }));
  root.appendChild(el("p", { class: "subtle", text: "One chronological narrative across decisions, tasks, and bugs." }));
  const items = await api(`/projects/${pid}/timeline`);
  root.appendChild(list(items, e => {
    const c = el("div", { class: "card" });
    c.appendChild(el("div", { class: "label", text: e.event_type }));
    c.appendChild(el("div", { class: "title", text: e.title }));
    c.appendChild(el("div", { class: "meta", text: fmtDate(e.occurred_at) }));
    return c;
  }));
};

views.conversations = async (root, pid) => {
  root.appendChild(el("h1", { text: "Conversations" }));
  root.appendChild(el("p", { class: "subtle", text: "Paste a transcript to archive it and extract decisions/tasks/bugs/requirements from it." }));

  const form = el("div", { class: "card" });
  const providerSelect = el("select", {}, ["claude", "chatgpt", "gemini", "cursor", "other"].map(p => el("option", { value: p, text: p })));
  const textarea = el("textarea", { rows: "8", style: "width:100%", placeholder: "Paste the conversation transcript…" });
  const apiKeyInput = el("input", { type: "password", placeholder: "Anthropic API key (optional — enables LLM extraction)", style: "width:100%; margin-top:8px" });
  const status = el("div", { class: "meta", style: "margin-top:8px" });
  form.appendChild(el("div", { class: "row" }, [el("span", { class: "meta", text: "Provider:" }), providerSelect]));
  form.appendChild(el("div", { style: "margin-top:8px" }, textarea));
  form.appendChild(apiKeyInput);
  form.appendChild(el("div", { style: "margin-top:8px" }, el("button", {
    text: "Ingest & extract",
    onclick: async () => {
      status.textContent = "Extracting…";
      const result = await api(`/projects/${pid}/conversations`, {
        method: "POST",
        body: JSON.stringify({
          raw_text: textarea.value, provider: providerSelect.value,
          api_key: apiKeyInput.value || null,
        }),
      });
      const c = result.committed;
      status.textContent = `Done (${result.extraction_method}). Committed: ${c.decisions.length} decisions, ${c.tasks.length} tasks, ${c.bugs.length} bugs, ${c.requirements.length} requirements. Conflicts raised: ${result.conflicts_raised.length}.`;
      textarea.value = "";
    },
  })));
  form.appendChild(status);
  root.appendChild(form);

  root.appendChild(el("h2", { text: "History" }));
  const items = await api(`/projects/${pid}/conversations`);
  root.appendChild(list(items, c => {
    const card = el("div", { class: "card" });
    card.appendChild(el("div", { class: "title", text: c.title || `${c.provider} conversation` }));
    card.appendChild(el("div", { class: "meta", text: `~${c.token_count_est} tokens · ${fmtDate(c.created_at)}` }));
    return card;
  }));
};

views.conflicts = async (root, pid) => {
  root.appendChild(el("h1", { text: "Conflicts" }));
  root.appendChild(el("p", { class: "subtle", text: "A new decision contradicts an existing one on the same topic. Confirm, reject, or merge." }));
  const items = await api(`/projects/${pid}/conflicts`);
  root.appendChild(list(items, cf => {
    const proposed = JSON.parse(cf.proposed_content);
    const c = el("div", { class: "card" });
    c.appendChild(el("div", { class: "label", text: cf.entity_table }));
    c.appendChild(el("div", { class: "title", text: proposed.decision || proposed.title || proposed.content }));
    if (proposed.reason) c.appendChild(el("div", { class: "meta", text: proposed.reason }));
    const row = el("div", { class: "row", style: "margin-top:8px" });
    for (const [label, resolution] of [["Confirm (replace)", "confirm"], ["Reject", "reject"], ["Keep both", "merge"]]) {
      row.appendChild(el("button", {
        class: resolution === "confirm" ? "" : "secondary", text: label,
        onclick: async () => { await api(`/projects/${pid}/conflicts/${cf.id}/resolve`, { method: "POST", body: JSON.stringify({ resolution }) }); renderMain(); },
      }));
    }
    c.appendChild(row);
    return c;
  }), "No pending conflicts.");
};

views.files = async (root, pid) => {
  root.appendChild(el("h1", { text: "Codebase" }));
  const form = el("div", { class: "card row" });
  const pathInput = el("input", { placeholder: "/absolute/path/to/repo", style: "flex:1" });
  const statusEl = el("span", { class: "meta" });
  form.appendChild(pathInput);
  form.appendChild(el("button", {
    text: "Index repo",
    onclick: async () => {
      statusEl.textContent = "Indexing…";
      try {
        const r = await api(`/projects/${pid}/index-repo`, { method: "POST", body: JSON.stringify({ repo_path: pathInput.value }) });
        statusEl.textContent = `Indexed ${r.indexed_files} files.`;
        renderMain();
      } catch (e) { statusEl.textContent = "Failed: " + e.message; }
    },
  }));
  form.appendChild(statusEl);
  root.appendChild(form);

  const items = await api(`/projects/${pid}/files`);
  root.appendChild(list(items, f => {
    const c = el("div", { class: "card" });
    c.appendChild(el("div", { class: "title", text: f.relative_path }));
    c.appendChild(el("div", { class: "meta", text: f.summary || "" }));
    c.appendChild(el("span", { class: "pill", text: f.language }));
    return c;
  }), "No files indexed yet — point it at a local repo path above.");
};

views.generate = async (root, pid) => {
  root.appendChild(el("h1", { text: "Generate Context" }));
  root.appendChild(el("p", { class: "subtle", text: "Preview exactly what would be sent before it's copied anywhere." }));

  const requestInput = el("textarea", { rows: "3", style: "width:100%", placeholder: "e.g. Fix the JWT refresh bug" });
  const providerSelect = el("select", {}, ["generic", "claude", "chatgpt", "gemini"].map(p => el("option", { value: p, text: p })));
  const budgetInput = el("input", { type: "number", value: "3000", style: "width:100px" });
  const output = el("div");

  const form = el("div", { class: "card" });
  form.appendChild(requestInput);
  const row = el("div", { class: "row", style: "margin-top:8px" }, [
    el("span", { class: "meta", text: "Provider:" }), providerSelect,
    el("span", { class: "meta", text: "Token budget:" }), budgetInput,
    el("button", {
      text: "Generate preview",
      onclick: async () => {
        output.innerHTML = "";
        output.appendChild(el("p", { class: "meta", text: "Retrieving, ranking, budgeting…" }));
        const result = await api(`/projects/${pid}/context/generate`, {
          method: "POST",
          body: JSON.stringify({ request_text: requestInput.value, provider: providerSelect.value, token_budget: Number(budgetInput.value) }),
        });
        renderContextResult(output, result);
      },
    }),
  ]);
  form.appendChild(row);
  root.appendChild(form);
  root.appendChild(output);
};

function renderContextResult(output, result) {
  output.innerHTML = "";
  const stats = el("div", { class: "grid-2" });
  stats.appendChild(statCard(result.full_memory_token_est, "full memory tokens"));
  stats.appendChild(statCard(result.optimized_token_est, "sent to AI (this preview)"));
  output.appendChild(stats);

  const track = el("div", { class: "bar-track", style: "margin:10px 0" });
  const pct = Math.max(2, 100 - result.reduction_pct);
  track.appendChild(el("div", { class: "bar-fill", style: `width:${pct}%` }));
  output.appendChild(track);
  output.appendChild(el("p", { class: "meta", text: `${result.reduction_pct}% smaller than sending full memory · intent detected: ${result.intent} · ${result.included_count} items included, ${result.excluded_count} left out of budget` }));

  output.appendChild(el("h2", { text: "Context that would be sent" }));
  output.appendChild(el("pre", { class: "context-output", text: result.context_markdown }));
  output.appendChild(el("button", {
    class: "secondary", text: "Copy to clipboard",
    onclick: () => navigator.clipboard.writeText(result.context_markdown),
  }));
}

views.analytics = async (root, pid) => {
  root.appendChild(el("h1", { text: "Analytics" }));
  const summary = await api(`/projects/${pid}/analytics/summary`);
  const stats = el("div", { class: "grid-2" });
  stats.appendChild(statCard(summary.total_snapshots, "context packages generated"));
  stats.appendChild(statCard(`${summary.avg_reduction_pct}%`, "avg. token reduction"));
  root.appendChild(stats);
  const stats2 = el("div", { class: "grid-2", style: "margin-top:10px" });
  stats2.appendChild(statCard(summary.avg_full_tokens, "avg. full-memory tokens"));
  stats2.appendChild(statCard(summary.avg_optimized_tokens, "avg. optimized tokens"));
  root.appendChild(stats2);

  root.appendChild(el("h2", { text: "Recent snapshots" }));
  const snaps = await api(`/projects/${pid}/analytics/snapshots`);
  root.appendChild(list(snaps, s => {
    const c = el("div", { class: "card" });
    c.appendChild(el("div", { class: "title", text: s.request_text }));
    c.appendChild(el("div", { class: "meta", text: `${s.full_memory_token_est} → ${s.optimized_token_est} tokens (${s.reduction_pct}% reduction) · ${s.provider} · ${fmtDate(s.created_at)}` }));
    return c;
  }));
};

views.export = async (root, pid) => {
  root.appendChild(el("h1", { text: "Export / Import" }));
  root.appendChild(el("p", { class: "subtle", text: "A portable bundle for backups, migration, or moving between machines." }));
  const row = el("div", { class: "row" });
  row.appendChild(el("button", {
    text: "Download JSON bundle",
    onclick: async () => {
      const bundle = await api(`/projects/${pid}/export`);
      downloadFile(`${pid}.json`, JSON.stringify(bundle, null, 2));
    },
  }));
  row.appendChild(el("button", {
    class: "secondary", text: "Download Markdown summary",
    onclick: async () => {
      const { markdown } = await api(`/projects/${pid}/export/markdown`);
      downloadFile(`${pid}.md`, markdown);
    },
  }));
  root.appendChild(row);
};

function downloadFile(filename, content) {
  const blob = new Blob([content], { type: "text/plain" });
  const a = el("a", { href: URL.createObjectURL(blob), download: filename });
  document.body.appendChild(a);
  a.click();
  a.remove();
}

// ---------- shared widgets ----------

function addForm(fields, onSubmit) {
  const card = el("div", { class: "card" });
  const inputs = {};
  for (const [key, placeholder] of fields) {
    const input = el("input", { placeholder, style: "width:100%; margin-bottom:8px" });
    inputs[key] = input;
    card.appendChild(input);
  }
  card.appendChild(el("button", {
    text: "Add",
    onclick: async () => {
      const values = {};
      for (const [key] of fields) values[key] = inputs[key].value || null;
      if (!values[fields[0][0]]) return;
      await onSubmit(values);
      for (const [key] of fields) inputs[key].value = "";
    },
  }));
  return card;
}

function list(items, render, emptyText = "Nothing here yet.") {
  const wrap = el("div");
  if (!items || items.length === 0) {
    wrap.appendChild(el("div", { class: "empty", text: emptyText }));
    return wrap;
  }
  for (const item of items) wrap.appendChild(render(item));
  return wrap;
}

// ---------- boot ----------

async function renderMain() {
  const root = document.getElementById("main");
  root.innerHTML = "";
  if (!state.currentProjectId) {
    root.appendChild(el("h1", { text: "No project yet" }));
    root.appendChild(el("p", { class: "subtle", text: "Create a project to get started." }));
    return;
  }
  try {
    await views[state.tab](root, state.currentProjectId);
  } catch (e) {
    root.appendChild(el("div", { class: "empty", text: "Error: " + e.message }));
  }
}

(async function init() {
  renderNav();
  await loadProjects();
  renderMain();
})();
