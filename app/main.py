from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.nucleo.configuracao import obter_configuracoes
from app.rotas.autenticacao import roteador as roteador_autenticacao
from app.rotas.estudo import roteador as roteador_estudo

configuracoes = obter_configuracoes()

app = FastAPI(title="Study Organizer API")

# CORS 
app.add_middleware(
    CORSMiddleware,
    allow_origins=configuracoes.origens_cors,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

# inclui as rotas
app.include_router(roteador_autenticacao)
app.include_router(roteador_estudo)

# rota de health check simples
@app.get("/")
def verificar_saude():
    return {"status": "ok"}
