# Cole TODO este conteúdo no arquivo WSGI do PythonAnywhere
# (aba "Web" > link "WSGI configuration file"), apagando o que estiver lá.
# (Já configurado para o usuário alsioli.)
import sys

PASTA = "/home/alsioli/AgendaApp"
if PASTA not in sys.path:
    sys.path.insert(0, PASTA)

from app import app as application  # noqa: E402,F401
