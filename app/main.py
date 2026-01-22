from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import Base, engine
from app.routes.auth import router as auth_router
from app.routes.study import router as study_router  # ⬅️ MUDOU AQUI

# Cria todas as tabelas no banco
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Study Organizer API")

# CORS 
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# inclui as rotas
app.include_router(auth_router)
app.include_router(study_router)  # ⬅️ MUDOU AQUI

# rota de health check simples
@app.get("/")
def health_check():
    return {"status": "ok"}