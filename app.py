"""
Agenda de Leituras - app web simples (abre no celular pelo navegador).

- Cada pessoa tem sua conta (usuário e senha) e só vê os próprios registros.
- Os registros de cada pessoa ficam em dados/<usuario>.txt (bloco de notas).
- Incluir / alterar / excluir também atualiza a Google Agenda da própria pessoa.
"""
import os
import re
import secrets
import socket
import uuid
from datetime import datetime, timedelta
from functools import wraps
from zoneinfo import ZoneInfo

from flask import (Flask, Response, flash, g, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

import calendario
import config

BASE = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.join(BASE, "dados")
ARQ_USUARIOS = os.path.join(DADOS, "usuarios.txt")
ARQ_ANTIGO = os.path.join(BASE, "agenda.txt")  # versão antiga, de um usuário só
SEP = " | "
CAMPOS = ["id", "data", "hora", "livro", "grupo", "evento_id"]
CAMPOS_USUARIO = ["usuario", "nome", "senha_hash", "calendar_id", "email"]

os.makedirs(DADOS, exist_ok=True)


def chave_secreta():
    """Gera uma chave aleatória na 1ª execução e guarda em .secret_key."""
    caminho = os.path.join(BASE, ".secret_key")
    if not os.path.exists(caminho):
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(secrets.token_hex(32))
    return open(caminho, encoding="utf-8").read().strip()


def hoje():
    return datetime.now(ZoneInfo(config.FUSO)).strftime("%Y-%m-%d")


app = Flask(__name__)
app.secret_key = chave_secreta()
app.permanent_session_lifetime = timedelta(days=30)


# ---------------------------------------------------------------- arquivos txt
def limpar(texto):
    return (texto or "").replace("|", "/").replace("\n", " ").strip()


def _ler_linhas(caminho, campos):
    if not os.path.exists(caminho):
        return []
    itens = []
    with open(caminho, encoding="utf-8") as f:
        for linha in f:
            linha = linha.rstrip("\n")
            if not linha or linha.startswith("#"):
                continue
            partes = linha.split(SEP)
            partes += [""] * (len(campos) - len(partes))
            itens.append(dict(zip(campos, partes)))
    return itens


def _gravar_linhas(caminho, campos, itens, cabecalho):
    temp = caminho + ".tmp"
    with open(temp, "w", encoding="utf-8") as f:
        f.write(cabecalho + "\n")
        for item in itens:
            f.write(SEP.join(item.get(c, "") for c in campos) + "\n")
    os.replace(temp, caminho)  # grava de uma vez, sem corromper o arquivo


def ler_usuarios():
    return {u["usuario"]: u for u in _ler_linhas(ARQ_USUARIOS, CAMPOS_USUARIO)}


def salvar_usuarios(usuarios):
    _gravar_linhas(ARQ_USUARIOS, CAMPOS_USUARIO, usuarios.values(),
                   "# USUARIO | NOME | SENHA (criptografada) | ID_AGENDA_GOOGLE | EMAIL")


def arquivo_do(usuario):
    return os.path.join(DADOS, f"{usuario}.txt")


def ler_registros(usuario):
    regs = _ler_linhas(arquivo_do(usuario), CAMPOS)
    regs.sort(key=lambda r: (r["data"], r["hora"]))
    return regs


def salvar_registros(usuario, registros):
    regs = sorted(registros, key=lambda r: (r["data"], r["hora"]))
    _gravar_linhas(arquivo_do(usuario), CAMPOS, regs,
                   "# ID | DATA | HORA | LIVRO | GRUPO | ID_GOOGLE")


def buscar(registros, rid):
    return next((r for r in registros if r["id"] == rid), None)


def dados_do_form():
    dados = {
        "data": limpar(request.form.get("data")),
        "hora": limpar(request.form.get("hora")),
        "livro": limpar(request.form.get("livro")),
        "grupo": limpar(request.form.get("grupo")),
    }
    if not dados["data"] or not dados["livro"]:
        return None
    return dados


# ---------------------------------------------------------------- contas
def login_requerido(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        usuario = ler_usuarios().get(session.get("usuario", ""))
        if not usuario:
            session.clear()
            return redirect(url_for("login"))
        g.usuario = usuario
        return func(*args, **kwargs)
    return wrapper


def id_do_email(email):
    """Transforma o e-mail num nome de arquivo seguro: maria.silva@gmail.com -> maria_silva_gmail_com"""
    return re.sub(r"[^a-z0-9]", "_", email.strip().lower())


def email_valido(email):
    return re.fullmatch(r"[^@\s|]+@[^@\s|]+\.[^@\s|]+", email or "") is not None


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        usuario = id_do_email(request.form.get("email", ""))
        u = ler_usuarios().get(usuario)
        if u and check_password_hash(u["senha_hash"], request.form.get("senha", "")):
            session.clear()
            session.permanent = True
            session["usuario"] = usuario
            return redirect(url_for("index"))
        flash("E-mail ou senha incorretos.", "erro")
    return render_template("login.html")


@app.route("/cadastro", methods=["GET", "POST"])
def cadastro():
    if request.method == "POST":
        nome = limpar(request.form.get("nome"))
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")
        usuario = id_do_email(email)
        usuarios = ler_usuarios()

        erro = None
        if request.form.get("convite", "").strip() != config.CONVITE:
            erro = "Código de convite incorreto."
        elif not nome:
            erro = "Preencha o seu nome."
        elif not email_valido(email):
            erro = "Digite um e-mail válido."
        elif usuario in usuarios:
            erro = "Já existe uma conta com esse e-mail. Use a tela de Entrar."
        elif len(senha) < 4:
            erro = "A senha precisa ter pelo menos 4 caracteres."
        if erro:
            flash(erro, "erro")
            return render_template("cadastro.html", form=request.form)

        cal_id = ""
        if email == config.DONO:
            cal_id = config.CALENDAR_ID_DONO
            # traz os registros da versão antiga (de um usuário só)
            if os.path.exists(ARQ_ANTIGO) and not os.path.exists(arquivo_do(usuario)):
                os.replace(ARQ_ANTIGO, arquivo_do(usuario))

        usuarios[usuario] = {"usuario": usuario, "nome": nome, "email": email,
                             "senha_hash": generate_password_hash(senha),
                             "calendar_id": cal_id}
        salvar_usuarios(usuarios)
        session.clear()
        session.permanent = True
        session["usuario"] = usuario
        if cal_id:
            flash("Conta criada!", "ok")
            return redirect(url_for("index"))
        flash("Conta criada! Agora ligue a sua Google Agenda.", "ok")
        return redirect(url_for("google"))
    return render_template("cadastro.html", form={})


@app.route("/privacidade")
def privacidade():
    """Página pública exigida pelo Google para o "Entrar com Google"."""
    return render_template("privacidade.html", contato=config.DONO)


@app.route("/sair")
def sair():
    session.clear()
    return redirect(url_for("login"))


# ---------------------------------------------------------------- Google Agenda
RETORNO = config.URL_SITE.rstrip("/") + "/google/retorno"  # cadastrado no Google Cloud


@app.route("/google")
@login_requerido
def google():
    return render_template("google.html", ligada=agenda_ligada(),
                           disponivel=calendario.login_disponivel(),
                           pela_dona=agenda_ligada() and not calendario.tem_login(g.usuario["usuario"]))


@app.route("/google/conectar")
@login_requerido
def google_conectar():
    if not calendario.login_disponivel():
        flash("O \"Entrar com Google\" ainda não foi configurado no servidor.", "erro")
        return redirect(url_for("google"))
    url, state, verifier = calendario.url_de_login(RETORNO, g.usuario.get("email", ""))
    session["oauth_state"], session["oauth_verifier"] = state, verifier
    return redirect(url)


@app.route("/google/retorno")
@login_requerido
def google_retorno():
    if request.args.get("error"):
        flash("Você não deu a permissão. Os livros continuam salvos só no app.", "erro")
        return redirect(url_for("google"))
    state = session.pop("oauth_state", None)
    if not state or request.args.get("state") != state:
        flash("A ligação expirou. Toque em \"Entrar com Google\" de novo.", "erro")
        return redirect(url_for("google"))
    try:
        resposta = config.URL_SITE.rstrip("/") + request.full_path
        calendario.concluir_login(RETORNO, resposta, state,
                                  session.pop("oauth_verifier", None), g.usuario["usuario"])
    except Exception as e:  # noqa: BLE001
        print(f"  [Google Agenda] erro no login: {e}")
        flash("Não consegui ligar a agenda. Tente de novo.", "erro")
        return redirect(url_for("google"))
    flash("Pronto! Sua Google Agenda está ligada. ✓", "ok")
    return redirect(url_for("index"))


@app.route("/google/desligar", methods=["POST"])
@login_requerido
def google_desligar():
    calendario.desligar(g.usuario["usuario"])
    flash("Google Agenda desligada. Os livros ficam só no app.", "ok")
    return redirect(url_for("index"))


def agenda_ligada():
    u = g.usuario
    return calendario.tem_login(u["usuario"]) or bool(u.get("calendar_id"))


def avisar_google(evento_id):
    if not agenda_ligada():
        return ""
    return " (Google Agenda atualizada)" if evento_id else " (falha ao enviar à Google Agenda)"


# ---------------------------------------------------------------- CRUD
def tela(registros, editando=None):
    return render_template("index.html", registros=registros, hoje=hoje(),
                           editando=editando, ligada=agenda_ligada())


@app.route("/")
@login_requerido
def index():
    return tela(ler_registros(g.usuario["usuario"]))


@app.route("/incluir", methods=["POST"])
@login_requerido
def incluir():
    dados = dados_do_form()
    if not dados:
        flash("Preencha pelo menos a data e o livro.", "erro")
        return redirect(url_for("index"))
    usuario = g.usuario["usuario"]
    registros = ler_registros(usuario)
    dados["id"] = uuid.uuid4().hex[:8]
    dados["evento_id"] = calendario.criar(dados, g.usuario) or ""
    registros.append(dados)
    salvar_registros(usuario, registros)
    flash(f"Incluído: {dados['livro']}" + avisar_google(dados["evento_id"]), "ok")
    return redirect(url_for("index"))


@app.route("/editar/<rid>", methods=["GET", "POST"])
@login_requerido
def editar(rid):
    usuario = g.usuario["usuario"]
    registros = ler_registros(usuario)
    reg = buscar(registros, rid)
    if not reg:
        flash("Registro não encontrado.", "erro")
        return redirect(url_for("index"))

    if request.method == "POST":
        dados = dados_do_form()
        if not dados:
            flash("Preencha pelo menos a data e o livro.", "erro")
            return redirect(url_for("editar", rid=rid))
        reg.update(dados)
        if not (reg["evento_id"] and calendario.atualizar(reg["evento_id"], reg, g.usuario)):
            reg["evento_id"] = calendario.criar(reg, g.usuario) or ""  # cria se não existia
        salvar_registros(usuario, registros)
        flash(f"Alterado: {reg['livro']}" + avisar_google(reg["evento_id"]), "ok")
        return redirect(url_for("index"))

    return tela(registros, editando=reg)


@app.route("/excluir/<rid>", methods=["POST"])
@login_requerido
def excluir(rid):
    usuario = g.usuario["usuario"]
    registros = ler_registros(usuario)
    reg = buscar(registros, rid)
    if reg:
        if reg["evento_id"]:
            calendario.excluir(reg["evento_id"], g.usuario)
        registros.remove(reg)
        salvar_registros(usuario, registros)
        flash(f"Excluído: {reg['livro']}", "ok")
    return redirect(url_for("index"))


@app.route("/arquivo")
@login_requerido
def arquivo():
    """Mostra o bloco de notas da pessoa logada."""
    caminho = arquivo_do(g.usuario["usuario"])
    conteudo = open(caminho, encoding="utf-8").read() if os.path.exists(caminho) else "(vazio)"
    return Response(conteudo, mimetype="text/plain; charset=utf-8")


@app.template_filter("br")
def data_br(iso):
    try:
        return datetime.strptime(iso, "%Y-%m-%d").strftime("%d/%m/%Y")
    except ValueError:
        return iso


def ip_local():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


if __name__ == "__main__":
    porta = int(os.environ.get("PORT", 5000))
    print(f"\n  No computador: http://127.0.0.1:{porta}")
    print(f"  No celular (mesmo Wi-Fi): http://{ip_local()}:{porta}\n")
    app.run(host="0.0.0.0", port=porta, debug=False)
