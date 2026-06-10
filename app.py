from dotenv import load_dotenv
load_dotenv()

import os
import hmac
import hashlib
from fastapi import FastAPI, Request, Form, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from pydantic import BaseModel
from typing import List
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from database import engine, SessionLocal
from models import Base, Funcionario, Usuario, Equipe
from agent import get_onboarding_response
from sqlalchemy import text
from datetime import datetime

Base.metadata.create_all(bind=engine)

def update_database_schema():
    db = SessionLocal()
    try:
        db.execute(text("SELECT data_cadastro FROM funcionarios LIMIT 1"))
    except Exception:
        db.rollback()
        try:
            db.execute(text("ALTER TABLE funcionarios ADD COLUMN data_cadastro VARCHAR(50)"))
            db.commit()
            print("Added data_cadastro column to funcionarios table.")
        except Exception as e:
            print(f"Error adding data_cadastro column: {e}")
    
    try:
        db.execute(text("UPDATE funcionarios SET data_cadastro = :today WHERE data_cadastro IS NULL"), {"today": datetime.now().strftime("%d/%m/%Y")})
        db.commit()
    except Exception as e:
        db.rollback()
        print(f"Error updating NULL data_cadastro values: {e}")
    finally:
        db.close()

update_database_schema()

def seed_default_teams():
    db = SessionLocal()
    try:
        if db.query(Equipe).count() == 0:
            default_teams = [
                Equipe(nome="Engenharia", sigla="ENG", lider="Liam Chen", cor="team-eng"),
                Equipe(nome="Design", sigla="DSN", lider="Aisha Khan", cor="team-des"),
                Equipe(nome="Produto", sigla="PRD", lider="Sarah Jenkins", cor="team-prd")
            ]
            db.bulk_save_objects(default_teams)
            db.commit()
    except Exception as e:
        db.rollback()
        print(f"Error seeding teams: {e}")
    finally:
        db.close()

seed_default_teams()

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

SECRET_KEY = os.getenv("SECRET_KEY", "super-secret-key-for-corporate-onboarding-portal-2026")

def get_password_hash(password: str) -> str:
    salt = os.urandom(16)
    hash_bytes = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt, 100000)
    return f"{salt.hex()}:{hash_bytes.hex()}"

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        salt_hex, hash_hex = hashed_password.split(':')
        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(hash_hex)
        actual_hash = hashlib.pbkdf2_hmac('sha256', plain_password.encode('utf-8'), salt, 100000)
        return hmac.compare_digest(actual_hash, expected_hash)
    except Exception:
        return False

def sign_cookie(value: str) -> str:
    signature = hmac.new(SECRET_KEY.encode(), value.encode(), hashlib.sha256).hexdigest()
    return f"{value}.{signature}"

def verify_cookie(signed_value: str) -> str | None:
    try:
        value, signature = signed_value.rsplit(".", 1)
        expected_signature = hmac.new(SECRET_KEY.encode(), value.encode(), hashlib.sha256).hexdigest()
        if hmac.compare_digest(signature, expected_signature):
            return value
    except Exception:
        pass
    return None

def get_current_user_username(request: Request) -> str | None:
    session_cookie = request.cookies.get("session")
    if not session_cookie:
        return None
    return verify_cookie(session_cookie)

@app.get("/")
def home(request: Request):
    username = get_current_user_username(request)
    if not username:
        return RedirectResponse(url="/login", status_code=303)
    
    db = SessionLocal()
    try:
        funcionarios = db.query(Funcionario).order_by(Funcionario.id.desc()).all()
        total_colaboradores = len(funcionarios)
        
        depts = {f.departamento for f in funcionarios if f.departamento}
        total_departamentos = len(depts)
        
        todas_ferramentas = []
        for f in funcionarios:
            if f.ferramentas:
                todas_ferramentas.extend([t.strip() for t in f.ferramentas.split(",") if t.strip()])
        total_ferramentas = len(set(todas_ferramentas))
        
        user = db.query(Usuario).filter(Usuario.username == username).first()
        user_email = user.email if user else ""
        
        return templates.TemplateResponse(
            request, 
            "index.html", 
            {
                "funcionarios": funcionarios,
                "username": username,
                "user_email": user_email,
                "stats": {
                    "total_colaboradores": total_colaboradores,
                    "total_departamentos": total_departamentos,
                    "total_ferramentas": total_ferramentas
                }
            }
        )
    finally:
        db.close()

@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request, error: str = None, success: str = None):
    username = get_current_user_username(request)
    if username:
        return RedirectResponse(url="/", status_code=303)
    return templates.TemplateResponse(request, "login.html", {"error": error, "success": success})

@app.post("/login")
def login(request: Request, username: str = Form(...), password: str = Form(...)):
    db = SessionLocal()
    try:
        user = db.query(Usuario).filter(Usuario.username == username).first()
        if not user or not verify_password(password, user.password_hash):
            return templates.TemplateResponse(request, "login.html", {"error": "Usuário ou senha incorretos."})
        
        response = RedirectResponse(url="/", status_code=303)
        response.set_cookie(
            key="session",
            value=sign_cookie(username),
            httponly=True,
            max_age=86400, # 1 dia
            samesite="lax"
        )
        return response
    finally:
        db.close()

@app.get("/register", response_class=HTMLResponse)
def register_page(request: Request, error: str = None):
    username = get_current_user_username(request)
    if username:
        return RedirectResponse(url="/", status_code=303)
    return templates.TemplateResponse(request, "register.html", {"error": error})

@app.post("/register")
def register(request: Request, username: str = Form(...), email: str = Form(...), password: str = Form(...)):
    db = SessionLocal()
    try:
        if db.query(Usuario).filter(Usuario.username == username).first():
            return templates.TemplateResponse(request, "register.html", {"error": "Nome de usuário já cadastrado."})
        if db.query(Usuario).filter(Usuario.email == email).first():
            return templates.TemplateResponse(request, "register.html", {"error": "E-mail já cadastrado."})
        
        new_user = Usuario(
            username=username,
            email=email,
            password_hash=get_password_hash(password)
        )
        db.add(new_user)
        db.commit()
        return RedirectResponse(url="/login?success=Cadastro+realizado+com+sucesso!+Faça+login.", status_code=303)
    except Exception as e:
        db.rollback()
        return templates.TemplateResponse(request, "register.html", {"error": f"Erro ao registrar: {str(e)}"})
    finally:
        db.close()

@app.get("/logout")
def logout():
    response = RedirectResponse(url="/login", status_code=303)
    response.delete_cookie("session")
    return response

@app.post("/criar-usuario")
def criar(
    request: Request,
    nome: str = Form(...),
    cargo: str = Form(...),
    departamento: str = Form(...),
    empresa: str = Form(...),
    dominio: str = Form(...),
    ferramentas: str = Form(""),
    visitas: str = Form("")
):
    username = get_current_user_username(request)
    if not username:
        raise HTTPException(status_code=401, detail="Não autorizado")
        
    db = SessionLocal()
    try:
        resultado_ia = get_onboarding_response(nome, cargo, departamento, empresa, dominio, ferramentas, visitas)
        novo_func = Funcionario(
            nome=nome,
            cargo=cargo,
            departamento=departamento,
            empresa=empresa,
            dominio=dominio,
            ferramentas=ferramentas,
            resultado=resultado_ia,
            data_cadastro=datetime.now().strftime("%d/%m/%Y")
        )
        db.add(novo_func)
        db.commit()
        db.refresh(novo_func)
        return {
            "id": novo_func.id,
            "nome": novo_func.nome,
            "cargo": novo_func.cargo,
            "departamento": novo_func.departamento,
            "empresa": novo_func.empresa,
            "dominio": novo_func.dominio,
            "ferramentas": novo_func.ferramentas,
            "resultado": novo_func.resultado,
            "data_cadastro": novo_func.data_cadastro
        }
    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()

@app.get("/api/funcionarios")
def obter_todos_funcionarios(request: Request):
    username = get_current_user_username(request)
    if not username:
        raise HTTPException(status_code=401, detail="Não autorizado")
    db = SessionLocal()
    try:
        funcs = db.query(Funcionario).order_by(Funcionario.nome).all()
        return [
            {
                "id": f.id,
                "nome": f.nome,
                "cargo": f.cargo,
                "departamento": f.departamento,
                "empresa": f.empresa,
                "data_cadastro": f.data_cadastro
            }
            for f in funcs
        ]
    finally:
        db.close()

@app.get("/funcionario/{id}")
def obter_funcionario(id: int, request: Request):
    username = get_current_user_username(request)
    if not username:
        raise HTTPException(status_code=401, detail="Não autorizado")
        
    db = SessionLocal()
    try:
        func = db.query(Funcionario).filter(Funcionario.id == id).first()
        if not func:
            return JSONResponse(status_code=404, content={"error": "Colaborador não encontrado"})
        return {
            "id": func.id,
            "nome": func.nome,
            "cargo": func.cargo,
            "departamento": func.departamento,
            "empresa": func.empresa,
            "dominio": func.dominio,
            "ferramentas": func.ferramentas,
            "resultado": func.resultado
        }
    finally:
        db.close()

@app.delete("/funcionario/{id}")
def deletar_funcionario(id: int, request: Request):
    username = get_current_user_username(request)
    if not username:
        raise HTTPException(status_code=401, detail="Não autorizado")
        
    db = SessionLocal()
    try:
        func = db.query(Funcionario).filter(Funcionario.id == id).first()
        if not func:
            return JSONResponse(status_code=404, content={"error": "Colaborador não encontrado"})
        db.delete(func)
        db.commit()
        return {"success": True}
    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()

class EmailRequest(BaseModel):
    emails: List[str]
    assunto: str
    mensagem: str
    remetente: str | None = None

@app.post("/enviar-email")
def enviar_email(request: Request, payload: EmailRequest):
    load_dotenv(override=True)
    username = get_current_user_username(request)
    if not username:
        raise HTTPException(status_code=401, detail="Não autorizado")
        
    emails = payload.emails
    assunto = payload.assunto
    mensagem = payload.mensagem
    remetente = payload.remetente
    
    if not emails:
        raise HTTPException(status_code=400, detail="Nenhum destinatário informado.")
        
    smtp_server = os.getenv("SMTP_SERVER")
    smtp_port_str = os.getenv("SMTP_PORT")
    smtp_username = os.getenv("SMTP_USERNAME")
    smtp_password = os.getenv("SMTP_PASSWORD")
    smtp_from = remetente or os.getenv("SMTP_FROM", smtp_username or "no-reply@onboardai.corp")
    
    smtp_configured = all([smtp_server, smtp_port_str, smtp_username, smtp_password])
    
    envio_real = False
    detalhes = []
    sucessos = []
    falhas = []
    
    if smtp_configured:
        import smtplib
        from email.mime.multipart import MIMEMultipart
        from email.mime.text import MIMEText
        
        try:
            smtp_port = int(smtp_port_str)
            if smtp_port == 465:
                server = smtplib.SMTP_SSL(smtp_server, smtp_port, timeout=10)
            else:
                server = smtplib.SMTP(smtp_server, smtp_port, timeout=10)
                server.ehlo()
                if "starttls" in server.esmtp_features:
                    server.starttls()
                    server.ehlo()
                
            if "auth" in server.esmtp_features and smtp_username and smtp_password:
                server.login(smtp_username, smtp_password)
            
            import markdown
            for dest in emails:
                try:
                    msg = MIMEMultipart('alternative')
                    msg['From'] = smtp_from
                    msg['To'] = dest
                    msg['Subject'] = assunto
                    
                    try:
                        html_body = markdown.markdown(mensagem, extensions=['fenced_code', 'tables'])
                        alert_replacements = {
                            "[!WARNING]": '<strong style="color: #ef4444;">⚠️ AVISO:</strong>',
                            "[!NOTE]": '<strong style="color: #3b82f6;">ℹ️ NOTA:</strong>',
                            "[!IMPORTANT]": '<strong style="color: #ef4444;">🚨 IMPORTANTE:</strong>',
                            "[!TIP]": '<strong style="color: #10b981;">💡 DICA:</strong>',
                            "[!CAUTION]": '<strong style="color: #ef4444;">⚠️ CUIDADO:</strong>'
                        }
                        for key, replacement in alert_replacements.items():
                            html_body = html_body.replace(key, replacement)
                    except Exception as ex_md:
                        print(f"Erro ao converter markdown: {ex_md}")
                        html_body = mensagem.replace("\n", "<br>")
                        
                    html_content = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body {{
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      line-height: 1.6;
      color: #0f172a;
      margin: 0;
      padding: 0;
      background-color: #f8fafc;
    }}
    .email-container {{
      max-width: 600px;
      margin: 20px auto;
      background: #ffffff;
      padding: 30px;
      border-radius: 8px;
      box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03);
      border: 1px solid #e2e8f0;
    }}
    h1, h2, h3, h4, h5, h6 {{
      color: #0f172a;
      margin-top: 1.5em;
      margin-bottom: 0.5em;
      font-weight: 700;
    }}
    h1 {{ border-bottom: 2px solid #e2e8f0; padding-bottom: 8px; font-size: 20px; }}
    h2 {{ font-size: 18px; }}
    h3 {{ font-size: 16px; }}
    p {{ margin-top: 0; margin-bottom: 1em; color: #475569; }}
    ul, ol {{ margin-top: 0; margin-bottom: 1em; padding-left: 20px; color: #475569; }}
    li {{ margin-bottom: 0.5em; }}
    code {{
      font-family: Consolas, "Liberation Mono", Courier, monospace;
      background-color: #f1f5f9;
      padding: 2px 4px;
      border-radius: 4px;
      font-size: 90%;
      color: #0f172a;
    }}
    pre {{
      background-color: #f1f5f9;
      padding: 15px;
      border-radius: 6px;
      overflow-x: auto;
      margin: 1em 0;
    }}
    pre code {{
      background-color: transparent;
      padding: 0;
      border-radius: 0;
      font-size: 100%;
      color: inherit;
    }}
    blockquote {{
      border-left: 4px solid #2563eb;
      background-color: #eff6ff;
      margin: 1.5em 0;
      padding: 12px 20px;
      color: #1e40af;
      border-radius: 0 4px 4px 0;
    }}
    blockquote p {{
      margin: 0;
      color: #1e40af;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 1.5em 0;
    }}
    th, td {{
      border: 1px solid #e2e8f0;
      padding: 10px;
      text-align: left;
    }}
    th {{
      background-color: #f8fafc;
      font-weight: 600;
      color: #0f172a;
    }}
    hr {{
      border: 0;
      border-top: 1px solid #e2e8f0;
      margin: 2em 0;
    }}
    .footer {{
      margin-top: 30px;
      font-size: 12px;
      color: #94a3b8;
      text-align: center;
      border-top: 1px solid #e2e8f0;
      padding-top: 20px;
    }}
  </style>
</head>
<body>
  <div class="email-container">
    {html_body}
    <div class="footer">
      Este é um e-mail automático enviado pelo Portal de Onboarding.
    </div>
  </div>
</body>
</html>
"""
                    msg.attach(MIMEText(mensagem, 'plain', 'utf-8'))
                    msg.attach(MIMEText(html_content, 'html', 'utf-8'))
                    
                    server.sendmail(smtp_from, dest, msg.as_string())
                    sucessos.append(dest)
                    detalhes.append(f"Sucesso: E-mail enviado para {dest}")
                except Exception as ex:
                    falhas.append(dest)
                    detalhes.append(f"Falha: Erro ao enviar para {dest}. Detalhes: {str(ex)}")
                    
            server.quit()
            envio_real = True
        except Exception as e:
            print(f"Erro na conexao SMTP: {str(e)}")
            detalhes.append(f"Erro de conexão SMTP: {str(e)}")
            for dest in emails:
                falhas.append(dest)
    
    if not smtp_configured:
        print("====== SIMULAÇÃO DE ENVIO DE E-MAIL ======")
        print(f"Assunto: {assunto}")
        print(f"Remetente: {smtp_from}")
        print(f"Destinatários: {', '.join(emails)}")
        print("Corpo da Mensagem:")
        print(mensagem)
        print("==========================================")
        for dest in emails:
            sucessos.append(dest)
            detalhes.append(f"Simulado: E-mail simulado para {dest}")
            
    return {
        "success": len(falhas) == 0,
        "envio_real": envio_real,
        "sucessos": sucessos,
        "falhas": falhas,
        "detalhes": detalhes
    }

class EquipeRequest(BaseModel):
    nome: str
    sigla: str
    lider: str
    cor: str

class TeamMembersRequest(BaseModel):
    funcionario_ids: List[int]

@app.get("/api/equipes")
def obter_equipes(request: Request):
    username = get_current_user_username(request)
    if not username:
        raise HTTPException(status_code=401, detail="Não autorizado")
    db = SessionLocal()
    try:
        equipes = db.query(Equipe).all()
        funcionarios = db.query(Funcionario).all()
        
        resultado = []
        for eq in equipes:
            membros = [
                {"id": f.id, "nome": f.nome, "cargo": f.cargo}
                for f in funcionarios
                if f.departamento and f.departamento.strip().lower() == eq.nome.strip().lower()
            ]
            resultado.append({
                "id": eq.id,
                "nome": eq.nome,
                "sigla": eq.sigla,
                "lider": eq.lider,
                "cor": eq.cor,
                "membros": membros
            })
        return resultado
    finally:
        db.close()

@app.post("/api/equipes")
def criar_equipe(request: Request, payload: EquipeRequest):
    username = get_current_user_username(request)
    if not username:
        raise HTTPException(status_code=401, detail="Não autorizado")
    db = SessionLocal()
    try:
        if db.query(Equipe).filter(Equipe.nome == payload.nome).first():
            raise HTTPException(status_code=400, detail="Já existe uma equipe com este nome.")
        if db.query(Equipe).filter(Equipe.sigla == payload.sigla.upper()).first():
            raise HTTPException(status_code=400, detail="Já existe uma equipe com esta sigla.")
            
        nova_eq = Equipe(
            nome=payload.nome,
            sigla=payload.sigla.upper(),
            lider=payload.lider,
            cor=payload.cor
        )
        db.add(nova_eq)
        db.commit()
        db.refresh(nova_eq)
        return {
            "id": nova_eq.id,
            "nome": nova_eq.nome,
            "sigla": nova_eq.sigla,
            "lider": nova_eq.lider,
            "cor": nova_eq.cor,
            "membros": []
        }
    except HTTPException as he:
        raise he
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.put("/api/equipes/{id}")
def editar_equipe(id: int, request: Request, payload: EquipeRequest):
    username = get_current_user_username(request)
    if not username:
        raise HTTPException(status_code=401, detail="Não autorizado")
    db = SessionLocal()
    try:
        eq = db.query(Equipe).filter(Equipe.id == id).first()
        if not eq:
            raise HTTPException(status_code=404, detail="Equipe não encontrada.")
            
        existing_nome = db.query(Equipe).filter(Equipe.nome == payload.nome, Equipe.id != id).first()
        if existing_nome:
            raise HTTPException(status_code=400, detail="Já existe outra equipe com este nome.")
        existing_sigla = db.query(Equipe).filter(Equipe.sigla == payload.sigla.upper(), Equipe.id != id).first()
        if existing_sigla:
            raise HTTPException(status_code=400, detail="Já existe outra equipe com esta sigla.")
            
        antigo_nome = eq.nome
        eq.nome = payload.nome
        eq.sigla = payload.sigla.upper()
        eq.lider = payload.lider
        eq.cor = payload.cor
        
        if antigo_nome != payload.nome:
            db.query(Funcionario).filter(Funcionario.departamento == antigo_nome).update(
                {Funcionario.departamento: payload.nome},
                synchronize_session=False
            )
            
        db.commit()
        db.refresh(eq)
        
        funcionarios = db.query(Funcionario).filter(Funcionario.departamento == eq.nome).all()
        membros = [{"id": f.id, "nome": f.nome, "cargo": f.cargo} for f in funcionarios]
        
        return {
            "id": eq.id,
            "nome": eq.nome,
            "sigla": eq.sigla,
            "lider": eq.lider,
            "cor": eq.cor,
            "membros": membros
        }
    except HTTPException as he:
        raise he
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.delete("/api/equipes/{id}")
def deletar_equipe(id: int, request: Request):
    username = get_current_user_username(request)
    if not username:
        raise HTTPException(status_code=401, detail="Não autorizado")
    db = SessionLocal()
    try:
        eq = db.query(Equipe).filter(Equipe.id == id).first()
        if not eq:
            raise HTTPException(status_code=404, detail="Equipe não encontrada.")
            
        db.query(Funcionario).filter(Funcionario.departamento == eq.nome).update(
            {Funcionario.departamento: ""},
            synchronize_session=False
        )
        
        db.delete(eq)
        db.commit()
        return {"success": True}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()

@app.post("/api/equipes/{id}/membros")
def atualizar_membros_equipe(id: int, request: Request, payload: TeamMembersRequest):
    username = get_current_user_username(request)
    if not username:
        raise HTTPException(status_code=401, detail="Não autorizado")
    db = SessionLocal()
    try:
        eq = db.query(Equipe).filter(Equipe.id == id).first()
        if not eq:
            raise HTTPException(status_code=404, detail="Equipe não encontrada.")
            
        if payload.funcionario_ids:
            db.query(Funcionario).filter(Funcionario.id.in_(payload.funcionario_ids)).update(
                {Funcionario.departamento: eq.nome},
                synchronize_session=False
            )
        
        query = db.query(Funcionario).filter(Funcionario.departamento == eq.nome)
        if payload.funcionario_ids:
            query = query.filter(~Funcionario.id.in_(payload.funcionario_ids))
        
        query.update(
            {Funcionario.departamento: ""},
            synchronize_session=False
        )
        
        db.commit()
        
        funcionarios = db.query(Funcionario).filter(Funcionario.departamento == eq.nome).all()
        membros = [{"id": f.id, "nome": f.nome, "cargo": f.cargo} for f in funcionarios]
        
        return {
            "id": eq.id,
            "nome": eq.nome,
            "membros": membros
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()