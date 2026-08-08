from pathlib import Path


RAIZ_PROJETO = Path(__file__).resolve().parents[1]


def test_frontend_nao_armazena_credenciais_no_local_storage():
    javascript = (RAIZ_PROJETO / "frontend" / "principal.js").read_text(encoding="utf-8")

    assert "localStorage.setItem" not in javascript
    assert 'credentials: "include"' in javascript


def test_tarefas_nao_sao_renderizadas_com_inner_html():
    javascript = (RAIZ_PROJETO / "frontend" / "principal.js").read_text(encoding="utf-8")

    assert ".innerHTML" not in javascript
    assert "elemento.textContent = texto" in javascript


def test_frontend_usa_modal_proprio_em_vez_de_dialogos_nativos():
    javascript = (RAIZ_PROJETO / "frontend" / "principal.js").read_text(encoding="utf-8")
    html = (RAIZ_PROJETO / "frontend" / "index.html").read_text(encoding="utf-8")

    assert "alert(" not in javascript
    assert "confirm(" not in javascript
    assert 'id="modalSistema"' in html
    assert "confirmarAcao" in javascript


def test_frontend_converte_datas_sem_fuso_como_utc():
    javascript = (RAIZ_PROJETO / "frontend" / "principal.js").read_text(encoding="utf-8")

    assert "function converterDataUtc" in javascript
    assert "America/Sao_Paulo" in javascript
    assert "`${texto}Z`" in javascript


def test_frontend_valida_senha_e_possui_fluxo_de_verificacao():
    javascript = (RAIZ_PROJETO / "frontend" / "principal.js").read_text(encoding="utf-8")
    html = (RAIZ_PROJETO / "frontend" / "index.html").read_text(encoding="utf-8")

    assert "function obterErrosSenha" in javascript
    assert "/auth/verify-email" in javascript
    assert "/auth/resend-verification" in javascript
    assert "/auth/change-verification-email" in javascript
    assert "/auth/complete-registration" in javascript
    assert "function iniciarContagemReenvio" in javascript
    assert "window.setInterval" in javascript
    assert 'id="requisitosSenha"' in html
    assert 'id="formularioVerificacao"' in html
    assert 'id="formularioConclusaoCadastro"' in html
    assert 'id="confirmacaoSenhaCadastro"' in html
    assert 'id="botaoContinuarCadastro"' in html
    assert 'textoBotao.textContent = "Enviando código..."' in javascript
    assert 'id="painelCorrecaoEmail"' in html
    assert 'id="mensagemReenvio"' in html
