"""
Integração com o Google Agenda.

Cada pessoa toca em "Entrar com Google" e dá permissão uma vez. O app guarda
a permissão (token) dela e passa a criar, alterar e apagar os livros direto
na Google Agenda dessa pessoa. Ninguém vê a agenda de ninguém.

Arquivos:
- client_secret.json   -> credencial "Entrar com Google" (Google Cloud > Clientes).
- service_account.json -> robô usado só pela dona do app, na agenda "Leituras".
"""
import json
import os
from datetime import datetime, timedelta

import config

# O Google às vezes devolve as permissões em outra ordem; isso evita um erro falso.
os.environ.setdefault("OAUTHLIB_RELAX_TOKEN_SCOPE", "1")

BASE = os.path.dirname(os.path.abspath(__file__))
CLIENTE = os.path.join(BASE, "client_secret.json")
CONTA_SERVICO = os.path.join(BASE, "service_account.json")
PASTA_TOKENS = os.path.join(BASE, "dados", "tokens")
SCOPES = ["https://www.googleapis.com/auth/calendar.events"]


# ---------------------------------------------------------------- "Entrar com Google"
def login_disponivel():
    return os.path.exists(CLIENTE)


def _flow(redirect_uri, **extras):
    from google_auth_oauthlib.flow import Flow
    return Flow.from_client_secrets_file(CLIENTE, scopes=SCOPES, redirect_uri=redirect_uri,
                                         **extras)


def url_de_login(redirect_uri, email=""):
    """Endereço da tela do Google. Devolve (url, state, code_verifier)."""
    flow = _flow(redirect_uri)
    extras = {"login_hint": email} if email else {}
    url, state = flow.authorization_url(access_type="offline", prompt="consent", **extras)
    return url, state, flow.code_verifier


def concluir_login(redirect_uri, resposta_url, state, code_verifier, usuario):
    """Troca a resposta do Google pela permissão e guarda no arquivo da pessoa."""
    flow = _flow(redirect_uri, state=state, code_verifier=code_verifier)
    flow.fetch_token(authorization_response=resposta_url)
    os.makedirs(PASTA_TOKENS, exist_ok=True)
    with open(_arquivo_token(usuario), "w", encoding="utf-8") as f:
        f.write(flow.credentials.to_json())


def _arquivo_token(usuario):
    return os.path.join(PASTA_TOKENS, f"{usuario}.json")


def tem_login(usuario):
    return os.path.exists(_arquivo_token(usuario))


def desligar(usuario):
    """Apaga a permissão guardada e avisa o Google para revogá-la."""
    caminho = _arquivo_token(usuario)
    if not os.path.exists(caminho):
        return
    try:
        import requests
        token = json.load(open(caminho, encoding="utf-8")).get("refresh_token")
        if token:
            requests.post("https://oauth2.googleapis.com/revoke", params={"token": token}, timeout=10)
    except Exception as e:  # noqa: BLE001
        print(f"  [Google Agenda] aviso ao revogar: {e}")
    os.remove(caminho)


# ---------------------------------------------------------------- conexão
def conectar(u):
    """Devolve (servico, id_da_agenda) da pessoa, ou (None, None) se não estiver ligada."""
    try:
        from googleapiclient.discovery import build
        if tem_login(u["usuario"]):
            from google.oauth2.credentials import Credentials
            creds = Credentials.from_authorized_user_file(_arquivo_token(u["usuario"]), SCOPES)
            return build("calendar", "v3", credentials=creds, cache_discovery=False), "primary"
        if u.get("calendar_id") and os.path.exists(CONTA_SERVICO):  # dona do app
            from google.oauth2 import service_account
            creds = service_account.Credentials.from_service_account_file(
                CONTA_SERVICO, scopes=SCOPES)
            return build("calendar", "v3", credentials=creds, cache_discovery=False), u["calendar_id"]
    except Exception as e:  # noqa: BLE001
        print(f"  [Google Agenda] erro ao conectar: {e}")
    return None, None


# ---------------------------------------------------------------- eventos
def _evento(reg):
    titulo = f"📚 {reg['livro']}"
    if reg.get("grupo"):
        titulo += f" — {reg['grupo']}"
    corpo = {
        "summary": titulo,
        "description": f"Livro: {reg['livro']}\nGrupo: {reg.get('grupo', '')}",
    }
    if reg.get("hora"):
        inicio = datetime.strptime(f"{reg['data']} {reg['hora']}", "%Y-%m-%d %H:%M")
        fim = inicio + timedelta(hours=1)
        corpo["start"] = {"dateTime": inicio.isoformat(), "timeZone": config.FUSO}
        corpo["end"] = {"dateTime": fim.isoformat(), "timeZone": config.FUSO}
    else:  # dia inteiro
        dia = datetime.strptime(reg["data"], "%Y-%m-%d").date()
        corpo["start"] = {"date": dia.isoformat()}
        corpo["end"] = {"date": (dia + timedelta(days=1)).isoformat()}
    return corpo


def criar(reg, u):
    servico, cal_id = conectar(u)
    if not servico:
        return None
    try:
        return servico.events().insert(calendarId=cal_id, body=_evento(reg)).execute()["id"]
    except Exception as e:  # noqa: BLE001
        print(f"  [Google Agenda] erro ao criar: {e}")
        return None


def atualizar(evento_id, reg, u):
    servico, cal_id = conectar(u)
    if not servico:
        return False
    try:
        servico.events().update(calendarId=cal_id, eventId=evento_id, body=_evento(reg)).execute()
        return True
    except Exception as e:  # noqa: BLE001
        print(f"  [Google Agenda] erro ao atualizar: {e}")
        return False


def excluir(evento_id, u):
    servico, cal_id = conectar(u)
    if not servico:
        return
    try:
        servico.events().delete(calendarId=cal_id, eventId=evento_id).execute()
    except Exception as e:  # noqa: BLE001
        print(f"  [Google Agenda] erro ao excluir: {e}")
