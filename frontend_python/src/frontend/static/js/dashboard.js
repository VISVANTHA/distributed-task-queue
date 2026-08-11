(() => {
  const state = {
    backendUrl: "http://127.0.0.1:18000",
    selectedTaskId: null,
    connected: false,
  };

  const el = (id) => document.getElementById(id);

  async function fetchJson(url, options) {
    const response = await fetch(url, options);
    const text = await response.text();
    let data = null;
    try {
      data = text ? JSON.parse(text) : null;
    } catch (_) {
      data = { detail: text };
    }
    if (!response.ok) {
      const detail = (data && (data.detail || data.error)) || "Request failed";
      throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
    }
    return data;
  }

  async function backend(path, options) {
    try {
      return await fetchJson(`${state.backendUrl}${path}`, options);
    } catch (err) {
      // Fall back to frontend proxy if direct backend call fails (CORS/network)
      return fetchJson(`/api/proxy${path}`, options);
    }
  }

  function setPill(node, text, cls) {
    node.textContent = text;
    node.className = `pill ${cls || ""}`.trim();
  }

  function badgeClass(status) {
    const key = String(status || "").toLowerCase();
    return `badge ${key}`;
  }

  function showMessage(text, isError) {
    const node = el("formMessage");
    node.textContent = text || "";
    node.className = `message ${isError ? "error" : "ok"}`.trim();
  }

  async function loadVersion() {
    const version = await fetchJson("/api/version");
    state.backendUrl = version.backend_url || state.backendUrl;
    el("feVersion").textContent = `${version.frontend_python}.x`;
    el("beVersion").textContent = `${version.backend_python}.x`;
    el("branchName").textContent = version.branch;
  }

  async function refresh() {
    try {
      const [health, queue, workers, tasks, activity] = await Promise.all([
        backend("/health"),
        backend("/queue/status"),
        backend("/workers"),
        backend("/tasks"),
        backend("/activity"),
      ]);

      state.connected = true;
      setPill(el("appStatus"), "Status: Running", "ok");
      setPill(el("backendStatus"), "Backend Connected", "ok");
      setPill(
        el("queuePill"),
        `Queue: ${queue.pending} pending / ${queue.running} running`,
        "ok"
      );

      el("statPending").textContent = queue.pending;
      el("statRunning").textContent = queue.running;
      el("statCompleted").textContent = queue.completed;
      el("statFailed").textContent = queue.failed;
      el("statWorkers").textContent = queue.workers_available;

      const workerList = el("workerList");
      workerList.innerHTML = "";
      (workers.workers || []).forEach((worker) => {
        const row = document.createElement("div");
        row.className = "worker";
        row.innerHTML = `
          <div><strong>${worker.name}</strong></div>
          <div>
            <span class="badge">${worker.status_label}</span>
            <span class="${badgeClass(worker.state)}">${worker.state}</span>
          </div>`;
        workerList.appendChild(row);
      });

      const tbody = el("taskTableBody");
      tbody.innerHTML = "";
      (tasks.tasks || []).forEach((task) => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
          <td>${task.id.slice(0, 8)}</td>
          <td>${task.name}</td>
          <td><span class="${badgeClass(task.status)}">${task.status}</span></td>
          <td>${task.worker || "—"}</td>
          <td>${task.created || "—"}</td>
          <td>${task.completed || "—"}</td>`;
        tr.addEventListener("click", () => showTask(task));
        tbody.appendChild(tr);
        if (state.selectedTaskId === task.id) {
          showTask(task);
        }
      });

      const log = el("activityLog");
      log.innerHTML = "";
      (activity.activity || []).forEach((item) => {
        const li = document.createElement("li");
        li.textContent = `${item.timestamp} — ${item.message}`;
        log.appendChild(li);
      });
    } catch (err) {
      state.connected = false;
      setPill(el("appStatus"), "Status: Degraded", "warn");
      setPill(el("backendStatus"), "Backend unavailable", "err");
      setPill(el("queuePill"), "Queue: unavailable", "err");
      showMessage("Backend unavailable", true);
    }
  }

  function showTask(task) {
    state.selectedTaskId = task.id;
    el("taskDetails").textContent = JSON.stringify(
      {
        id: task.id,
        name: task.name,
        payload: task.payload,
        status: task.status,
        worker: task.worker,
        started: task.started,
        completed: task.completed,
        result: task.result,
        error: task.error,
      },
      null,
      2
    );
  }

  el("taskForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    showMessage("");
    let payload;
    try {
      payload = JSON.parse(el("taskPayload").value || "{}");
    } catch (_) {
      showMessage("Invalid task payload", true);
      return;
    }

    try {
      const created = await backend("/tasks", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: el("taskName").value,
          type: el("taskType").value,
          payload,
          priority: el("taskPriority").value,
        }),
      });
      showMessage(`Task submitted: ${created.id}`, false);
      state.selectedTaskId = created.id;
      await refresh();
    } catch (err) {
      const msg = String(err.message || err);
      if (msg.toLowerCase().includes("unavailable")) {
        showMessage("Backend unavailable", true);
      } else if (msg.toLowerCase().includes("payload")) {
        showMessage("Invalid task payload", true);
      } else {
        showMessage("Task submission failed", true);
      }
    }
  });

  async function boot() {
    try {
      await loadVersion();
    } catch (_) {
      // version endpoint local — ignore
    }
    await refresh();
    setInterval(refresh, 1500);
  }

  boot();
})();
