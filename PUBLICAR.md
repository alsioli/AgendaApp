# Colocar a Agenda na internet (PythonAnywhere, grátis)

Depois disso o app fica em `https://SEU_USUARIO.pythonanywhere.com`, funcionando 24h,
sem depender do seu computador. Os dados (`agenda.txt`) ficam guardados no servidor.

---

## Parte 1 — Conta de serviço do Google (para o servidor mexer na sua agenda)

1. Abra https://console.cloud.google.com/ e crie um projeto (ex.: "AgendaApp").
2. Menu **APIs e serviços > Biblioteca** → procure **Google Calendar API** → **Ativar**.
3. Menu **IAM e administrador > Contas de serviço** → **Criar conta de serviço**.
   Nome: `agenda-app` → **Concluir** (não precisa dar nenhum papel).
4. Clique na conta criada → aba **Chaves** → **Adicionar chave > Criar nova chave > JSON**.
   O navegador baixa um arquivo `.json`. Renomeie para **`service_account.json`** e coloque na pasta `AgendaApp`.
5. Copie o **e-mail da conta de serviço** (algo como `agenda-app@seu-projeto.iam.gserviceaccount.com`).
6. Abra o **Google Agenda** no computador → ⚙️ **Configurações** → clique na sua agenda (à esquerda)
   → **Compartilhar com pessoas específicas** → **Adicionar pessoas** → cole o e-mail do passo 5
   → permissão **"Fazer alterações nos eventos"** → Enviar.

## Parte 2 — Configurar e testar no seu computador

1. Abra [config.py](config.py) e preencha:
   ```python
   SENHA = os.environ.get("APP_SENHA", "uma-senha-para-o-grupo")
   CALENDAR_ID = os.environ.get("CALENDAR_ID", "seu.email@gmail.com")
   ```
2. Rode `python app.py`. No terminal deve aparecer **`[Google Agenda] conectado`**.
3. Inclua um registro de teste e confira se apareceu no Google Agenda. Depois exclua.
4. Gere o pacote: `python empacotar.py` → cria **`agendaapp.zip`**.

## Parte 3 — Publicar no PythonAnywhere

1. Crie uma conta grátis em https://www.pythonanywhere.com/ (plano **Beginner**).
   Seu nome de usuário vira o endereço do site.
2. Aba **Files** → **Upload a file** → envie o `agendaapp.zip`.
3. Aba **Consoles** → **Bash**. Cole (troque `3.13` pela versão que for usar no passo 4, se for outra):
   ```bash
   unzip -o agendaapp.zip && cd AgendaApp && python3.13 -m pip install --user -r requirements.txt
   ```
4. Aba **Web** → **Add a new web app** → Next → **Manual configuration** (não escolha "Flask")
   → **Python 3.13** → Next.
5. Ainda na aba **Web**, clique no link **WSGI configuration file**. Apague tudo
   e cole o conteúdo de [pythonanywhere_wsgi.py](pythonanywhere_wsgi.py), trocando `SEU_USUARIO`. Salve.
6. Volte à aba **Web** e clique no botão verde **Reload**.
7. Abra `https://SEU_USUARIO.pythonanywhere.com` no celular. Pronto! Mande o link e a senha para o grupo.

Dica: no celular, menu do navegador → **"Adicionar à tela inicial"** e ele vira um ícone, parecido com um app.

---

## Manutenção

- **A cada 3 meses** (plano grátis): aba **Web** → botão **"Run until 3 months from today"**.
  O PythonAnywhere manda um e-mail lembrando. Se esquecer, o site para até você clicar.
- **Atualizar o código**: rode `python empacotar.py`, envie o zip de novo e repita o comando
  `unzip` do passo 3, depois **Reload**. Seus registros não são apagados (o zip não leva o `agenda.txt`).
- **Baixar os dados**: aba **Files** → `AgendaApp/agenda.txt` → download. Ou pelo link
  "Ver bloco de notas" no rodapé do app.
- **Algo deu errado?** Aba **Web** → **Error log** mostra o erro.

## Segurança

- Não compartilhe `service_account.json` nem `config.py`. Eles dão acesso à sua agenda e contêm a senha.
- Se a chave vazar: no Google Cloud, apague a chave da conta de serviço e crie outra.
