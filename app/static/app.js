// Мини-админка: «голый» fetch к REST (/auth/login) и GraphQL (/graphql/).
const $ = (id) => document.getElementById(id);
const TOKEN_KEY = "vault_token";

function showMessage(text) { $("message").textContent = text || ""; }

function setLoggedIn(on) {
  $("login-block").classList.toggle("hidden", on);
  $("admin-block").classList.toggle("hidden", !on);
}

// POST JSON к REST-эндпоинту
async function api(path, body) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
  return data;
}

// POST GraphQL-запроса с Bearer-токеном. Слэш в конце нужен из-за app.mount.
async function gql(query, variables = {}) {
  const token = localStorage.getItem(TOKEN_KEY);
  const res = await fetch("/graphql/", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({ query, variables }),
  });
  const data = await res.json();
  if (data.errors && data.errors.length) throw new Error(data.errors[0].message);
  return data.data;
}

async function loadClients() {
  const data = await gql("{ clients { id clientId name isConfidential createdAt } }");
  const body = $("clients-body");
  body.replaceChildren();
  for (const c of data.clients) {
    const tr = document.createElement("tr");
    // textContent (не innerHTML) — защита от XSS через имя клиента
    for (const value of [c.id, c.clientId, c.name, c.isConfidential ? "да" : "нет", c.createdAt]) {
      const td = document.createElement("td");
      td.textContent = value;
      tr.appendChild(td);
    }
    body.appendChild(tr);
  }
}

async function enterAdmin() {
  try {
    await loadClients();
    setLoggedIn(true);
    showMessage("");
  } catch (err) {
    logout();
    showMessage(err.message);
  }
}

function logout() {
  localStorage.removeItem(TOKEN_KEY);
  setLoggedIn(false);
}

$("login-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    const { access_token } = await api("/auth/login", {
      email: $("email").value,
      password: $("password").value,
    });
    localStorage.setItem(TOKEN_KEY, access_token);
    $("password").value = "";
    await enterAdmin();
  } catch (err) {
    showMessage(err.message);
  }
});

$("client-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  try {
    await gql(
      "mutation($name: String!, $c: Boolean) { createClient(name: $name, isConfidential: $c) { id } }",
      { name: $("client-name").value, c: $("client-confidential").checked },
    );
    $("client-name").value = "";
    await loadClients();
    showMessage("");
  } catch (err) {
    showMessage(err.message);
  }
});

$("logout").addEventListener("click", logout);

if (localStorage.getItem(TOKEN_KEY)) enterAdmin();
