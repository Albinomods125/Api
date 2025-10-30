from fastapi import FastAPI, Request, HTTPException, Header
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta
import time
from google import genai
import uvicorn

app = FastAPI(title="Dashboard Tokenizado Completo")

# ---------------------------
# Banco de dados em memória
# ---------------------------
users = [
    {"id": 1, "name": "Alice", "email": "alice@email.com"},
    {"id": 2, "name": "Bob", "email": "bob@email.com"},
]

tokens = [
    {"token": "123456", "expires": datetime.now() + timedelta(hours=1)}
]

class User(BaseModel):
    name: str
    email: str

# ---------------------------
# Função de autenticação
# ---------------------------
def authenticate_token(authorization: Optional[str] = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Token não fornecido")
    token_value = authorization.replace("Bearer ", "")
    token_data = next((t for t in tokens if t["token"] == token_value), None)
    if not token_data:
        raise HTTPException(status_code=401, detail="Token inválido")
    if token_data["expires"] < datetime.now():
        raise HTTPException(status_code=403, detail="Token expirado")
    return token_data

# ---------------------------
# ROTA PRINCIPAL (DASHBOARD)
# ---------------------------
@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(authorization: Optional[str] = Header(None)):
    authenticate_token(authorization)
    html_content = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<title>Dashboard Suporte</title>
<style>
body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin:0; background:#f4f6f8; color:#333;}
header { background:#4a90e2; color:white; padding:20px; text-align:center; }
main { padding:20px; display:flex; gap:20px; flex-wrap: wrap; }
.panel { background:white; border-radius:10px; padding:20px; box-shadow:0 0 10px rgba(0,0,0,0.1); flex:1 1 400px;}
button { background:#4a90e2; color:white; border:none; padding:8px 12px; margin:5px 0; cursor:pointer; border-radius:5px;}
button:hover { background:#357ab7; }
input { padding:8px; margin:5px; border-radius:5px; border:1px solid #ccc; }
.json-output { background:#f0f0f0; padding:10px; margin-top:10px; border-radius:5px; max-height:200px; overflow-y:auto; font-family:monospace;}
</style>
</head>
<body>
<header><h1>Dashboard Suporte Tokenizado</h1></header>
<main>
<section class="panel">
<h2>Usuários</h2>
<button onclick="listUsers()">Carregar Usuários</button>
<button onclick="showJSON()">Mostrar JSON</button>
<div id="users"></div>
<div id="json-output" class="json-output"></div>
<div class="create-user">
<input type="text" id="name" placeholder="Nome">
<input type="email" id="email" placeholder="Email">
<button onclick="createUser()">Criar Usuário</button>
</div>
</section>
<section class="panel">
<h2>Gerar Vídeo</h2>
<input type="text" id="prompt" placeholder="Digite o prompt do vídeo">
<button onclick="generateVideo()">Gerar Vídeo</button>
<div id="video-result"></div>
</section>
</main>
<script>
const TOKEN = prompt("Digite seu token:");
const API_URL = "/";

async function fetchAPI(path, options={}) {
    options.headers = options.headers || {};
    options.headers['Authorization'] = `Bearer ${TOKEN}`;
    const res = await fetch(path, options);
    if(!res.ok){ alert("Erro: "+res.statusText); throw new Error("Erro"); }
    return res.json();
}

async function listUsers(){
    const data = await fetchAPI("/api/users");
    document.getElementById("users").innerHTML = data.map(u=>`<div>${u.id} - ${u.name} (${u.email})</div>`).join("");
}

async function showJSON(){
    const data = await fetchAPI("/api/users");
    document.getElementById("json-output").textContent = JSON.stringify(data,null,2);
}

async function createUser(){
    const name=document.getElementById("name").value;
    const email=document.getElementById("email").value;
    const data = await fetchAPI("/api/users", { method:"POST", headers:{ "Content-Type":"application/json"}, body:JSON.stringify({name,email}) });
    alert(`Usuário criado: ${data.name}`);
    listUsers();
}

async function generateVideo(){
    const prompt = document.getElementById("prompt").value;
    const data = await fetchAPI("/api/generate_video", { method:"POST", headers:{ "Content-Type":"application/json"}, body:JSON.stringify({prompt}) });
    document.getElementById("video-result").innerHTML = `<p>${data.message}</p><a href="${data.file}" download>Download do vídeo</a>`;
}
</script>
</body>
</html>
"""
    return HTMLResponse(content=html_content)

# ---------------------------
# ROTAS API PROTEGIDAS
# ---------------------------
@app.get("/api/users")
def get_users(authorization: Optional[str] = Header(None)):
    authenticate_token(authorization)
    return JSONResponse(content=users)

@app.post("/api/users")
def create_user(user: User, authorization: Optional[str] = Header(None)):
    authenticate_token(authorization)
    new_user = {"id": len(users)+1, "name": user.name, "email": user.email}
    users.append(new_user)
    return JSONResponse(content=new_user)

@app.post("/api/generate_video")
def generate_video(payload: dict, authorization: Optional[str] = Header(None)):
    authenticate_token(authorization)
    prompt = payload.get("prompt")
    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt não fornecido")
    client = genai.Client()
    operation = client.models.generate_videos(model="veo-3.1-generate-preview", prompt=prompt)
    while not operation.done:
        time.sleep(5)
        operation = client.operations.get(operation)
    generated_video = operation.response.generated_videos[0]
    client.files.download(file=generated_video.video)
    filename = "generated_video.mp4"
    generated_video.video.save(filename)
    return JSONResponse(content={"message":"Vídeo gerado","file":filename})

# ---------------------------
# RODAR SERVIDOR
# ---------------------------
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)