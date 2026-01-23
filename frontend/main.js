const API_URL = "http://127.0.0.1:8000";
let token = localStorage.getItem("token") || "";
let currentUser = JSON.parse(localStorage.getItem("user")) || {};
let subjects = [], tasks = [], currentFilter = 'all';

window.onload = async () => {
  updateCurrentDate();
  if (token && currentUser.name) {
    showDashboard();
    await loadSubjects();
    await loadTasks();
  }
};

function updateCurrentDate() {
  const dateElement = document.getElementById('currentDate');
  if (dateElement) {
    const options = { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', timeZone: 'America/Sao_Paulo' };
    dateElement.textContent = new Date().toLocaleDateString('pt-BR', options);
  }
}

function formatDate(dateString) {
  const options = { timeZone: 'America/Sao_Paulo', day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' };
  return new Date(dateString).toLocaleDateString('pt-BR', options);
}

function setActiveTab(activeForm, inactiveForm, tabIndex) {
  document.getElementById(activeForm).style.display = 'block';
  document.getElementById(inactiveForm).style.display = 'none';
  document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
  document.querySelectorAll('.tab-btn')[tabIndex].classList.add('active');
}

function showLogin() { setActiveTab('loginForm', 'registerForm', 0); }
function showRegister() { setActiveTab('registerForm', 'loginForm', 1); }

function showDashboard() {
  document.getElementById("auth").style.display = "none";
  document.getElementById("dashboard").style.display = "block";
  document.getElementById("userName").textContent = currentUser.name.split(' ')[0];
  updateCurrentDate();
}

async function login() {
  const email = document.getElementById("loginEmail").value.trim();
  const password = document.getElementById("loginPassword").value;
  if (!email || !password) return alert("Preencha email e senha!");

  try {
    const form = new URLSearchParams({ username: email, password });
    const res = await fetch(`${API_URL}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: form
    });
    if (!res.ok) throw new Error((await res.json()).detail);
    
    const data = await res.json();
    token = data.access_token;
    localStorage.setItem("token", token);

    const userRes = await fetch(`${API_URL}/auth/me`, {
      headers: { "Authorization": "Bearer " + token }
    });
    currentUser = await userRes.json();
    localStorage.setItem("user", JSON.stringify(currentUser));

    showDashboard();
    await loadSubjects();
    await loadTasks();
  } catch (error) {
    alert(`Erro: ${error.message}`);
  }
}

async function register() {
  const name = document.getElementById("regName").value.trim();
  const email = document.getElementById("regEmail").value.trim();
  const password = document.getElementById("regPassword").value;
  if (!name || !email || !password) return alert("Preencha todos os campos!");

  try {
    const res = await fetch(`${API_URL}/auth/register`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, email, password })
    });
    if (!res.ok) throw new Error((await res.json()).detail);
    alert("Cadastro realizado! Faça login.");
    showLogin();
  } catch (error) {
    alert(`Erro: ${error.message}`);
  }
}

function logout() {
  if (confirm("Tem certeza que deseja sair?")) {
    token = ""; currentUser = {}; localStorage.clear(); location.reload();
  }
}

async function addSubject() {
  const subjectName = document.getElementById("subjectName").value.trim();
  if (!subjectName) return alert("Digite o nome da matéria!");

  try {
    const res = await fetch(`${API_URL}/study/subjects/`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Authorization": "Bearer " + token },
      body: JSON.stringify({ name: subjectName })
    });
    if (!res.ok) throw new Error((await res.json()).detail);
    document.getElementById("subjectName").value = "";
    await loadSubjects();
    alert("Matéria adicionada!");
  } catch (error) {
    alert(`Erro: ${error.message}`);
  }
}

async function loadSubjects() {
  try {
    const res = await fetch(`${API_URL}/study/subjects/`, {
      headers: { "Authorization": "Bearer " + token }
    });
    if (!res.ok) return;
    
    subjects = await res.json();
    const select = document.getElementById("subjectList");
    select.innerHTML = '<option value="">Selecione uma matéria...</option>';
    subjects.forEach(subject => {
      const option = document.createElement("option");
      option.value = subject.id;
      option.textContent = subject.name;
      select.appendChild(option);
    });
    document.getElementById('subjectCount').textContent = subjects.length;
  } catch (error) {
    console.error("Erro ao carregar matérias:", error);
  }
}

async function addTask() {
  const subjectId = document.getElementById("subjectList").value;
  const title = document.getElementById("taskTitle").value.trim();
  const description = document.getElementById("taskDescription").value.trim();
  if (!subjectId) return alert("Selecione uma matéria!");
  if (!title) return alert("Digite o título da tarefa!");

  try {
    const res = await fetch(`${API_URL}/study/tasks/`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Authorization": "Bearer " + token },
      body: JSON.stringify({ title, description: description || null, subject_id: subjectId })
    });
    if (!res.ok) throw new Error((await res.json()).detail);
    
    document.getElementById("taskTitle").value = "";
    document.getElementById("taskDescription").value = "";
    await loadTasks();
    alert("Tarefa adicionada!");
  } catch (error) {
    alert(`Erro: ${error.message}`);
  }
}

async function loadTasks() {
  try {
    const res = await fetch(`${API_URL}/study/tasks/`, {
      headers: { "Authorization": "Bearer " + token }
    });
    if (!res.ok) return;
    
    tasks = await res.json();
    updateStats();
    renderTasks();
  } catch (error) {
    console.error("Erro ao carregar tarefas:", error);
  }
}

function updateStats() {
  const total = tasks.length;
  const completed = tasks.filter(task => task.completed).length;
  const pending = total - completed;
  
  document.getElementById('totalTasks').textContent = total;
  document.getElementById('completedTasks').textContent = completed;
  document.getElementById('pendingTasks').textContent = pending;
}

function renderTasks() {
  const taskList = document.getElementById("taskList");
  const noTasks = document.getElementById("noTasks");
  
  let filteredTasks = tasks;
  if (currentFilter === 'pending') filteredTasks = tasks.filter(task => !task.completed);
  else if (currentFilter === 'completed') filteredTasks = tasks.filter(task => task.completed);
  
  if (filteredTasks.length === 0) {
    taskList.innerHTML = "";
    noTasks.style.display = "block";
    return;
  }
  
  noTasks.style.display = "none";
  taskList.innerHTML = "";
  
  filteredTasks.sort((a, b) => new Date(b.created_at) - new Date(a.created_at));
  
  filteredTasks.forEach(task => {
    const subject = subjects.find(s => s.id === task.subject_id);
    const subjectName = subject ? subject.name : "Sem matéria";
    
    const taskItem = document.createElement("div");
    taskItem.className = `task-item ${task.completed ? 'completed' : ''}`;
    
    taskItem.innerHTML = `
      <div class="task-header">
        <h4>${task.title}</h4>
        <span class="task-subject">${subjectName}</span>
      </div>
      ${task.description ? `<p>${task.description}</p>` : ''}
      <div class="task-meta">
        <small>${formatDate(task.created_at)}</small>
        <div class="task-actions">
          <button class="complete-btn" onclick="toggleTask('${task.id}', ${!task.completed})">
            <i class="bi ${task.completed ? 'bi-arrow-counterclockwise' : 'bi-check'}"></i>
            ${task.completed ? 'Refazer' : 'Concluir'}
          </button>
          <button class="delete-btn" onclick="deleteTask('${task.id}')">
            <i class="bi bi-trash"></i> Excluir
          </button>
        </div>
      </div>
    `;
    
    taskList.appendChild(taskItem);
  });
}

function filterTasks(filter) {
  currentFilter = filter;
  document.querySelectorAll('.filter-btn').forEach(btn => btn.classList.remove('active'));
  event.target.classList.add('active');
  renderTasks();
}

async function toggleTask(taskId, completed) {
  try {
    const res = await fetch(`${API_URL}/study/tasks/${taskId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json", "Authorization": "Bearer " + token },
      body: JSON.stringify({ completed })
    });
    if (!res.ok) throw new Error('Erro ao atualizar tarefa');
    
    const taskIndex = tasks.findIndex(t => t.id === taskId);
    if (taskIndex !== -1) {
      tasks[taskIndex].completed = completed;
      updateStats();
      renderTasks();
    }
  } catch (error) {
    alert(`Erro: ${error.message}`);
  }
}

async function deleteTask(taskId) {
  if (!confirm("Excluir esta tarefa?")) return;

  try {
    const res = await fetch(`${API_URL}/study/tasks/${taskId}`, {
      method: "DELETE",
      headers: { "Authorization": "Bearer " + token }
    });
    if (!res.ok) throw new Error('Erro ao excluir tarefa');
    
    tasks = tasks.filter(t => t.id !== taskId);
    updateStats();
    renderTasks();
  } catch (error) {
    alert(`Erro: ${error.message}`);
  }
}