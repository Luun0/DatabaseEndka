const API = "http://127.0.0.1:8000";

let token = localStorage.getItem("token") || null;

function setAuthUI(statusText, chipText) {
  const st = document.getElementById("authStatus");
  const chip = document.getElementById("authChip");
  if (st) st.textContent = statusText;
  if (chip) chip.textContent = chipText;
}

function safeJson(res) {
  return res.json().catch(() => ({}));
}

async function register() {
  const email = document.getElementById("email").value.trim();
  const password = document.getElementById("password").value;
  const fullName = document.getElementById("fullName").value.trim();

  if (!email || !password || !fullName) {
    alert("Fill email + fullName + password");
    return;
  }

  const res = await fetch(`${API}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password, fullName })
  });

  if (!res.ok) {
    const err = await safeJson(res);
    alert("Register error:\n" + JSON.stringify(err, null, 2));
    return;
  }

  alert("Registered  Now login");
}

async function login() {
  const email = document.getElementById("email").value.trim();
  const password = document.getElementById("password").value;

  if (!email || !password) {
    alert("Fill email + password");
    return;
  }

  const res = await fetch(`${API}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password })
  });

  if (!res.ok) {
    const err = await safeJson(res);
    alert("Login error:\n" + JSON.stringify(err, null, 2));
    return;
  }

  const data = await safeJson(res);

  token = data.token || data.access_token || data.jwt || null;

  if (!token) {
    alert("Login success, but token not found in response:\n" + JSON.stringify(data, null, 2));
    setAuthUI("Logged in (no token saved)", "Logged in");
    return;
  }

  localStorage.setItem("token", token);
  setAuthUI("Logged in ", "Logged in");
  alert("Logged in ");
}

function logout() {
  token = null;
  localStorage.removeItem("token");
  setAuthUI("Logged out", "Not logged in");
}

function authHeaders() {
  const h = { "Content-Type": "application/json" };
  if (token) h["Authorization"] = `Bearer ${token}`;
  return h;
}

async function createProject() {
  const name = document.getElementById("projectName").value.trim();
  if (!name) {
    alert("Project name required");
    return;
  }

  const res = await fetch(`${API}/projects`, {
    method: "POST",
    headers: authHeaders(),
    body: JSON.stringify({ name })
  });

  if (!res.ok) {
    const err = await safeJson(res);
    alert("Create project error:\n" + JSON.stringify(err, null, 2));
    return;
  }

  document.getElementById("projectName").value = "";
  await loadProjects();
}

async function loadProjects() {
  const res = await fetch(`${API}/projects`, {
    method: "GET",
    headers: authHeaders()
  });

  if (!res.ok) {
    const err = await safeJson(res);
    alert("Load projects error:\n" + JSON.stringify(err, null, 2));
    return;
  }

  const data = await safeJson(res);

  const list = document.getElementById("projects");
  list.innerHTML = "";

  if (!Array.isArray(data) || data.length === 0) {
    list.innerHTML = `<div class="hint">No projects yet. Create one 👆</div>`;
    return;
  }

  data.forEach(p => {
    const item = document.createElement("div");
    item.className = "item";

    const left = document.createElement("div");
    left.innerHTML = `<div class="name">${p.name ?? "Unnamed"}</div>
                      <div class="meta">id: ${p._id ?? p.id ?? "?"}</div>`;

    item.appendChild(left);
    list.appendChild(item);
  });
}

// Init UI
if (token) {
  setAuthUI("Logged in  (token saved)", "Logged in");
} else {
  setAuthUI("Ready", "Not logged in");
}

loadProjects();