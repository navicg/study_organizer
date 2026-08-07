const urlApiConfigurada = window.CONFIGURACAO?.URL_API?.trim().replace(/\/$/, "");
const frontendEmDesenvolvimento = ["5500", "5501"].includes(window.location.port);
const URL_API = urlApiConfigurada || (
  frontendEmDesenvolvimento
    ? `${window.location.protocol}//${window.location.hostname}:8000`
    : window.location.origin
);

let usuarioAtual = {};
let materias = [];
let tarefas = [];
let filtroAtual = "todas";
let avisoSessaoExibido = false;
let resolverModal = null;
let elementoFocoAnterior = null;

const modalSistema = document.getElementById("modalSistema");
const iconeModal = document.getElementById("iconeModal");
const tituloModal = document.getElementById("tituloModal");
const mensagemModal = document.getElementById("mensagemModal");
const botaoCancelarModal = document.getElementById("botaoCancelarModal");
const botaoConfirmarModal = document.getElementById("botaoConfirmarModal");

class ErroSessaoExpirada extends Error {}

window.onload = inicializar;

botaoCancelarModal.addEventListener("click", () => concluirModal(false));
botaoConfirmarModal.addEventListener("click", () => concluirModal(true));
modalSistema.addEventListener("click", evento => {
  if (evento.target === modalSistema) concluirModal(false);
});
document.addEventListener("keydown", evento => {
  if (evento.key === "Escape" && modalSistema.classList.contains("aberto")) {
    concluirModal(false);
  }
});

function abrirModal(mensagem, opcoes = {}) {
  const {
    titulo = "Study Organizer",
    tipo = "informacao",
    confirmacao = false
  } = opcoes;
  const icones = {
    informacao: "bi-info-circle",
    aviso: "bi-exclamation-circle",
    erro: "bi-exclamation-triangle",
    sucesso: "bi-check-circle",
    confirmacao: "bi-question-circle"
  };

  elementoFocoAnterior = document.activeElement;
  tituloModal.textContent = titulo;
  mensagemModal.textContent = mensagem;
  iconeModal.className = `icone-modal ${tipo}`;
  iconeModal.firstElementChild.className = `bi ${icones[tipo] || icones.informacao}`;
  botaoCancelarModal.style.display = confirmacao ? "inline-flex" : "none";
  botaoConfirmarModal.textContent = confirmacao ? "Confirmar" : "OK";
  modalSistema.classList.add("aberto");
  modalSistema.setAttribute("aria-hidden", "false");
  document.body.classList.add("modal-aberto");
  document.querySelector("main").inert = true;
  window.setTimeout(() => botaoConfirmarModal.focus(), 0);

  return new Promise(resolve => {
    resolverModal = resolve;
  });
}

function concluirModal(resultado) {
  if (!resolverModal) return;

  modalSistema.classList.remove("aberto");
  modalSistema.setAttribute("aria-hidden", "true");
  document.body.classList.remove("modal-aberto");
  document.querySelector("main").inert = false;
  const resolver = resolverModal;
  resolverModal = null;
  resolver(resultado);

  if (elementoFocoAnterior instanceof HTMLElement) {
    elementoFocoAnterior.focus();
  }
}

function mostrarAviso(mensagem, tipo = "informacao") {
  return abrirModal(mensagem, { tipo });
}

function confirmarAcao(mensagem) {
  return abrirModal(mensagem, { tipo: "confirmacao", confirmacao: true });
}

async function inicializar() {
  atualizarDataAtual();
  removerDadosLegados();
  await validarSessao();
}

function removerDadosLegados() {
  localStorage.removeItem("token");
  localStorage.removeItem("user");
}

async function validarSessao() {
  try {
    const resposta = await requisicaoApi("/auth/me", {}, false);
    if (!resposta.ok) {
      mostrarAutenticacao();
      return;
    }

    usuarioAtual = await resposta.json();
    mostrarPainel();
    await carregarMaterias();
    await carregarTarefas();
  } catch (erro) {
    console.error("Não foi possível validar a sessão:", erro);
    mostrarAutenticacao();
  }
}

async function requisicaoApi(caminho, opcoes = {}, tratarNaoAutorizado = true) {
  const resposta = await fetch(`${URL_API}${caminho}`, {
    ...opcoes,
    credentials: "include"
  });

  if (resposta.status === 401 && tratarNaoAutorizado) {
    encerrarSessaoLocal();
    if (!avisoSessaoExibido) {
      avisoSessaoExibido = true;
      await mostrarAviso("Sua sessão expirou. Entre novamente.", "aviso");
    }
    throw new ErroSessaoExpirada("Sessão expirada");
  }

  return resposta;
}

async function obterMensagemErro(resposta) {
  try {
    const dados = await resposta.json();
    if (typeof dados.detail === "string") return dados.detail;
    if (Array.isArray(dados.detail)) {
      return dados.detail.map(item => item.msg).join("; ");
    }
  } catch (erro) {
    console.error("Não foi possível ler a resposta de erro:", erro);
  }
  return "Não foi possível concluir a operação";
}

function atualizarDataAtual() {
  const elementoData = document.getElementById("dataAtual");
  if (elementoData) {
    const opcoes = {
      weekday: "long",
      day: "numeric",
      month: "long",
      year: "numeric",
      timeZone: "America/Sao_Paulo"
    };
    elementoData.textContent = new Date().toLocaleDateString("pt-BR", opcoes);
  }
}

function formatarData(dataTexto) {
  const opcoes = {
    timeZone: "America/Sao_Paulo",
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit"
  };
  return converterDataUtc(dataTexto).toLocaleDateString("pt-BR", opcoes);
}

function converterDataUtc(dataTexto) {
  const texto = String(dataTexto);
  const possuiFuso = /(?:Z|[+-]\d{2}:?\d{2})$/i.test(texto);
  return new Date(possuiFuso ? texto : `${texto}Z`);
}

function definirAbaAtiva(formularioAtivo, formularioInativo, indiceAba) {
  document.getElementById(formularioAtivo).style.display = "block";
  document.getElementById(formularioInativo).style.display = "none";
  document.querySelectorAll(".botao-aba").forEach(botao => {
    botao.classList.remove("ativo");
    botao.setAttribute("aria-selected", "false");
  });
  const abaAtiva = document.querySelectorAll(".botao-aba")[indiceAba];
  abaAtiva.classList.add("ativo");
  abaAtiva.setAttribute("aria-selected", "true");
}

function mostrarLogin() {
  definirAbaAtiva("formularioLogin", "formularioCadastro", 0);
}

function mostrarCadastro() {
  definirAbaAtiva("formularioCadastro", "formularioLogin", 1);
}

function mostrarAutenticacao() {
  document.getElementById("painel").style.display = "none";
  document.getElementById("autenticacao").style.display = "grid";
  document.body.classList.remove("painel-ativo");
  mostrarLogin();
}

function mostrarPainel() {
  document.getElementById("autenticacao").style.display = "none";
  document.getElementById("painel").style.display = "block";
  document.body.classList.add("painel-ativo");
  document.getElementById("nomeUsuario").textContent = usuarioAtual.name.split(" ")[0];
  atualizarDataAtual();
}

function encerrarSessaoLocal() {
  usuarioAtual = {};
  materias = [];
  tarefas = [];
  filtroAtual = "todas";
  atualizarEstatisticas();
  document.getElementById("quantidadeMaterias").textContent = "0";
  document.getElementById("listaTarefas").replaceChildren();
  document.getElementById("semTarefas").style.display = "block";
  mostrarAutenticacao();
}

async function entrar() {
  const email = document.getElementById("emailLogin").value.trim();
  const senha = document.getElementById("senhaLogin").value;
  if (!email || !senha) return mostrarAviso("Preencha email e senha!", "aviso");

  try {
    const formulario = new URLSearchParams({ username: email, password: senha });
    const resposta = await requisicaoApi("/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: formulario
    }, false);
    if (!resposta.ok) throw new Error(await obterMensagemErro(resposta));

    const respostaUsuario = await requisicaoApi("/auth/me", {}, false);
    if (!respostaUsuario.ok) throw new Error("Não foi possível iniciar a sessão");

    usuarioAtual = await respostaUsuario.json();
    avisoSessaoExibido = false;
    mostrarPainel();
    await carregarMaterias();
    await carregarTarefas();
  } catch (erro) {
    await mostrarAviso(`Erro: ${erro.message}`, "erro");
  }
}

async function cadastrar() {
  const nome = document.getElementById("nomeCadastro").value.trim();
  const email = document.getElementById("emailCadastro").value.trim();
  const senha = document.getElementById("senhaCadastro").value;
  if (!nome || !email || !senha) return mostrarAviso("Preencha todos os campos!", "aviso");

  try {
    const resposta = await requisicaoApi("/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: nome, email, password: senha })
    }, false);
    if (!resposta.ok) throw new Error(await obterMensagemErro(resposta));
    await mostrarAviso("Cadastro realizado! Faça login.", "sucesso");
    mostrarLogin();
  } catch (erro) {
    await mostrarAviso(`Erro: ${erro.message}`, "erro");
  }
}

async function sair() {
  if (!(await confirmarAcao("Tem certeza que deseja sair?"))) return;

  try {
    await requisicaoApi("/auth/logout", { method: "POST" }, false);
  } catch (erro) {
    console.error("Não foi possível encerrar a sessão no servidor:", erro);
  } finally {
    encerrarSessaoLocal();
  }
}

async function adicionarMateria() {
  const nomeMateria = document.getElementById("nomeMateria").value.trim();
  if (!nomeMateria) return mostrarAviso("Digite o nome da matéria!", "aviso");

  try {
    const resposta = await requisicaoApi("/study/subjects/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: nomeMateria })
    });
    if (!resposta.ok) throw new Error(await obterMensagemErro(resposta));
    document.getElementById("nomeMateria").value = "";
    await carregarMaterias();
    await mostrarAviso("Matéria adicionada!", "sucesso");
  } catch (erro) {
    if (!(erro instanceof ErroSessaoExpirada)) {
      await mostrarAviso(`Erro: ${erro.message}`, "erro");
    }
  }
}

async function carregarMaterias() {
  try {
    const resposta = await requisicaoApi("/study/subjects/");
    if (!resposta.ok) throw new Error(await obterMensagemErro(resposta));

    materias = await resposta.json();
    const selecao = document.getElementById("listaMaterias");
    const opcaoInicial = document.createElement("option");
    opcaoInicial.value = "";
    opcaoInicial.textContent = "Selecione uma matéria...";
    selecao.replaceChildren(opcaoInicial);

    materias.forEach(materia => {
      const opcao = document.createElement("option");
      opcao.value = materia.id;
      opcao.textContent = materia.name;
      selecao.appendChild(opcao);
    });
    document.getElementById("quantidadeMaterias").textContent = materias.length;
  } catch (erro) {
    if (!(erro instanceof ErroSessaoExpirada)) {
      console.error("Erro ao carregar matérias:", erro);
    }
  }
}

async function adicionarTarefa() {
  const idMateria = document.getElementById("listaMaterias").value;
  const titulo = document.getElementById("tituloTarefa").value.trim();
  const descricao = document.getElementById("descricaoTarefa").value.trim();
  if (!idMateria) return mostrarAviso("Selecione uma matéria!", "aviso");
  if (!titulo) return mostrarAviso("Digite o título da tarefa!", "aviso");

  try {
    const resposta = await requisicaoApi("/study/tasks/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title: titulo, description: descricao || null, subject_id: idMateria })
    });
    if (!resposta.ok) throw new Error(await obterMensagemErro(resposta));

    document.getElementById("tituloTarefa").value = "";
    document.getElementById("descricaoTarefa").value = "";
    await carregarTarefas();
    await mostrarAviso("Tarefa adicionada!", "sucesso");
  } catch (erro) {
    if (!(erro instanceof ErroSessaoExpirada)) {
      await mostrarAviso(`Erro: ${erro.message}`, "erro");
    }
  }
}

async function carregarTarefas() {
  try {
    const resposta = await requisicaoApi("/study/tasks/");
    if (!resposta.ok) throw new Error(await obterMensagemErro(resposta));

    tarefas = await resposta.json();
    atualizarEstatisticas();
    renderizarTarefas();
  } catch (erro) {
    if (!(erro instanceof ErroSessaoExpirada)) {
      console.error("Erro ao carregar tarefas:", erro);
    }
  }
}

function atualizarEstatisticas() {
  const total = tarefas.length;
  const concluidas = tarefas.filter(tarefa => tarefa.completed).length;
  const pendentes = total - concluidas;

  document.getElementById("totalTarefas").textContent = total;
  document.getElementById("tarefasConcluidas").textContent = concluidas;
  document.getElementById("tarefasPendentes").textContent = pendentes;
}

function criarElemento(tag, classe, texto) {
  const elemento = document.createElement(tag);
  if (classe) elemento.className = classe;
  if (texto !== undefined) elemento.textContent = texto;
  return elemento;
}

function renderizarTarefas() {
  const listaTarefas = document.getElementById("listaTarefas");
  const semTarefas = document.getElementById("semTarefas");

  let tarefasFiltradas = tarefas;
  if (filtroAtual === "pendentes") tarefasFiltradas = tarefas.filter(tarefa => !tarefa.completed);
  else if (filtroAtual === "concluidas") tarefasFiltradas = tarefas.filter(tarefa => tarefa.completed);

  listaTarefas.replaceChildren();
  if (tarefasFiltradas.length === 0) {
    semTarefas.style.display = "block";
    return;
  }

  semTarefas.style.display = "none";
  tarefasFiltradas.sort(
    (tarefaA, tarefaB) => converterDataUtc(tarefaB.created_at) - converterDataUtc(tarefaA.created_at)
  );

  tarefasFiltradas.forEach(tarefa => {
    const materia = materias.find(itemMateria => itemMateria.id === tarefa.subject_id);
    const nomeMateria = materia ? materia.name : "Sem matéria";
    const itemTarefa = criarElemento(
      "div",
      `item-tarefa ${tarefa.completed ? "concluida" : ""}`
    );

    const cabecalho = criarElemento("div", "cabecalho-tarefa");
    cabecalho.append(
      criarElemento("h4", "", tarefa.title),
      criarElemento("span", "materia-tarefa", nomeMateria)
    );
    itemTarefa.appendChild(cabecalho);

    if (tarefa.description) {
      itemTarefa.appendChild(criarElemento("p", "", tarefa.description));
    }

    const metadados = criarElemento("div", "metadados-tarefa");
    metadados.appendChild(criarElemento("small", "", formatarData(tarefa.created_at)));

    const acoes = criarElemento("div", "acoes-tarefa");
    const botaoConcluir = criarElemento(
      "button",
      "botao-concluir",
      tarefa.completed ? " Refazer" : " Concluir"
    );
    botaoConcluir.type = "button";
    const iconeConcluir = criarElemento(
      "i",
      `bi ${tarefa.completed ? "bi-arrow-counterclockwise" : "bi-check"}`
    );
    botaoConcluir.prepend(iconeConcluir);
    botaoConcluir.addEventListener("click", () => alternarTarefa(tarefa.id, !tarefa.completed));

    const botaoExcluir = criarElemento("button", "botao-excluir", " Excluir");
    botaoExcluir.type = "button";
    botaoExcluir.prepend(criarElemento("i", "bi bi-trash"));
    botaoExcluir.addEventListener("click", () => excluirTarefa(tarefa.id));

    acoes.append(botaoConcluir, botaoExcluir);
    metadados.appendChild(acoes);
    itemTarefa.appendChild(metadados);
    listaTarefas.appendChild(itemTarefa);
  });
}

function filtrarTarefas(filtro, evento) {
  filtroAtual = filtro;
  document.querySelectorAll(".botao-filtro").forEach(botao => botao.classList.remove("ativo"));
  evento.currentTarget.classList.add("ativo");
  renderizarTarefas();
}

async function alternarTarefa(idTarefa, concluida) {
  try {
    const resposta = await requisicaoApi(`/study/tasks/${idTarefa}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ completed: concluida })
    });
    if (!resposta.ok) throw new Error(await obterMensagemErro(resposta));

    const indiceTarefa = tarefas.findIndex(tarefa => tarefa.id === idTarefa);
    if (indiceTarefa !== -1) {
      tarefas[indiceTarefa].completed = concluida;
      atualizarEstatisticas();
      renderizarTarefas();
    }
  } catch (erro) {
    if (!(erro instanceof ErroSessaoExpirada)) {
      await mostrarAviso(`Erro: ${erro.message}`, "erro");
    }
  }
}

async function excluirTarefa(idTarefa) {
  if (!(await confirmarAcao("Excluir esta tarefa?"))) return;

  try {
    const resposta = await requisicaoApi(`/study/tasks/${idTarefa}`, { method: "DELETE" });
    if (!resposta.ok) throw new Error(await obterMensagemErro(resposta));

    tarefas = tarefas.filter(tarefa => tarefa.id !== idTarefa);
    atualizarEstatisticas();
    renderizarTarefas();
  } catch (erro) {
    if (!(erro instanceof ErroSessaoExpirada)) {
      await mostrarAviso(`Erro: ${erro.message}`, "erro");
    }
  }
}
