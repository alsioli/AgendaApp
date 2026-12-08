"""Gera agendaapp.zip com tudo que precisa subir para o PythonAnywhere.
Uso:  python empacotar.py
"""
import os
import zipfile

BASE = os.path.dirname(os.path.abspath(__file__))
ARQUIVOS = ["app.py", "calendario.py", "config.py", "requirements.txt"] + [
    "templates/" + n for n in sorted(os.listdir(os.path.join(BASE, "templates")))]
# agenda.txt e dados/ NÃO vão: os dados oficiais ficam no servidor e não podem ser sobrescritos.
OPCIONAIS = ["service_account.json", "client_secret.json"]

incluidos = [a for a in ARQUIVOS + OPCIONAIS if os.path.exists(os.path.join(BASE, a))]
with zipfile.ZipFile(os.path.join(BASE, "agendaapp.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for a in incluidos:
        z.write(os.path.join(BASE, a), "AgendaApp/" + a)

print("agendaapp.zip criado com:", ", ".join(incluidos))
if "service_account.json" not in incluidos:
    print("ATENÇÃO: service_account.json não encontrado -> sua agenda Leituras não vai funcionar.")
if "client_secret.json" not in incluidos:
    print("ATENÇÃO: client_secret.json não encontrado -> o botão Entrar com Google não vai funcionar.")
