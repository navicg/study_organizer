let token = localStorage.getItem("token") || "";
let currentUser = JSON.parse(localStorage.getItem("user")) || {};
let subjects = [];

// Quando a página carrega
window.onload = async () => {
  if (token && currentUser.name) {
    showDashboard();
    await loadSubjects();
    await loadTasks();
  }
};

// Mostrar dashboard
function showDashboard() {
  document.getElementById("auth").style.display = "none";
  document.getElementById("dashboard").style.display = "block";
  document.getElementById("userName").innerText = currentUser.name;
}

// CADASTRO
async function register() {
  const name = document.getElementById("regName").value.trim();
  const email = document.getElementById("regEmail").value.trim();
  const password = document.getElementById("regPassword").value;

  if (!name || !email || !password) {
    return alert("Preencha todos os campos!");
  }

  try {
    const res = await fetch("http://127.0.0.1:8000/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, email, password })
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail);
    }

    const data = await res.json();
    alert(`✅ Cadastrado: ${data.name}\nAgora faça login!`);
    
    // Limpa os campos
    document.getElementById("regName").value = "";
    document.getElementById("regEmail").value = "";
    document.getElementById("regPassword").value = "";
    
  } catch (error) {
    alert(`❌ Erro: ${error.message}`);
  }
}

// LOGIN
async function login() {
  const email = document.getElementById("loginEmail").value.trim();
  const password = document.getElementById("loginPassword").value;

  if (!email || !password) {
    return alert("Preencha email e senha!");
  }

  try {
    const form = new URLSearchParams();
    form.append("username", email);
    form.append("password", password);

    const res = await fetch("http://127.0.0.1:8000/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: form
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail);
    }

    const data = await res.json();
    token = data.access_token;
    localStorage.setItem("token", token);

    // Buscar dados do usuário
    const userRes = await fetch("http://127.0.0.1:8000/auth/me", {
      headers: { "Authorization": "Bearer " + token }
    });

    currentUser = await userRes.json();
    localStorage.setItem("user", JSON.stringify(currentUser));

    showDashboard();
    await loadSubjects();
    await loadTasks();
    
  } catch (error) {
    alert(`❌ Erro: ${error.message}`);
  }
}

// LOGOUT
function logout() {
  if (confirm("Tem certeza que deseja sair?")) {
    token = "";
    currentUser = {};
    subjects = [];
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    document.getElementById("auth").style.display = "flex";
    document.getElementById("dashboard").style.display = "none";
  }
}

// ADICIONAR MATÉRIA
async function addSubject() {
  const subjectName = document.getElementById("subjectName").value.trim();
  
  if (!subjectName) {
    return alert("Digite o nome da matéria!");
  }

  try {
    const res = await fetch("http://127.0.0.1:8000/study/subjects/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": "Bearer " + token
      },
      body: JSON.stringify({ name: subjectName })
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail);
    }

    // Limpa o campo e recarrega a lista
    document.getElementById("subjectName").value = "";
    await loadSubjects();
    
    alert(`✅ Matéria "${subjectName}" criada!`);
    
  } catch (error) {
    alert(`❌ Erro: ${error.message}`);
  }
}

// CARREGAR MATÉRIAS
async function loadSubjects() {
  try {
    const res = await fetch("http://127.0.0.1:8000/study/subjects/", {
      headers: { "Authorization": "Bearer " + token }
    });

    if (!res.ok) return;

    subjects = await res.json();
    const select = document.getElementById("subjectList");
    
    // Salva seleção atual
    const currentSelection = select.value;
    
    // Limpa e recria opções
    select.innerHTML = '<option value="">Selecione uma matéria...</option>';
    
    subjects.forEach(subject => {
      const option = document.createElement("option");
      option.value = subject.id;
      option.textContent = subject.name;
      select.appendChild(option);
    });
    
    // Restaura seleção se possível
    if (currentSelection) {
      select.value = currentSelection;
    }
    
  } catch (error) {
    console.error("Erro ao carregar matérias:", error);
  }
}

// ADICIONAR TAREFA
async function addTask() {
  const subjectSelect = document.getElementById("subjectList");
  const subjectId = subjectSelect.value;
  const title = document.getElementById("taskTitle").value.trim();
  
  if (!subjectId) {
    return alert("Selecione uma matéria!");
  }
  if (!title) {
    return alert("Digite o título da tarefa!");
  }

  try {
    const res = await fetch("http://127.0.0.1:8000/study/tasks/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": "Bearer " + token
      },
      body: JSON.stringify({
        title: title,
        description: document.getElementById("taskDescription").value.trim() || null,
        subject_id: subjectId
      })
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail);
    }

    // Limpa inputs
    document.getElementById("taskTitle").value = "";
    document.getElementById("taskDescription").value = "";
    
    // Recarrega tarefas
    await loadTasks();
    
    alert("✅ Tarefa criada com sucesso!");
    
  } catch (error) {
    alert(`❌ Erro: ${error.message}`);
  }
}

// CARREGAR TAREFAS
async function loadTasks() {
  try {
    const res = await fetch("http://127.0.0.1:8000/study/tasks/", {
      headers: { "Authorization": "Bearer " + token }
    });

    if (!res.ok) return;

    const tasks = await res.json();
    const taskList = document.getElementById("taskList");
    const taskEmpty = document.getElementById("taskEmpty");
    
    if (tasks.length === 0) {
      taskList.innerHTML = "";
      taskEmpty.style.display = "block";
      return;
    }
    
    taskEmpty.style.display = "none";
    taskList.innerHTML = "";
    
    // Cria lista de tarefas com botões de ação
    tasks.forEach(task => {
      const subject = subjects.find(s => s.id === task.subject_id);
      const subjectName = subject ? subject.name : "Matéria desconhecida";
      
      const taskItem = document.createElement("div");
      taskItem.className = `task-item ${task.completed ? 'completed' : ''}`;
      
      taskItem.innerHTML = `
        <div class="task-main">
          <span class="task-title">
            <strong>${subjectName}:</strong> ${task.title}
            ${task.completed ? ' <span class="badge">✓ Concluída</span>' : ''}
          </span>
          ${task.description ? `<span class="task-desc">${task.description}</span>` : ''}
        </div>
        <div class="task-meta">
          <span class="task-date">${formatDate(task.created_at)}</span>
          <div class="task-actions">
            <button class="btn-complete" onclick="toggleTask('${task.id}', ${!task.completed})">
              ${task.completed ? '↻ Refazer' : '✓ Concluir'}
            </button>
            <button class="btn-delete" onclick="deleteTask('${task.id}')">🗑️ Excluir</button>
          </div>
        </div>
      `;
      
      taskList.appendChild(taskItem);
    });
    
  } catch (error) {
    console.error("Erro ao carregar tarefas:", error);
  }
}

// MARCAR/DESMARCAR TAREFA COMO CONCLUÍDA
async function toggleTask(taskId, completed) {
  try {
    const res = await fetch(`http://127.0.0.1:8000/study/tasks/${taskId}`, {
      method: "PATCH",
      headers: {
        "Content-Type": "application/json",
        "Authorization": "Bearer " + token
      },
      body: JSON.stringify({
        completed: completed
      })
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail);
    }

    // Recarrega a lista para mostrar a mudança
    await loadTasks();
    
    const status = completed ? "concluída" : "reaberta";
    alert(`✅ Tarefa ${status} com sucesso!`);
    
  } catch (error) {
    alert(`❌ Erro: ${error.message}`);
  }
}

// EXCLUIR TAREFA
async function deleteTask(taskId) {
  if (!confirm("Tem certeza que deseja excluir esta tarefa?\nEsta ação não pode ser desfeita.")) {
    return;
  }

  try {
    const res = await fetch(`http://127.0.0.1:8000/study/tasks/${taskId}`, {
      method: "DELETE",
      headers: {
        "Authorization": "Bearer " + token
      }
    });

    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail);
    }

    await loadTasks();
    alert("✅ Tarefa excluída com sucesso!");
    
  } catch (error) {
    alert(`❌ Erro: ${error.message}`);
  }
}

// FORMATAR DATA
function formatDate(dateString) {
  const date = new Date(dateString);
  return date.toLocaleDateString('pt-BR', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  });
}