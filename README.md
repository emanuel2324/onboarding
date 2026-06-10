# 🚀 Portal de Onboarding Corporativo Inteligente (OnboardAI)

Bem-vindo ao **Portal de OnboardAI**, uma plataforma moderna e integrada desenvolvida com **FastAPI** para automatizar e otimizar o processo de onboarding de novos colaboradores. Utilizando Inteligência Artificial (Gemini e OpenAI) e recursos corporativos essenciais, o portal centraliza a criação de credenciais, guias de acesso a ferramentas, planejamento de cronogramas e comunicação automática com os novos talentos.

---

## ✨ Funcionalidades Principais

*   **🔒 Autenticação Segura**: Fluxo completo de cadastro (`/register`) e login (`/login`) de administradores. Senhas protegidas usando hashes com sal (`PBKDF2-HMAC-SHA256`) e sessões mantidas por meio de cookies assinados com assinatura HMAC.
*   **🤖 Geração Automática de Integração via IA**:
    *   Integração direta com o SDK do **Google GenAI** (modelos `gemini-2.5-flash` / `gemini-1.5-flash`).
    *   Fallback inteligente para **OpenAI** (`gpt-4o-mini`).
    *   **Contingência Offline**: Caso os serviços de IA estejam indisponíveis ou sem chaves válidas configuradas, a aplicação gera automaticamente um plano de onboarding padronizado de contingência local.
*   **👥 Gestão de Equipes (CRUD)**:
    *   Painel interativo para criar, editar e excluir equipes/departamentos.
    *   Definição de líder, sigla e cores personalizadas para cada time.
    *   Associação dinâmica de colaboradores às equipes.
*   **📧 Central de Notificação por E-mail**:
    *   Disparo automático de e-mails para novos colaboradores.
    *   Design de e-mail responsivo e profissional baseado no framework CSS customizado.
    *   Conversão automática de planos gerados em **Markdown** para **HTML** com suporte a blocos de código e alertas estilo GitHub (`[!NOTE]`, `[!WARNING]`, etc.).
    *   **Sandbox de E-mail**: Se o SMTP não estiver configurado, o sistema simula o envio imprimindo o corpo completo do e-mail diretamente no terminal do servidor.
*   **💾 Banco de Dados Robusto**:
    *   Integração com **SQLAlchemy**.
    *   Pronto para uso local com SQLite (otimizado com modo WAL e Pragma synchronous=NORMAL para escrita/leitura concorrente) ou MySQL.
    *   Migração e estruturação automática de tabelas no primeiro arranque do servidor.

---

## 📂 Estrutura do Projeto

O projeto está estruturado de forma limpa e modular:

```text
onboarding_front/
├── app.py              # Ponto de entrada, rotas do FastAPI, controle de sessão e API endpoints
├── agent.py            # Integração com as APIs da IA (Gemini/OpenAI) e lógica de contingência
├── models.py           # Definição de modelos SQLAlchemy (Funcionario, Usuario, Equipe)
├── database.py         # Configuração do banco de dados (SQLite WAL/MySQL) e SessionLocal
├── requirements.txt    # Lista de dependências do Python
├── .env                # Configurações de chaves de API, banco de dados e servidor SMTP
├── templates/          # Templates HTML processados com Jinja2
│   ├── index.html      # Dashboard corporativo principal
│   ├── login.html      # Página de autenticação
│   └── register.html   # Página de registro de novos usuários
└── static/             # Arquivos estáticos
    ├── style.css       # Estilização completa do portal (Design moderno, responsivo e elegante)
    └── login_dashboard.png # Imagem ilustrativa do portal
```

---

## 🛠️ Requisitos de Ambiente

Crie ou edite o arquivo `.env` na raiz do projeto com as seguintes variáveis de ambiente:

```env
# Chave de API da IA (Preencha pelo menos uma para ativar a IA)
GEMINI_API_KEY=sua_chave_gemini_aqui
OPENAI_API_KEY=sua_chave_openai_aqui

# Conexão com o Banco de Dados (Padrão SQLite se não informada)
DATABASE_URL=sqlite:///./onboarding.db

# Configurações do Servidor de E-mail SMTP (Opcional - Simulado por padrão)
SMTP_SERVER=127.0.0.1
SMTP_PORT=1025
SMTP_USERNAME=demo
SMTP_PASSWORD=demo
SMTP_FROM=onboarding@onboardai.corp

# Chave secreta de sessão de cookie
SECRET_KEY=super-secret-key-for-corporate-onboarding-portal-2026
```

---

## 🚀 Como Executar o Projeto

Siga os passos abaixo para rodar a aplicação localmente:

### 1. Criar e ativar o ambiente virtual (Venv)

**No Linux/macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

**No Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 2. Instalar as dependências do projeto

```bash
pip install -r requirements.txt
```

### 3. Configurar as credenciais
Crie o arquivo `.env` ou configure o existente com as chaves apropriadas (conforme o exemplo acima na seção de Requisitos de Ambiente).

### 4. Executar o servidor FastAPI

Com o ambiente virtual ativo, execute:

```bash
uvicorn app:app --reload
```

A aplicação estará disponível no endereço: **[http://localhost:8000](http://localhost:8000)**.

---

## 🧪 Simulando Envio de E-mails Localmente (Opcional)

Para testar o envio real de e-mails em um ambiente local seguro (sem enviar e-mails reais para a internet), você pode usar o **Maildev**. 

### Usando Docker:
```bash
docker run -p 1080:1080 -p 1025:1025 maildev/maildev
```

*   O servidor SMTP rodará na porta `1025` (corresponde às configurações padrão no `.env`).
*   Você poderá visualizar a caixa de entrada de e-mails simulada acessando **[http://localhost:1080](http://localhost:1080)**.

Se você não iniciar o Maildev ou não preencher as credenciais de SMTP no `.env`, a aplicação irá imprimir a simulação detalhada do e-mail diretamente no terminal do servidor FastAPI.

---

## 🔒 Acesso Inicial e Teste

1.  Acesse `http://localhost:8000/register`.
2.  Crie sua conta informando Nome de Usuário, E-mail e Senha.
3.  Faça login no portal com as credenciais criadas.
4.  No Dashboard, utilize o painel para cadastrar novos funcionários, definir equipes e gerar planos de integração personalizados com IA.
