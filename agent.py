import os
import random
import string
from dotenv import load_dotenv

def get_onboarding_response(nome, cargo, departamento, empresa, dominio, ferramentas, visitas=""):
    load_dotenv(override=True)
    
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()

    if openai_key.startswith("AIzaSy"):
        os.environ["GEMINI_API_KEY"] = openai_key
        os.environ["GOOGLE_API_KEY"] = openai_key
        gemini_key = openai_key
    elif gemini_key:
        os.environ["GOOGLE_API_KEY"] = gemini_key

    system_instruction = (
        f"Você é um especialista em onboarding corporativo da empresa {empresa}.\n"
        "Receba os dados do colaborador e gere os seguintes itens de integração:\n"
        f"1. **E-mail Corporativo**: Crie um e-mail profissional adequado com base no nome do colaborador e utilizando obrigatoriamente o domínio '{dominio}'.\n"
        "2. **Senha Temporária**: Gere uma senha temporária segura de primeiro acesso (ex: uma mescla de caracteres especiais, números e letras).\n"
        f"3. **Instruções de Ferramentas de Acesso**: Para cada uma das seguintes ferramentas especificadas: '{ferramentas}', forneça uma instrução prática de primeiro acesso (ex: aceitar convite no e-mail, configurar autenticação de dois fatores, link útil, etc.).\n"
        f"4. **Grupos de Acesso**: Defina grupos de acesso adicionais recomendados para o cargo de {cargo} no departamento de {departamento}.\n"
        f"5. **Roteiro de Visitas e Integração**: Com base na seguinte lista de visitas/atividades de integração solicitadas: '{visitas}', elabore uma agenda ou roteiro sugerido de reuniões e visitas no primeiro dia/semana para o colaborador, explicando de forma clara e profissional a importância de cada atividade.\n"
        f"6. **Mensagem de Boas-Vindas**: Crie uma mensagem de boas-vindas acolhedora e motivadora em nome da empresa {empresa}, contendo as instruções, acessos e o roteiro de visitas de primeiro acesso gerados."
    )
    prompt = f"Colaborador: {nome}, Cargo: {cargo}, Departamento: {departamento}, Empresa: {empresa}, Domínio de E-mail: {dominio}, Ferramentas Solicitadas: {ferramentas}, Roteiro de Visitas Solicitadas: {visitas}"

    if gemini_key:
        try:
            from google import genai
            from google.genai import types
            
            models_to_try = ["gemini-2.5-flash", "gemini-1.5-flash"]
            client = genai.Client(api_key=gemini_key)
            
            for model_id in models_to_try:
                try:
                    print(f"[IA] Tentando executar diretamente com o modelo Gemini: {model_id}")
                    response = client.models.generate_content(
                        model=model_id,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            system_instruction=system_instruction
                        )
                    )
                    if response and response.text:
                        return response.text
                except Exception as e:
                    err_msg = str(e).lower()
                    print(f"[IA] Erro ao usar o modelo {model_id} via SDK oficial: {str(e)}")
                    if any(term in err_msg for term in ["key", "invalid", "unauthorized", "permission", "401", "403", "apikey"]):
                        print("[IA] Detectado erro de autenticação ou chave inválida do Gemini. Abortando tentativas.")
                        break
                    continue
        except Exception as e:
            print(f"[IA] Erro ao inicializar o cliente Google GenAI ou importar módulos: {str(e)}")

    if openai_key and not (gemini_key and "response" in locals()):
        try:
            from openai import OpenAI
            
            models_to_try = ["gpt-4o-mini"]
            client = OpenAI(api_key=openai_key, timeout=10.0)
            
            for model_id in models_to_try:
                try:
                    print(f"[IA] Tentando executar diretamente com o modelo OpenAI: {model_id}")
                    response = client.chat.completions.create(
                        model=model_id,
                        messages=[
                            {"role": "system", "content": system_instruction},
                            {"role": "user", "content": prompt}
                        ]
                    )
                    if response and response.choices and response.choices[0].message.content:
                        return response.choices[0].message.content
                except Exception as e:
                    err_msg = str(e).lower()
                    print(f"[IA] Erro ao usar o modelo OpenAI {model_id}: {str(e)}")
                    if any(term in err_msg for term in ["key", "invalid", "unauthorized", "permission", "401", "403", "apikey"]):
                        print("[IA] Detectado erro de autenticação ou chave inválida da OpenAI. Abortando tentativas.")
                        break
                    continue
        except Exception as e:
            print(f"[IA] Erro ao inicializar o cliente OpenAI ou importar módulos: {str(e)}")

    print("[IA] Todos os modelos de IA falharam ou estão indisponíveis. Gerando plano padrão de contingência local.")
    
    nome_clean = nome.lower().replace(" ", ".")
    email_sugerido = f"{nome_clean}@{dominio}"
    
    chars = string.ascii_letters + string.digits + "!@#$"
    senha_sugerida = "".join(random.choice(chars) for _ in range(12))
    
    ferramentas_lista = [f.strip() for f in ferramentas.split(",") if f.strip()]
    visitas_lista = [v.strip() for v in visitas.split(",") if v.strip()]
    
    ferramentas_md = ""
    for tool in ferramentas_lista:
        ferramentas_md += f"- **{tool}**: Acesse o portal corporativo e utilize o e-mail cadastrado ({email_sugerido}) para primeiro login. Caso necessário, aceite o convite enviado ao seu e-mail.\n"
        
    visitas_md = ""
    if visitas_lista:
        visitas_md = "### Cronograma de Integração Sugerido\n"
        for i, visit in enumerate(visitas_lista, 1):
            visitas_md += f"- **Atividade {i}**: {visit} (Recomendado realizar no início do onboarding).\n"
            
    onboarding_padrao = f"""# Plano de Onboarding (Modelo de Contingência)

> [!WARNING]
> O serviço de inteligência artificial do Gemini/OpenAI está temporariamente indisponível devido a alta demanda ou limites de cota. Geramos um plano de onboarding padronizado para evitar interrupções.

### 1. E-mail Corporativo
- **E-mail**: {email_sugerido}

### 2. Senha Temporária
- **Senha**: `{senha_sugerida}` (Recomendamos alterar no primeiro login)

### 3. Ferramentas de Acesso Mapeadas
{ferramentas_md if ferramentas_md else "Nenhuma ferramenta selecionada."}

### 4. Grupos de Acesso Recomendados
- Acessos padrão para o cargo de **{cargo}** na equipe de **{departamento}**.

{visitas_md}

### 5. Mensagem de Boas-Vindas
Olá, **{nome}**! 
Seja muito bem-vindo(a) à **{empresa}**! Estamos muito felizes com a sua chegada para integrar o time de **{departamento}** como **{cargo}**. 
Preparamos este guia para auxiliar nos seus primeiros passos. Siga as instruções acima para obter seus acessos iniciais e realizar as reuniões de integração.

Desejamos muito sucesso em sua nova jornada conosco!
"""
    return onboarding_padrao