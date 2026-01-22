from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.study import Subject, Task
from app.schemas.study import SubjectCreate, SubjectResponse, TaskCreate, TaskResponse, TaskUpdate
from app.core.security import get_current_user
from uuid import UUID
from app.models.user import User

router = APIRouter(prefix="/study", tags=["Study"])

# Criar matéria
@router.post("/subjects/", response_model=SubjectResponse)
def create_subject(subject: SubjectCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    new_subject = Subject(name=subject.name, user_id=current_user.id)
    db.add(new_subject)
    db.commit()
    db.refresh(new_subject)
    return new_subject

# Listar matérias do usuário
@router.get("/subjects/", response_model=list[SubjectResponse])
def list_subjects(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    return db.query(Subject).filter(Subject.user_id == current_user.id).all()

# Criar tarefa
@router.post("/tasks/", response_model=TaskResponse)
def create_task(task: TaskCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    # verifica se a matéria pertence ao usuário
    subject = db.query(Subject).filter(Subject.id == task.subject_id, Subject.user_id == current_user.id).first()
    if not subject:
        raise HTTPException(status_code=404, detail="Matéria não encontrada")
    
    new_task = Task(
        title=task.title, 
        description=task.description, 
        subject_id=task.subject_id,
        user_id=current_user.id
    )
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task

# Lista tarefas de todas as matérias do usuário
@router.get("/tasks/", response_model=list[TaskResponse])
def list_tasks(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    # Busca IDs das matérias do usuário
    subject_ids = db.query(Subject.id).filter(Subject.user_id == current_user.id)
    
    # Busca tarefas que pertencem a essas matérias
    tasks = db.query(Task).filter(Task.subject_id.in_(subject_ids)).all()
    
    return tasks

# Atualizar tarefa (marcar como concluída/desmarcar)
@router.patch("/tasks/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: UUID,
    task_update: TaskUpdate,
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    # Encontra a tarefa
    task = db.query(Task).filter(Task.id == task_id).first()
    
    if not task:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")
    
    # Verifica se a matéria da tarefa pertence ao usuário
    subject = db.query(Subject).filter(
        Subject.id == task.subject_id,
        Subject.user_id == current_user.id
    ).first()
    
    if not subject:
        raise HTTPException(status_code=403, detail="Acesso não autorizado")
    
    # Atualiza apenas os campos fornecidos
    if task_update.completed is not None:
        task.completed = task_update.completed
    
    if task_update.title is not None:
        task.title = task_update.title
    
    if task_update.description is not None:
        task.description = task_update.description
    
    db.commit()
    db.refresh(task)
    return task

# Deletar tarefa
@router.delete("/tasks/{task_id}")
def delete_task(
    task_id: UUID, 
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    # Primeiro encontra a tarefa
    task = db.query(Task).filter(Task.id == task_id).first()
    
    if not task:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")
    
    # Verifica se a matéria da tarefa pertence ao usuário
    subject = db.query(Subject).filter(
        Subject.id == task.subject_id,
        Subject.user_id == current_user.id
    ).first()
    
    if not subject:
        raise HTTPException(status_code=403, detail="Acesso não autorizado")
    
    db.delete(task)
    db.commit()
    return {"message": "Tarefa deletada com sucesso"}