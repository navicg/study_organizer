def cadastrar_e_entrar(cliente, email):
    cadastro = cliente.post(
        "/auth/register",
        json={"name": "Pessoa Teste", "email": email, "password": "Senha123"},
    )
    assert cadastro.status_code == 201
    login = cliente.post(
        "/auth/login",
        data={"username": email, "password": "Senha123"},
    )
    assert login.status_code == 200


def test_fluxo_completo_de_materias_e_tarefas(cliente):
    cadastrar_e_entrar(cliente, "pessoa@example.com")

    materia = cliente.post("/study/subjects/", json={"name": "Matemática"})
    assert materia.status_code == 200
    id_materia = materia.json()["id"]

    tarefa = cliente.post(
        "/study/tasks/",
        json={
            "title": "<img src=x onerror=alert(1)>",
            "description": "<script>alert('teste')</script>",
            "subject_id": id_materia,
        },
    )
    assert tarefa.status_code == 200
    assert tarefa.json()["completed"] is False
    id_tarefa = tarefa.json()["id"]

    listagem = cliente.get("/study/tasks/")
    assert listagem.status_code == 200
    assert listagem.json()[0]["title"] == "<img src=x onerror=alert(1)>"

    atualizacao = cliente.patch(
        f"/study/tasks/{id_tarefa}",
        json={"completed": True},
    )
    assert atualizacao.status_code == 200
    assert atualizacao.json()["completed"] is True

    exclusao = cliente.delete(f"/study/tasks/{id_tarefa}")
    assert exclusao.status_code == 200
    assert cliente.get("/study/tasks/").json() == []


def test_usuario_nao_pode_criar_tarefa_em_materia_de_outro_usuario(cliente):
    cadastrar_e_entrar(cliente, "primeiro@example.com")
    id_materia = cliente.post(
        "/study/subjects/",
        json={"name": "Privada"},
    ).json()["id"]

    cliente.cookies.clear()
    cadastrar_e_entrar(cliente, "segundo@example.com")
    resposta = cliente.post(
        "/study/tasks/",
        json={"title": "Tentativa", "subject_id": id_materia},
    )

    assert resposta.status_code == 404
    assert resposta.json()["detail"] == "Matéria não encontrada"
