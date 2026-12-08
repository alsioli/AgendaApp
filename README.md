# 📚 Agenda de Leituras

> **Para colocar na internet (sem depender do seu computador), siga [PUBLICAR.md](PUBLICAR.md).**

App web simples para incluir, ver, alterar e excluir leituras (data, hora, livro, grupo).
Tudo fica salvo em `agenda.txt` (bloco de notas) e, se configurado, vai também para o Google Agenda.

## Rodar

```
pip install -r requirements.txt
python app.py
```

O terminal mostra dois endereços:
- no computador: `http://127.0.0.1:5000`
- no celular (no mesmo Wi-Fi): `http://192.168.x.x:5000`

Se o Windows perguntar sobre o firewall, clique em **Permitir**.

## Ligar o Google Agenda (uma vez só)

1. Entre em https://console.cloud.google.com/ e crie um projeto.
2. Em **APIs e serviços > Biblioteca**, ative a **Google Calendar API**.
3. Em **Tela de consentimento OAuth**, escolha "Externo" e adicione seu e-mail como **usuário de teste**.
4. Em **Credenciais > Criar credenciais > ID do cliente OAuth**, tipo **App para computador**.
5. Baixe o JSON, renomeie para `credentials.json` e coloque nesta pasta.
6. Rode `python app.py`: o navegador abre pedindo permissão. Depois disso é criado `token.json` e não pede mais.

Sem `credentials.json` o app funciona normalmente, só salvando no `agenda.txt`.

## Configurações

Senha, agenda e fuso horário ficam em [config.py](config.py).

⚠️ Não compartilhe `credentials.json` nem `token.json`: eles dão acesso à sua agenda.
