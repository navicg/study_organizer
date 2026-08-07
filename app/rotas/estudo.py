from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.banco_dados import obter_banco
from app.modelos.estudo import Materia, Tarefa
from app.esquemas.estudo import CriacaoMateria, RespostaMateria, CriacaoTarefa, RespostaTarefa, AtualizacaoTarefa
from app.nucleo.seguranca import obter_usuario_atual
from uuid import UUID
from app.modelos.usuario import Usuario

roteador = APIRouter(prefix="/study", tags=["Study"])

# Criar matéria
@roteador.post("/subjects/", response_model=RespostaMateria)
def criar_materia(materia: CriacaoMateria, banco: Session = Depends(obter_banco), usuario_atual=Depends(obter_usuario_atual)):
    nova_materia = Materia(name=materia.name, user_id=usuario_atual.id)
    banco.add(nova_materia)
    banco.commit()
    banco.refresh(nova_materia)
    return nova_materia

# Listar matérias do usuário
@roteador.get("/subjects/", response_model=list[RespostaMateria])
def listar_materias(banco: Session = Depends(obter_banco), usuario_atual=Depends(obter_usuario_atual)):
    return banco.query(Materia).filter(Materia.user_id == usuario_atual.id).all()

# Criar tarefa
@roteador.post("/tasks/", response_model=RespostaTarefa)
def criar_tarefa(tarefa: CriacaoTarefa, banco: Session = Depends(obter_banco), usuario_atual=Depends(obter_usuario_atual)):
    # verifica se a matéria pertence ao usuário
    materia = banco.query(Materia).filter(Materia.id == tarefa.subject_id, Materia.user_id == usuario_atual.id).first()
    if not materia:
        raise HTTPException(status_code=404, detail="Matéria não encontrada")
    
    nova_tarefa = Tarefa(
        title=tarefa.title,
        description=tarefa.description,
        subject_id=tarefa.subject_id,
        user_id=usuario_atual.id
    )
    banco.add(nova_tarefa)
    banco.commit()
    banco.refresh(nova_tarefa)
    return nova_tarefa

# Lista tarefas de todas as matérias do usuário
@roteador.get("/tasks/", response_model=list[RespostaTarefa])
def listar_tarefas(banco: Session = Depends(obter_banco), usuario_atual=Depends(obter_usuario_atual)):
    # Busca IDs das matérias do usuário
    ids_materias = banco.query(Materia.id).filter(Materia.user_id == usuario_atual.id)
    
    # Busca tarefas que pertencem a essas matérias
    tarefas = banco.query(Tarefa).filter(Tarefa.subject_id.in_(ids_materias)).all()
    
    return tarefas

# Atualizar tarefa (marcar como concluída/desmarcar)
@roteador.patch("/tasks/{task_id}", response_model=RespostaTarefa)
def atualizar_tarefa(
    task_id: UUID,
    atualizacao_tarefa: AtualizacaoTarefa,
    banco: Session = Depends(obter_banco),
    usuario_atual: Usuario = Depends(obter_usuario_atual)
):
    # Encontra a tarefa
    tarefa = banco.query(Tarefa).filter(Tarefa.id == task_id).first()
    
    if not tarefa:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")
    
    # Verifica se a matéria da tarefa pertence ao usuário
    materia = banco.query(Materia).filter(
        Materia.id == tarefa.subject_id,
        Materia.user_id == usuario_atual.id
    ).first()
    
    if not materia:
        raise HTTPException(status_code=403, detail="Acesso não autorizado")
    
    # Atualiza apenas os campos fornecidos
    if atualizacao_tarefa.completed is not None:
        tarefa.completed = atualizacao_tarefa.completed
    
    if atualizacao_tarefa.title is not None:
        tarefa.title = atualizacao_tarefa.title
    
    if atualizacao_tarefa.description is not None:
        tarefa.description = atualizacao_tarefa.description
    
    banco.commit()
    banco.refresh(tarefa)
    return tarefa

# Deletar tarefa
@roteador.delete("/tasks/{task_id}")
def excluir_tarefa(
    task_id: UUID, 
    banco: Session = Depends(obter_banco),
    usuario_atual: Usuario = Depends(obter_usuario_atual)
):
    # Primeiro encontra a tarefa
    tarefa = banco.query(Tarefa).filter(Tarefa.id == task_id).first()
    
    if not tarefa:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")
    
    # Verifica se a matéria da tarefa pertence ao usuário
    materia = banco.query(Materia).filter(
        Materia.id == tarefa.subject_id,
        Materia.user_id == usuario_atual.id
    ).first()
    
    if not materia:
        raise HTTPException(status_code=403, detail="Acesso não autorizado")
    
    banco.delete(tarefa)
    banco.commit()
    return {"message": "Tarefa deletada com sucesso"}
